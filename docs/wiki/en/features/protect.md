# Protect PDF

## What it does

Choose password protection, certificate signing or an integrity check on a signed PDF.

## How to use it

Open **Protect PDF** from the home screen or **Tools**. Choose a PDF. For
**Protect with a password**, enter a new password and confirm it. Use a long passphrase and keep it: PriveoPDF cannot
recover it. A copy `<name>_protected.pdf` is proposed in the PDF's folder
(**CHANGE…** for another destination); then click **PROTECT PDF**.
You can cancel while processing. **Show/Hide** next to each field lets you check
what you are typing.

To restrict usage, select **Disallow printing**, **Disallow copying** or
**Disallow editing** in any combination. Enter and confirm a separate **Owner
password**. Keep it private and share only the opening password with recipients.
Without restrictions, the second password is unnecessary. The choices reset
when you change the PDF or leave the tool.

To keep a single file, select **Replace this PDF**. The box is cleared for each
new PDF and when leaving the tool.
Confirm when starting: after success, the name stays the same and the previous
version is not kept. An error or cancellation before saving leaves it intact.

For certificate signing or verification, follow the [Sign PDF](sign_pdf.md)
steps. The PAdES-B-B and CMS options, consent before signing and optional
fingerprint check are the same. Verification creates no file.

## Result

Signing adds a revision to a copy and preserves the original pages. The app
checks the signed copy and the certificate fingerprint before saving. To add a signed box, choose a page and position as in [Sign PDF](sign_pdf.md). To add a drawing, use **Edit PDF** before signing.

Verification reports whether the signature covers the entire file and whether
the signed data is intact. Compare the displayed SHA-256 fingerprint with one
you obtain from the signer through a separate trusted channel.

In password mode, the PDF uses AES-256 encryption. PriveoPDF reopens the copy to check permissions
and, when restrictions apply, both passwords. The result appears below the button.
**OPEN PDF** opens its protected state in
PriveoPDF with an **Unlock PDF** button. To read its pages while keeping the
protection, open it in your usual PDF reader.
By default a copy is created and the original stays unchanged. Only selecting
**Replace this PDF** and confirming allows the original to be replaced.

## Limits

The masked password fields are cleared after starting or leaving the tool.
The password is not saved in preferences or logs. It travels only in memory
during processing; immediate physical erasure of all memory copies is not guaranteed.
The limit is 127 UTF-8 bytes (accented characters may use several bytes), with
no null character or line break. Spaces are not trimmed.
A password that some readers would change or refuse is not accepted: ², µ, ½, emoji,
non-breaking space, Hebrew or Arabic mixed with other characters.
Password protection and signing refuse encrypted or already signed PDFs
and files whose integrity cannot be checked. Unlock a copy first to change its password.

Readers can ignore permission flags. They cannot prevent screenshots or stop
someone with the opening password from making an unlocked copy. Editing
restrictions also cover annotations, forms and page assembly. Accessibility
tools remain allowed. Encryption does not remove metadata or guarantee PDF/A
compliance.

Signing accepts a PDF up to 32 MiB and a password-protected PKCS#12 file up
to 2 MiB. The certificate must be within its validity period today and allow
signing with an RSA key of at least 2048 bits or an EC key of at least 256 bits.
The copy receives a detached SHA-256 signature without an external timestamp
or intermediate certificate chain.

Offline verification accepts an unencrypted PDF up to 36 MiB with a single
supported detached signature (CMS or CAdES, SHA-256, SHA-384 or SHA-512).
Data appended after signing prevents confirmation of whole-file integrity.
Basic verification does not establish the signer's identity, chain of trust,
revocation status or signing time. An intact signature can use a self-signed
certificate.

For optional checks against a local root, see [Sign PDF](sign_pdf.md).
