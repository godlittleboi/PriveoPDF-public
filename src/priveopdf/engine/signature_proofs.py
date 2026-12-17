"""Optional, current-time evidence checks inside the isolated, read-only PDF worker."""

from __future__ import annotations

import asyncio
import hashlib
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from asn1crypto import x509 as asn_x509
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, rsa
from cryptography.x509 import ocsp
from cryptography.x509.oid import ExtendedKeyUsageOID
from pyhanko.pdf_utils.reader import PdfFileReader
from pyhanko.sign.validation.generic_cms import (
    extract_tst_data_iter,
    message_imprint_checker,
    validate_tst_signed_data,
)
from pyhanko.sign.validation.status import TimestampSignatureStatus
from pyhanko_certvalidator import CertificateValidator, ValidationContext
from pyhanko_certvalidator.errors import RevokedError

from priveopdf.engine.pdf_signing import (
    MAX_CERT_BYTES,
    MAX_VERIFY_BYTES,
    _check_one,
    _current,
    _held,
)


class _OfflineLoop(asyncio.SelectorEventLoop):
    """One worker thread, no cross-thread wakeups. The sandbox forbids socketpair."""

    def _make_self_pipe(self) -> None:
        pass

    def _close_self_pipe(self) -> None:
        pass


@dataclass
class _Evidence:
    authorities: dict[str, asn_x509.Certificate] = field(default_factory=dict)
    intermediates: list[asn_x509.Certificate] = field(default_factory=list)
    crls: list[bytes] = field(default_factory=list)
    ocsps: list[bytes] = field(default_factory=list)
    expected: str = ""
    crl_issuers: set[bytes] = field(default_factory=set)
    ocsp_ids: set[int] = field(default_factory=set)

    def context(self, *, tsa: bool = False, revocation: bool = False) -> ValidationContext:
        # Never use the OS roots or any anchor contained in the PDF.
        anchor = self.authorities["tsa" if tsa and "tsa" in self.authorities else "root"]
        return ValidationContext(
            trust_roots=[anchor],
            other_certs=self.intermediates,
            allow_fetching=False,
            crls=self.crls if revocation else [],
            ocsps=self.ocsps if revocation else [],
            revocation_mode="require" if revocation else "none",
        )


def _authority(cert: x509.Certificate) -> None:
    if (
        not _current(cert)
        or not cert.extensions.get_extension_for_class(x509.BasicConstraints).value.ca
    ):
        raise ValueError("proof")
    try:
        if not cert.extensions.get_extension_for_class(x509.KeyUsage).value.key_cert_sign:
            raise ValueError("proof")
    except x509.ExtensionNotFound:
        pass
    key = cert.public_key()
    if not (
        (isinstance(key, rsa.RSAPublicKey) and key.key_size >= 2048)
        or (isinstance(key, ec.EllipticCurvePublicKey) and key.key_size >= 256)
    ):
        raise ValueError("proof")
    cert.verify_directly_issued_by(cert)


def _revocation_file(proofs: _Evidence, suffix: str, data: bytes) -> None:
    now = datetime.now(UTC)
    if suffix == ".crl":
        crl = (
            x509.load_pem_x509_crl(data)
            if data.startswith(b"-----BEGIN")
            else x509.load_der_x509_crl(data)
        )
        if not crl.next_update_utc or not crl.last_update_utc <= now <= crl.next_update_utc:
            raise ValueError("stale_proof")
        # Never let the validator choose a favourable response from conflicting files.
        issuer = crl.issuer.public_bytes()
        if proofs.ocsps or issuer in proofs.crl_issuers:
            raise ValueError("conflict_proof")
        proofs.crl_issuers.add(issuer)
        proofs.crls.append(crl.public_bytes(serialization.Encoding.DER))
    else:
        response = ocsp.load_der_ocsp_response(data)
        if response.response_status != ocsp.OCSPResponseStatus.SUCCESSFUL:
            raise ValueError("proof")
        if response.produced_at_utc > now or any(
            not item.next_update_utc or not item.this_update_utc <= now <= item.next_update_utc
            for item in response.responses
        ):
            raise ValueError("stale_proof")
        for item in response.responses:
            if proofs.crls or item.serial_number in proofs.ocsp_ids:
                raise ValueError("conflict_proof")
            proofs.ocsp_ids.add(item.serial_number)
        proofs.ocsps.append(data)


