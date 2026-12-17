# Sign PDF

## What it does

Sign a copy with your certificate or check an existing signature offline.

## How to use it

1. Review the final PDF. To add a drawing, use [Edit PDF](edit_pdf.md) first. A drawing alone does not sign the file data.
2. Choose **Sign with a certificate**. Keep **PAdES-B-B** to bind the certificate to the signature or choose **CMS** if the recipient requires it.
3. To add a visible mark, select **Show the certificate signature on a page**. Choose the page and one of six positions. The preview shows where the white box will appear. Check that it covers no important content.
4. Select your PKCS#12 file (.p12 or .pfx), enter its password and check the destination. Tick the consent box and click **Sign copy**.

To check the copy, open it and select **Verify a signature**. If you obtained the certificate's SHA-256 fingerprint independently, enter its 64 hexadecimal digits before running the check. Spaces and colons are accepted. No password is required.

## Result

The signature is invisible by default. The optional box is part of the signed data. It shows the certificate common name, format, the first 16 characters of the SHA-256 fingerprint and the UTC date and time from this computer. Always check the signature and the full fingerprint in the tool.

The PDF includes your public certificate, which can reveal your identity. The private key stays local. The original remains intact. PriveoPDF checks the integrity of the copy and the certificate before saving.

Verification shows the fingerprint, public key type and certificate dates in UTC. If the fingerprint differs, contact the signer before relying on the document. The comparison checks the exact certificate, including in batch mode.

### Verify with local evidence

In **Verify a signature**, select **Verify with local evidence…**. Basic and batch checks cover integrity, certificate dates and fingerprint comparison.

1. Select a valid self-signed public root verified through an independent channel. The application does not automatically trust system roots or certificates in the PDF.
2. To identify the signing certificate, supply the expected public certificate or its SHA-256 fingerprint. A match identifies that specific certificate. It cannot establish the legal identity of its holder.
3. Add the timestamp authority (TSA) root if different. Select intermediate certificates and revocation evidence for both chains together. Supply up to eight files of 2 MiB each, roots included. Use one public X.509 certificate per PEM or DER file. Keep private keys separate.
4. Choose one current revocation list per authority (.crl in PEM or DER) or one current OCSP response per certificate (.ocsp or .ors in DER). Do not mix methods. OCSP checking requires a certificate that specifies this service. Evidence must specify a next update.
5. Select **Check evidence**. Read the certificate match, path to root, revocation and signature timestamp separately. An established path may include a revoked certificate. Check unresolved results with the authority.

This offline check uses the computer’s current time. It requires currently valid certificates and does not reconstruct historical validation. It can verify an RFC 3161 timestamp token embedded in the signature with corresponding TSA revocation evidence. It does not request a new timestamp or download evidence.

## Limits

Only a single signature covering the entire file is supported. Detected PAdES markers do not establish legal compliance. Time comes from the computer. The basic check does not validate identity, chain of trust, revocation or timestamps. A self-signed certificate can pass the integrity check. See [size and key limits](protect.md).

The name may be shortened or replaced by X.509 when missing or unsupported by the font. Very small or unusual pages may prevent placement. Readers that hide form fields may hide the box. In batch mode the chosen page and your consent apply only to the selected PDF.
