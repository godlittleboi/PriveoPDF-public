"""Single detached PDF signature. All key handling stays in the isolated worker."""

from __future__ import annotations

import os
import stat
import time
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, BinaryIO

import pikepdf

from priveopdf.domain.errors import InputPathError, PdfModError
from priveopdf.domain.jobs import JobRequest, JobResult, SignatureCheck, SignOptions
from priveopdf.engine.pdf_compression import (
    SignedPdfError,
    _reject_signatures,
    pdf_syntax_warnings,
    reject_decompression_bombs,
)
from priveopdf.engine.signature_mark import Box, apply_mark, field_box, known_mark
from priveopdf.utils.secure_paths import atomic_write_no_replace
from priveopdf.utils.validation import validate_pdf_inputs

if TYPE_CHECKING:
    from cryptography import x509
    from cryptography.hazmat.primitives.asymmetric import ec, rsa
    from pyhanko.sign.validation.pdf_embedded import EmbeddedPdfSignature

# The detached CMS builder needs the two signed byte ranges as one buffer.
MAX_SIGN_BYTES = 32 * 1024 * 1024
MAX_CERT_BYTES = 2 * 1024 * 1024
MAX_VERIFY_BYTES = MAX_SIGN_BYTES + 4 * 1024 * 1024


def _identity(info: os.stat_result) -> tuple[int, ...]:
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


@contextmanager
def _held(path: Path, maximum: int, expected: tuple[int, ...] | None = None) -> Iterator[BinaryIO]:
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        raise InputPathError() from None
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        actual = _identity(info)
        if not stat.S_ISREG(info.st_mode) or (expected is not None and expected != actual):
            raise InputPathError()
        if not 0 < info.st_size <= maximum:
            raise PdfModError(technical_detail="signature_limit")
        yield stream
        _unchanged(path, stream, actual)


def _unchanged(path: Path, stream: BinaryIO, expected: tuple[int, ...]) -> None:
    if (
        _identity(os.fstat(stream.fileno())) != expected
        or _identity(path.stat(follow_symlinks=False)) != expected
    ):
        raise InputPathError()


def _current(cert: x509.Certificate) -> bool:
    return cert.not_valid_before_utc <= datetime.now(UTC) <= cert.not_valid_after_utc


def _supported(cert: x509.Certificate) -> bool:
    from cryptography import x509
    from cryptography.hazmat.primitives.asymmetric import ec, rsa

    key = cert.public_key()
    permitted = (isinstance(key, rsa.RSAPublicKey) and key.key_size >= 2048) or (
        isinstance(key, ec.EllipticCurvePublicKey) and key.key_size >= 256
    )
    try:
        usage = cert.extensions.get_extension_for_class(x509.KeyUsage).value
    except x509.ExtensionNotFound:
        return permitted
    return permitted and (usage.digital_signature or usage.content_commitment)


def _check_one(signature: EmbeddedPdfSignature) -> SignatureCheck:
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec, rsa
    from pyhanko.sign.validation.generic_cms import validate_sig_integrity
    from pyhanko.sign.validation.status import SignatureCoverageLevel

    content = signature.signed_data["encap_content_info"].native
    if (
        str(signature.sig_object.get("/SubFilter"))
        not in {"/adbe.pkcs7.detached", "/ETSI.CAdES.detached"}
        or signature.md_algorithm not in {"sha256", "sha384", "sha512"}
        or not isinstance(content, dict)
        or content.get("content_type") != "data"
        or content.get("content") is not None
        or len(signature.signed_data["signer_infos"]) != 1
    ):
        return SignatureCheck("unsupported")
    if signature.evaluate_signature_coverage() != SignatureCoverageLevel.ENTIRE_FILE:
        return SignatureCheck("partial")
    cert = x509.load_der_x509_certificate(signature.signer_cert.dump())
    if not _supported(cert):
        return SignatureCheck("unsupported")
    # Deliberately no trust evaluation, OS trust store, timestamp, OCSP or CRL.
    # Both whole-file coverage and CMS integrity are required for an intact status.
    intact, valid = validate_sig_integrity(
        signature.signer_info, signature.signer_cert, "data", signature.compute_digest()
    )
    if not (intact and valid):
        return SignatureCheck("invalid")
    key = cert.public_key()
    if not isinstance(key, (rsa.RSAPublicKey, ec.EllipticCurvePublicKey)):
        return SignatureCheck("unsupported")
    kind = "RSA" if isinstance(key, rsa.RSAPublicKey) else "EC"
    # Structural indicators only. validate_sig_integrity also checks any
    # signing-certificate binding against the actual signer certificate.
    profile = "cms"
    if str(signature.sig_object.get("/SubFilter")) == "/ETSI.CAdES.detached":
        profile = "cades"
        attrs = [a["type"].native for a in signature.signer_info["signed_attrs"]]
        if (
            attrs.count("signing_certificate_v2") == 1
            and "signing_time" not in attrs
            and signature.sig_object.get("/M")
        ):
            profile = "pades"
    return SignatureCheck(
        "intact" if _current(cert) else "outside_validity",
        cert.fingerprint(hashes.SHA256()).hex(),
        profile,
        f"{kind} {key.key_size} · SHA-{signature.md_algorithm[3:]}",
        cert.not_valid_before_utc.strftime("%Y-%m-%d %H:%M:%S"),
        cert.not_valid_after_utc.strftime("%Y-%m-%d %H:%M:%S"),
    )


