# Compare PDF

## What it does

See two versions side by side, with a separate check of the selectable text.

## How to use it

Open **Compare PDF**, then choose a PDF in each column. Both previews follow
the page selector. Use **Show text** to read the extracted text. When it differs, both views jump to the first change.
For previews of matching pixel dimensions, **Show changes** displays
the pixel differences on the right. Matching areas are white.

In text mode, **Next change** and **Previous change** step through additions, deletions and replacements on the page. Each side has its own line number. In visual mode, the counter shows the exact number of changed preview pixels. **Next change** zooms into the same area on both sides. Pixel coordinates start in the upper left corner. Step back before the first area for a full page view.

Choose **Structure** for document-wide counts of links, comments, forms and
other items and the presence of Info and XMP. Different rows come first.
Clear the checkbox to return to the pages.

## Result

The message below the previews applies to the displayed page. It compares
the page dimensions, rendered pixels and extracted text. No files are written.
Leaving the tool clears the comparison.

## Limits

The preview is 1,000 pixels on its longest side. Very small changes can go
unnoticed. Similar previews do not prove file identity. No OCR, automatic
page alignment, signature validation or metadata value comparison is performed. Matching counts do not imply matching contents.
Unlock protected files first. Text is limited to 100,000 characters per page.
Nearby changes may be grouped. The comparison shows up to 250 text groups per page, grouping remaining changes in the last one.
