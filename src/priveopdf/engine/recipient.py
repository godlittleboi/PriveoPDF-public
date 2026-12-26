"""Recipient encryption using pyHanko's PDF public-key security handler."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from asn1crypto import x509 as asn
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from pyhanko.pdf_utils import crypt, reader, writer
from pyhanko.pdf_utils.crypt.pubkey import RecipientEncryptionPolicy

from priveopdf.domain.errors import PdfModError
from priveopdf.engine.pdf_signing import _validate_document


def certificate(key: Path) -> tuple[asn.Certificate, str]:
    raw = key.read_bytes()
    cert = (
        x509.load_pem_x509_certificate(raw)
        if b"-----BEGIN CERTIFICATE-----" in raw
        else x509.load_der_x509_certificate(raw)
    )
    pub = cert.public_key()
    if not isinstance(pub, rsa.RSAPublicKey) or pub.key_size < 2048:
        raise ValueError("recipient")
    if not cert.not_valid_before_utc <= datetime.now(UTC) <= cert.not_valid_after_utc:
        raise ValueError("expired")
    usage = cert.extensions.get_extension_for_class(x509.KeyUsage)
    if not usage.value.key_encipherment:
        raise ValueError("usage")
    return asn.Certificate.load(cert.public_bytes(serialization.Encoding.DER)), cert.fingerprint(
        hashes.SHA256()
    ).hex(":")


def recipient_copy(
    source: Path, target: Path, keys: list[Path], password: str, decrypt: bool
) -> None:
    if not 1 <= len(keys) <= 8:
        raise ValueError("recipient")
    with source.open("rb") as original:
        if not decrypt:
            try:
                _validate_document(original)
            except PdfModError as error:
                if error.technical_detail != "signature_already_signed":
                    raise
                raise ValueError("signed") from None
        pdf = reader.PdfFileReader(original, strict=True)
        if decrypt:
            if len(keys) != 1 or not isinstance(pdf.security_handler, crypt.PubKeySecurityHandler):
                raise ValueError("encrypted")
            credential = crypt.SimpleEnvelopeKeyDecrypter.load_pkcs12(
                str(keys[0]), passphrase=password.encode() or None
            )
            if (
                credential is None
                or pdf.decrypt_pubkey(credential).status == crypt.AuthStatus.FAILED
            ):
                raise ValueError("credential")
            if pdf.embedded_signatures:
                raise ValueError("signed")
        count = int(pdf.root["/Pages"]["/Count"])
        if not 1 <= count <= 500:
            raise ValueError("limit")
        output = writer.copy_into_new_writer(pdf)
        if not decrypt:
            certs = [certificate(key)[0] for key in keys]
            output.encrypt_pubkey(certs, policy=RecipientEncryptionPolicy(prefer_oaep=True))
        with target.open("xb") as out:
            output.write(out)
    with target.open("rb") as stream:
        check = reader.PdfFileReader(stream, strict=True)
        if decrypt:
            if check.encrypted or int(check.root["/Pages"]["/Count"]) != count:
                raise ValueError("verify")
            stream.seek(0)
            _validate_document(stream)
        elif (
            not isinstance(check.security_handler, crypt.PubKeySecurityHandler)
            or not check.encrypted
        ):
            raise ValueError("verify")