def _verify(stream: BinaryIO) -> SignatureCheck:
    from pyhanko.pdf_utils.reader import PdfFileReader

    stream.seek(0)
    reader = PdfFileReader(stream, strict=True)
    if reader.encrypted:
        return SignatureCheck("unsupported")
    signatures = reader.embedded_signatures
    if not signatures:
        return SignatureCheck("missing")
    if len(signatures) != 1:
        return SignatureCheck("multiple")
    return _check_one(signatures[0])


def verify_signature(path: Path) -> SignatureCheck:
    try:
        with _held(path, MAX_VERIFY_BYTES) as stream:
            return _verify(stream)
    except PdfModError as error:
        return SignatureCheck(
            "limit" if error.technical_detail == "signature_limit" else "unavailable"
        )
    except Exception:  # noqa: BLE001 - no parser messages, certificate names or paths leave the worker
        return SignatureCheck("unsupported")


def _validate_document(
    source: BinaryIO, options: SignOptions | None = None
) -> tuple[Box, int] | None:
    placement = None
    try:
        with pikepdf.open(source, attempt_recovery=False, suppress_warnings=True) as pdf:
            if pdf.is_encrypted or not len(pdf.pages):
                raise PdfModError(technical_detail="signature_source")
            reject_decompression_bombs(pdf)
            if pdf_syntax_warnings(pdf):
                raise PdfModError(technical_detail="signature_source")
            _reject_signatures(pdf)
            if options and options.visible_page:
                placement = field_box(pdf, options.visible_page, options.position)
    except SignedPdfError:
        raise PdfModError(technical_detail="signature_already_signed") from None
    except pikepdf.PdfError:
        raise PdfModError(technical_detail="signature_source") from None
    source.seek(0)
    return placement


def _load_credentials(
    bundle: BinaryIO, password: str
) -> tuple[rsa.RSAPrivateKey | ec.EllipticCurvePrivateKey, x509.Certificate]:
    from cryptography.hazmat.primitives.asymmetric import ec, rsa
    from cryptography.hazmat.primitives.serialization.pkcs12 import load_key_and_certificates

    try:
        key, cert, _ = load_key_and_certificates(
            bundle.read(MAX_CERT_BYTES + 1), password.encode("utf-8")
        )
    except (TypeError, ValueError):
        raise PdfModError(technical_detail="signature_credentials") from None
    if (
        cert is None
        or not isinstance(key, (rsa.RSAPrivateKey, ec.EllipticCurvePrivateKey))
        or not _supported(cert)
    ):
        raise PdfModError(technical_detail="signature_key")
    if not _current(cert):
        raise PdfModError(technical_detail="signature_dates")
    return key, cert


def _pades_cms(
    digest: bytes,
    key: rsa.RSAPrivateKey | ec.EllipticCurvePrivateKey,
    certificate: x509.Certificate,
) -> bytes:
    """Assemble the detached CAdES object synchronously, without an event loop."""
    from asn1crypto import cms
    from pyhanko.keys.internal import (
        translate_pyca_cryptography_cert_to_asn1,
        translate_pyca_cryptography_key_to_asn1,
    )
    from pyhanko.sign.general import as_signing_certificate_v2, simple_cms_attribute
    from pyhanko.sign.signers import SimpleSigner
    from pyhanko_certvalidator.registry import SimpleCertificateStore

    cert = translate_pyca_cryptography_cert_to_asn1(certificate)
    signer = SimpleSigner(
        cert, translate_pyca_cryptography_key_to_asn1(key), SimpleCertificateStore()
    )
    # The claimed time belongs in the PDF /M, never in a CMS signingTime
    # attribute for this profile. Bind the signing certificate to the signature.
    attrs = cms.CMSAttributes(
        [
            simple_cms_attribute("content_type", "data"),
            simple_cms_attribute("message_digest", digest),
            simple_cms_attribute("signing_certificate_v2", as_signing_certificate_v2(cert)),
        ]
    )
    info = signer.signer_info("sha256", attrs, signer.sign_raw(attrs.dump(), "sha256"))
    data = cms.SignedData(
        {
            "version": "v1",
            "digest_algorithms": [info["digest_algorithm"]],
            "encap_content_info": {"content_type": "data"},
            "certificates": [cert],
            "signer_infos": [info],
        }
    )
    return cms.ContentInfo({"content_type": "signed_data", "content": data}).dump()


