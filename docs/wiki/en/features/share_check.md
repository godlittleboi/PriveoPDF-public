# Check before sharing

## What it does

Inspect Info and XMP properties, edit selected fields in a copy, remove global
metadata, deep clean a copy or rebuild pages as images. Both values remain visible
when Info and XMP disagree.

## How to use it

Open **Check before sharing** from Home or **Tools**, then select a PDF. A
sentence sums up the inspection, then an **Item · In this PDF · To do** table
lists the metadata found (title, author, dates…) and the items to review
(links, comments, attachments…), with the useful action. **Technical
details** (folded) shows Info, XMP and every raw property. Incomplete analysis reports
lower bounds: zero does not then establish absence. Its cause appears on the
next line (unreadable file, inspection limit reached, time limit exceeded…).

For an already open document, **Tools → Check before sharing** starts inspection
automatically. When switching documents quickly, the report describes the last
selected document. **Cancel** or leaving the page stops inspection and any pending
restart; returning to the tool starts inspection again.

**Remove metadata** is selected by default. A copy `<name>_no-metadata.pdf` is
proposed (**CHANGE…** for another destination); run the action. If no global containers exist, no file is created; photocopy remains
available.

**Edit metadata** always creates a copy, named `<name>_metadata.pdf` by
default. Enter a title, author, subject or keywords (up to 256 printable
characters per field). Leave a field blank to keep its current value. Check
**Remove** to delete that field. Click **EDIT METADATA**. If the values
already match, no file is created.

Only standard document properties (Info) change. XMP properties remain intact,
so some readers may still display previous values. Compare both in **Technical
details**. Use **Remove metadata** to remove both sets of properties.

**Which pages need a closer look?** The report lists pages with invisible,
very pale or tiny text, hidden notes or lines starting outside the visible
page or a simple rectangular clip. These clues may flag useful text such
as an OCR layer. Deep cleaning preserves page text. Review pages still listed
under **After**. To remove invisible text, check the photocopy preview before
exporting.

**Text under a rectangle?** This row flags pages where a filled rectangle
or a simple annotation appears to cover the start of a line. A name or
number under a white mask can remain searchable even after flattening.
The report lists page numbers without quoting the text. Images, complex
shapes and masks in the middle of a line can go undetected. Check each
area and use [Redact PDF](redact_pdf.md) to remove sensitive details from
a copy. Cleaning can remove an annotation and expose the text beneath it.

**JPEG photos.** Only deep cleaning removes APP1 (EXIF, XMP), APP13 and
comments found in the headers of separate JPEG images. It also removes the
second image or video that a phone stores after the photo shown; the visible
image does not change. It preserves the ICC colour profile and checks the
decoded pixels. Other data may remain,
including in inline images. The report checks up to 500 pages and 64 MiB of
single-filter JPEGs. Tagged photos are limited to 20 million pixels each
and 50 million in total. Combined JPEG filters or exceeding these limits
make the report incomplete and prevent deep cleaning.

**Deep clean** proposes a separate copy named `<name>_cleaned.pdf`.
Review the **Before** column, then confirm removal of global metadata,
annotations, links, forms and answers, actions, bookmarks and accessibility tags.
If the report detects attachments, it shows their count and requires a second
confirmation to remove them. No attachments are opened. The original stays intact.

After verification, the **After** column shows the page count, Info and XMP
status and results for the inspected categories. A dash means a result
is unavailable. An incomplete inspection, a changed source, a password, layers,
pending redactions or detected residual items prevent creation of the copy.
The check visits up to 50,000 items and compares up to 64 MiB of raw page
drawing instructions.

**Review the pages.** Removing an annotation can reveal what it covered.
Invisible text, including OCR, images and embedded image data can remain.
Deep cleaning does not redact page content or guarantee anonymity. Check
the proposed filename before sharing as well.

For **Photocopy PDF — images only**, read the warning and prepare the preview.
Browse pages and zoom to check small text. The preview shows the rebuilt PDF
using the same settings as export. Until the preview is ready, the button stays greyed out with the reason below
it. A copy `<name>_photocopy.pdf` is proposed; click **CREATE PHOTOCOPY**. Cancel during rendering or verification. A changed source requires
a new preview. A filled form is refused: first create a
flattened copy with [PDF forms](pdf_forms.md) or, if it refuses the form, print it
to PDF from your usual reader.

Only global removal and photocopy offer **Replace this PDF**. Each
replacement requires confirmation. For photocopy, the confirmation also
reminds you that the document will lose text and interactive features.

## Result

The result appears below the button, with sizes before and after. Inspection
is recalculated from the result. **OPEN PDF** opens the PDF and **OPEN FOLDER**
its folder.
Standard mode removes global Info and XMP while preserving text, annotations,
links, forms and attachments. Photocopy keeps page images only: no selectable
text, OCR or original hidden objects. Filenames and visible information are
not anonymized.

## Limits

Candidate fix #284 adapts memory protection to the Beta launcher.
Photocopy still requires validation on Linux Mint: preview, export, cancellation
and memory limits. Only tick checks actually performed in Beta.

Photocopy requires Linux 6.5+, user systemd 255+, libsystemd0, cgroups v2,
bubblewrap and the launcher's Landlock/seccomp protections.
If memory protection is unavailable or the budget is reached, no output is
published. Windows is not qualified.
The profile uses colour, 200 dpi and lossless compression; size may increase
and sharpness decrease at high zoom. Limits: 500 pages, 20 million pixels per
page, 256 MiB of total pixels, 1.5 GiB group memory, no swap and 120 seconds per
operation. Reaching a limit never silently reduces quality. Applied signatures
prevent transformations; inspection remains available. First unlock a PDF
that needs a password.
No PDF/A or PDF/UA compliance, general safety or anonymity is certified.
Private temporary files are cleaned up; physical secure erasure from disk or
backups is not promised.
