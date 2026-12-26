# Convert PDF

## What it does

Export PDF pages as **JPG**, **PNG** images, **text (.txt)** or **ODT, ODS, ODP, DOCX, XLSX, PPTX** from one tool.
Processing stays local and the source PDF remains unchanged.

**PDF/A-2b** creates an image archive with an sRGB color profile. The resolution determines sharpness. Links are inactive. The default copy contains images only. Choose **Keep selectable text** to recover existing text. Changing the PDF clears this choice. Hidden text may become readable. Scanned pages without text stay as images. If no selected page has text, run OCR first. Words and their counts are compared per page after reopening. Any mismatch blocks the copy. Reading order and selection positions may vary. Flatten forms first. Each page is checked, then veraPDF validates the entire copy offline. A failure prevents publication. This check verifies the PDF/A-2b profile without authenticating the content. The format is listed only when the validator is installed. The `.deb` package does not include it. When running from source, place OpenJDK 21 under `.venv/opt/archival/jre` and the veraPDF 1.30.4 CLI file at `.venv/opt/archival/vera/bin/cli.jar`.

## How to use it

Open **Convert PDF** from the home screen, **Tools** or an open PDF. Drop your
PDF and choose the **Output format**:

- **JPG** or **PNG**: one image per page. Choose the resolution, from 72 to
  300 dpi (150 by default), and the destination folder.
- **TXT**: extract selectable text to a UTF-8 file. The resolution setting is
  hidden. A name such as `report_text.txt` is proposed.
- **ODT** and **DOCX** provide editable text with page breaks. DOCX approximates the first page’s size and orientation, text sizes, indents and table column widths.
- **ODS** and **XLSX** create a sheet per page. ODS splits columns on tabs. XLSX also uses spacing and alignment to recover columns and empty cells. Values remain text even when starting with an equals sign. DOCX and XLSX also estimate blank cells from repeated alignment, even when no row is complete.
- **ODP** and **PPTX** show one picture per slide. PPTX uses the first page’s proportions. Select **Editable text boxes without images** to place only selectable text on blank slides. Nearby lines with the same indent can form one editable block.

With clearly drawn borders, **DOCX**, **XLSX** and **PPTX** in editable text mode can recover cells merged across rows or columns. Line breaks stay in the same cell. You can edit each table in your office suite.

When two tables share a top edge and sit side by side, Word places them in adjacent cells and Excel leaves an empty column between them. Margin notes may move below the tables. Choose **PPTX** with editable text to keep notes in place.

Leave **Pages to convert** blank for all pages, or enter a selection such as
`1-3,5`. Pages are processed in document order. Click **CONVERT THE PDF**.
You can cancel while processing.

## Result

For JPG and PNG exports, press **Ctrl+Shift+P** to open **Before / After**.
If you selected `2,4`, the first image appears next to page 2 and the second
next to page 4. Pages you skipped have no corresponding image. The preview
scales large images down for display. If an image is replaced or deleted,
its preview disappears.

The result stays on the page with the created files and **OPEN FOLDER**.
By default, images use the PDF name and source page number, for example
`report_page-1.jpg`. With [neutral output names](../privacy.md), the first page
becomes `document_page-1.jpg`. If any name already exists, choose another folder:
existing files are never replaced. Proposed text filenames use `-2`, `-3`,
and so on when needed. An error or cancellation publishes no partial output.

## Limits

The source PDF may contain up to 2,000 pages for TXT and 500 for other formats.
Total output is limited to 256 MiB, with up to 20 million pixels per page. Lower resolution reduces file
size and sharpness. Images include visible annotations; links, interactive
forms and digital signatures do not remain interactive features in the result.

Check merged cells before reusing the data. Faint or broken borders and nested tables may produce text blocks or estimated columns. Border detection covers tables of up to 64 columns, 256 rows and 5,000 cells on pages of up to 1,800 points per side and 900,000 square points.

Text exports may reveal hidden content. Check columns, tables and word order. Layout is estimated for pages up to 5,000 words and 100,000 characters. If unavailable, DOCX and XLSX use plain lines. For PPTX, use image slides in this case. The content XML limit is 16 MiB.

TXT is limited to 16 MiB in total and one million characters per page.
It preserves neither layout nor images and does not recognize scanned text.
If no selectable text is found, no file is created: use
[Recognize text (OCR)](ocr_pdf.md), then convert the resulting copy.
Unlock PDFs that require a password to open first.
Documents with a detected digital signature and interactive content whose
appearance cannot be preserved are refused. For a filled form, first create a
flattened copy with [PDF forms](pdf_forms.md) or, if it refuses the form, print it
to PDF from your usual reader.
