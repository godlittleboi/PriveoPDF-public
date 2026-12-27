# PriveoPDF 0.2.2

Changes since 0.2.1. See
[the source manifest](PUBLIC_SOURCE_MANIFEST.json) for the exact revision.

- The update check still finds the latest version when GitHub refuses requests from your internet address, which often happens with a shared VPN. If the download page fails too, the message says when to try again.
- Text recognition reads bordered tables in a scan, such as the lines of an invoice. They could be skipped without a message.
- Conversions to Word, Excel and PowerPoint keep the columns of a page with a lone colon, dash or blank line to fill in.
- A digit or sign that the PDF encodes badly no longer disappears in silence during a conversion.
- A PDF with a truly empty page is no longer refused as damaged.
- Small windows no longer flash when a tool or a PDF opens, and keyboard shortcuts work as soon as a PDF is open.
- Canceling a task or closing PriveoPDF at the wrong moment no longer leaves an idle process behind.

## 0.2.1

Changes since 0.2.0.

- Damaged or incomplete PDF files are reported as soon as they load. Page tools no longer save copies with blank or missing pages.
- Create PDF keeps tracked insertions, content controls, dates, sections and grouped slide text. It stops with a reason when text cannot be placed.
- Photocopy, Redact, Convert and Print refuse a filled form instead of losing its answers, and suggest a flattened copy first.
- Text corrections redraw the word when the PDF font lacks a letter. Flattened answers and recognized text stay in place on unusual pages.
- Page tools ask you to reload a PDF that another application changed. The advanced field and the thumbnails always show the same selection, and “1 2” is no longer read as page 12.
- Past 100 open documents, PriveoPDF names the files left aside and keeps the ones you just chose.
- Word, Excel and PowerPoint to PDF write default dates and amounts for the region of your session.
- After a crash, the next start clears the temporary files of the previous session.
- A rare freeze while the pages of a PDF are displayed is fixed.
- PDF files saved by Acrobat for fast web view are no longer refused as damaged. Redact, and Convert to images or slides, accept up to 500 pages again.
- Conversions keep table columns on rotated pages and hyphens in references such as “ISO-9001”. Phone photos, 16-bit gray images and wide color profiles are kept intact.
- The editor keeps the size and color of existing annotations, and recovers an interrupted draft after you open another PDF.
- Unlock and Protect handle accented passwords. A deep clean also removes the image or video that a phone hides inside a photo.
- Email drafts include the PDF with Thunderbird installed as a .deb package. With other email apps, PriveoPDF tells you to check the attachment.
- The Linux package now runs Word, Excel and PowerPoint conversion, scanning, web links, email drafts, **Open folder**, privacy checks, certificate encryption, object editing and signature evidence. PDF/A export and offline summary or translation stay hidden because their components are not in the package.

## 0.2.0

Changes since 0.1.0.

- Search 28 tools by name or format, filter by task and open the first result from the keyboard.
- Write directly on a page, style selected words, insert tables and paste images. Save editable annotations or merge the additions into a copy.
- Add a visible signature or use a certificate to sign a PDF. Integrity checks alone cannot establish a signer’s identity.
- Reuse saved workflows, compare drafts, fill out forms and review information before sharing.
- Convert common Office formats, recognize scanned text in batches and verify PDF/A-2b exports with separately installed [local tools](docs/INSTALL_DEV.md).
- Keep text and negative amounts outside a selection intact when joining styled lines. PriveoPDF refuses ambiguous edits.

[Download the stable Linux package](https://github.com/godlittleboi/PriveoPDF-public/releases/latest) or [run from source](docs/INSTALL_DEV.md).
