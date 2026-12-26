# Excel to PDF (XLS, XLSX, ODS)

## What it does

Export a document using its print layout.

## How to use it

Choose a file or drop it on the card. Select the visible sheets to include. Check the workbook print ranges. Select a destination and convert. Choose **Fit columns to one page wide** to scale a wide table within its print area. Rows can continue onto other pages. Check that the text remains readable.

To repeat the action, open **More** then **Batch processing** and choose
**Same action on other files…**. Confirm your selection. Selecting all sheets
exports every visible sheet in each workbook. A partial selection matches
visible sheets by exact name, even if their order changes. A missing sheet
skips that workbook. The queue keeps the width setting. Check details and the
destination folder before running the queue.

## Result

One local PDF. The source is preserved. PDF links and annotations are removed.

## Limits

Requires LibreOffice, python3-uno, Bubblewrap and prlimit on Linux. Macros and link updates are disabled. Fonts and page breaks can vary. A date or amount without a precise format in the workbook follows your session language, as in LibreOffice: 12 March reads 12/03 in the United Kingdom and 3/12 in the United States. An unspecified currency and calculations on dates or numbers typed as text follow it too. Without a saved page setup, the paper is that region's: A4 in the United Kingdom, Letter in the United States. Input limit of 64 MiB.