def _sign(
    source: BinaryIO, output: BinaryIO, bundle: BinaryIO, password: str, options: SignOptions
) -> None:
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.serialization import pkcs7
    from pyhanko.pdf_utils.generic import IndirectObject
    from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
    from pyhanko.sign.fields import SigFieldSpec, SigSeedSubFilter
    from pyhanko.sign.signers import constants
    from pyhanko.sign.signers.cms_embedder import PdfCMSEmbedder, SigIOSetup, SigObjSetup
    from pyhanko.sign.signers.pdf_byterange import SignatureObject

    pades = options.pades
    placement = _validate_document(source, options)
    key, cert = _load_credentials(bundle, password)
    writer = IncrementalPdfFileWriter(source, strict=True)
    if pades:
        writer.ensure_output_version(version=(1, 7))
        if writer.output_version < (2, 0):
            writer.register_extension(constants.ESIC_EXTENSION_1)
    # The synchronous embedder avoids sockets, including an asyncio wakeup
    # socketpair, which the document worker profile deliberately forbids.
    field_name = "Priveo_" + uuid.uuid4().hex
    spec = None
    if placement:
        spec = SigFieldSpec(field_name, on_page=options.visible_page - 1, box=placement[0])
    embedder = PdfCMSEmbedder(new_field_spec=spec).write_cms(field_name, writer)
    field_ref = next(embedder)
    timestamp = datetime.now(UTC)
    if placement:
        if not isinstance(field_ref, IndirectObject):
            raise PdfModError(technical_detail="signature_placement")
        apply_mark(writer, field_ref.get_object(), placement[1], cert, timestamp, pades)
    placeholder = SignatureObject(
        timestamp=timestamp,
        subfilter=SigSeedSubFilter.PADES if pades else SigSeedSubFilter.ADOBE_PKCS7_DETACHED,
        bytes_reserved=32768,
    )
    embedder.send(SigObjSetup(sig_placeholder=placeholder))
    prepared = embedder.send(SigIOSetup(md_algorithm="sha256", output=output))
    if not isinstance(prepared, tuple):
        raise PdfModError(technical_detail="signature_failure")
    digest = prepared[0]
    if output.seek(0, os.SEEK_END) > MAX_VERIFY_BYTES:
        raise PdfModError(technical_detail="signature_limit")
    if pades:
        cms = _pades_cms(digest.document_digest, key, cert)
    else:
        output.seek(0)
        data = output.read(digest.reserved_region_start)
        output.seek(digest.reserved_region_end)
        data += output.read()
        cms = (
            pkcs7.PKCS7SignatureBuilder()
            .set_data(data)
            .add_signer(cert, key, hashes.SHA256())
            .sign(
                serialization.Encoding.DER,
                [pkcs7.PKCS7Options.Binary, pkcs7.PKCS7Options.DetachedSignature],
            )
        )
    embedder.send(cms)
    embedder.close()
    output.flush()
    output.seek(0)
    source.seek(0)
    while block := source.read(1024 * 1024):
        if block != output.read(len(block)):
            raise PdfModError(technical_detail="signature_integrity")
    if placement:
        output.seek(0)
        with pikepdf.open(output, attempt_recovery=False, suppress_warnings=True) as pdf:
            page = pdf.pages[options.visible_page - 1]
            field = pdf.Root.AcroForm.Fields[-1]
            if (
                str(field.T) != field_name
                or field.P.objgen != page.obj.objgen
                or tuple(field.Rect) != placement[0]
                # A deleted annotation is still listed, as null.
                or not any(w is not None and w.objgen == field.objgen for w in page.obj.Annots)
                or not known_mark(field, placement[1])
            ):
                raise PdfModError(technical_detail="signature_placement")
    report = _verify(output)
    if (
        report.status != "intact"
        or report.fingerprint != cert.fingerprint(hashes.SHA256()).hex()
        or report.profile != ("pades" if pades else "cms")
    ):
        raise PdfModError(technical_detail="signature_integrity")


def run_signing_job(job: JobRequest, started: float) -> JobResult:
    options = job.require_options(SignOptions)
    pdf, pfx = job.input_files
    validate_pdf_inputs((pdf,), minimum_count=1)

    def write(output: BinaryIO) -> None:
        with (
            _held(pdf, MAX_SIGN_BYTES, options.source_identity) as source,
            _held(pfx, MAX_CERT_BYTES, options.certificate_identity) as bundle,
        ):
            _sign(source, output, bundle, job.password or "", options)

    try:
        target = atomic_write_no_replace(
            options.output_path,
            write,
            job.input_files,
            allowed_dir=job.output_dir,
            required_suffix=".pdf",
        )
    except PdfModError:
        raise
    except Exception:  # noqa: BLE001 - never expose certificate or parser exceptions
        raise PdfModError(technical_detail="signature_failure") from None
    return JobResult(
        True,
        (target,),
        (),
        "PDF signé et vérifié.",
        duration_ms=int((time.monotonic() - started) * 1000),
    )
