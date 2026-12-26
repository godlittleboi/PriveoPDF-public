# Create PDF

## What it does

Combine photos and images with one image per page, or convert a text file, spreadsheet or presentation
to PDF. Your files stay on this computer.

## How to use it

Open **Create PDF** from Home or **Tools**. Drop JPG, JPEG or PNG images or
one TXT, DOCX, ODT, HTML, XLSX, ODS, PPTX or ODP file here, or browse for them. To reorder images, select a row and
use **Up** and **Down** or drag the row. **Remove** keeps the original file on disk.

Choose A4, A5 or Letter and margins from 0 to 50 mm. Automatic orientation
matches each image and uses portrait pages for text. Check the destination
suggested from the first file and click **Create PDF**. You can cancel the job.

## Result

Images keep their proportions. Transparent areas become white. Text wraps and
flows across pages. Existing files are preserved. Open the PDF, open its folder
or continue with another tool.

For **DOCX and ODT** documents, paragraphs, recognized headings and simple
tables keep their reading order. Text wraps inside each cell. Explicit inline
page breaks and page breaks between pages exported by PriveoPDF are preserved.
Inline JPG and PNG images in the document body are centered under their
paragraph and keep their proportions.

An **XLSX or ODS** workbook becomes a grid for each visible nonempty sheet.
Row numbers and column letters are preserved across pages. In automatic mode,
sheets with five or more columns use landscape pages.

Each visible **PPTX or ODP** slide becomes a page, in landscape by default.
Text from simple text boxes and embedded JPG or PNG images is rearranged.
Notes, animations and master layouts are omitted. Check the PDF before sharing
because objects covered by other elements may become visible.

## Limits

Use up to 100 still images, at most 64 MiB and 20 million pixels each, with
a combined limit of 256 MiB of decoded RGB pixels. For searchable images,
use [Recognize text (OCR)](ocr_pdf.md) afterwards.
TXT files must use UTF-8 and Western European characters, including accents
and the euro sign. The limits are 1 MiB and 500 pages. An unsupported
character stops the conversion.

[HTML](html_to_pdf.md) (UTF-8, 1 MiB) supports lists, styles, tables and Base64-embedded PNG or JPEG images. DOCX and ODT files
are limited to 16 MiB with a main XML part up to 2 MiB and 12 cells per table
row. Columns have equal widths. Floating pictures, images in tables, original
styles, headers, notes and list numbers are left out. A chart is skipped in a
DOCX and stops an ODT. A text box, an inserted object, a form list or check
box, a nested table, a SmartArt or an equation stops the conversion: use
[Word to PDF](word_to_pdf.md).
Use up to 100 embedded images, subject to the same pixel limits. Linked or
cropped images can stop the conversion. Pagination may change and hidden
content may appear. Check the result before sharing. External resources
are never fetched.

Spreadsheets use saved values without opening links or recalculating formulas.
Results may be out of date. Dates and amounts may appear as raw numbers.
Charts, styles and images are skipped. A formula without a saved result may
stop the import. Check the values before sharing, especially data hidden by
formatting. Each sheet can have up to 52 columns, 10,000 nonempty rows and
100,000 cells in total, about 35,000 of them filled in an XLSX or 12,000 in an
ODS, fewer with formulas. Files are limited to 16 MiB and each XML part to 2 MiB.

Up to 100 slides and four images per slide. Text in tables and groups is
included. A SmartArt, an equation or an inserted object stops the conversion. A
chart is skipped in a PPTX and stops an ODP. In a PPTX, 3D models and form
controls are skipped. The slide number is included only if the file stores it. Dense slides, blank slides or slides without supported
content stop the import. The same file, XML and pixel limits apply. Use Western
European characters. Macros are never run and links are never followed.