def _read_evidence(paths: list[Path], roles: list[str]) -> _Evidence:
    proofs = _Evidence()
    if not 1 <= len(paths) <= 8 or roles.count("root") != 1:
        raise ValueError("proof")
    for path, role in zip(paths, roles, strict=True):
        with _held(path, MAX_CERT_BYTES) as stream:
            data = stream.read()
        suffix = path.suffix.lower()
        if role == "support" and suffix in {".crl", ".ocsp", ".ors"}:
            _revocation_file(proofs, suffix, data)
            continue
        if data.startswith(b"-----BEGIN"):
            if data.count(b"-----BEGIN") != 1:
                raise ValueError("proof")
            cert = x509.load_pem_x509_certificate(data)
        else:
            cert = x509.load_der_x509_certificate(data)
        parsed = asn_x509.Certificate.load(cert.public_bytes(serialization.Encoding.DER))
        if role in ("root", "tsa") and role not in proofs.authorities:
            _authority(cert)
            proofs.authorities[role] = parsed
        elif role == "identity" and not proofs.expected:
            proofs.expected = cert.fingerprint(hashes.SHA256()).hex()
        elif role == "support":
            proofs.intermediates.append(parsed)
        else:
            raise ValueError("proof")
    return proofs


async def _chain(signer, proofs: _Evidence) -> tuple[str, str]:
    try:
        if signer.ca:
            return "unverified", "unknown"
        await CertificateValidator(
            signer, validation_context=proofs.context()
        ).async_validate_path()
    except Exception:
        return "unverified", "unknown"
    if not (proofs.crls or proofs.ocsps):
        return "verified", "absent"
    try:
        validator = CertificateValidator(signer, validation_context=proofs.context(revocation=True))
        await validator.async_validate_path()
    except RevokedError:
        return "verified", "revoked"
    except Exception:
        return "verified", "unknown"
    return "verified", "current"


async def _timestamp(info, signer, proofs: _Evidence) -> tuple[str, str]:
    try:
        tokens = iter(extract_tst_data_iter(info, signed=False))
        token = next(tokens, None)
        if token is None:
            return "absent", ""
        if next(tokens, None) is not None or len(token["signer_infos"]) != 1:
            return "unverified", ""

        def expected_digest(algorithm: str) -> bytes:
            if algorithm not in {"sha256", "sha384", "sha512"}:
                raise ValueError("proof")
            return message_imprint_checker(info)(algorithm)

        if not (proofs.crls or proofs.ocsps):
            return "incomplete", ""
        raw = await validate_tst_signed_data(
            token, proofs.context(tsa=True, revocation=True), expected_digest
        )
        status = TimestampSignatureStatus(**raw)
        moment = status.timestamp.astimezone(UTC)
        tsa = x509.load_der_x509_certificate(status.signing_cert.dump())
        usage = tsa.extensions.get_extension_for_class(x509.ExtendedKeyUsage)
        if not usage.critical or list(usage.value) != [ExtendedKeyUsageOID.TIME_STAMPING]:
            return "unverified", ""
        if not (
            status.intact
            and status.valid
            and status.trusted
            and status.md_algorithm in {"sha256", "sha384", "sha512"}
            and signer.not_valid_before <= moment <= min(datetime.now(UTC), signer.not_valid_after)
            and status.signing_cert.not_valid_before
            <= moment
            <= status.signing_cert.not_valid_after
        ):
            return "unverified", ""
        return "verified", moment.strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        return "unverified", ""


async def _inspect(signature, proofs: _Evidence) -> dict[str, str]:
    basic = _check_one(signature)
    if basic.status != "intact":
        raise ValueError("integrity")
    identity = "absent"
    if proofs.expected:
        identity = "match" if proofs.expected == basic.fingerprint else "mismatch"
    chain, revocation = await _chain(signature.signer_cert, proofs)
    timestamp, utc = await _timestamp(signature.signer_info, signature.signer_cert, proofs)
    return {
        "signer": basic.fingerprint,
        "anchor": hashlib.sha256(proofs.authorities["root"].dump()).hexdigest(),
        "identity": identity,
        "chain": chain,
        "revocation": revocation,
        "timestamp": timestamp,
        "utc": utc,
    }


def inspect_proofs(source: Path, keys: list[Path], roles: list[str]) -> dict[str, str]:
    """Read an explicit root and optional evidence, never system trust or online data."""
    try:
        proofs = _read_evidence(keys, roles)
    except Exception as exc:
        if type(exc) is ValueError and exc.args in (("stale_proof",), ("conflict_proof",)):
            raise
        raise ValueError("proof") from None
    with _held(source, MAX_VERIFY_BYTES) as stream:
        reader = PdfFileReader(stream, strict=True)
        if reader.encrypted or len(reader.embedded_signatures) != 1:
            raise ValueError("integrity")
        with asyncio.Runner(loop_factory=_OfflineLoop) as runner:
            return runner.run(_inspect(reader.embedded_signatures[0], proofs))
