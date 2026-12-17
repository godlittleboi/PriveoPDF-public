# Compress PDF

## What it does

Reduce the size of a PDF or prepare a copy for progressive web viewing.
Savings depend on the document. A separate mode can try to repair the
internal index of a damaged PDF.

## How to use it

Open **Compress PDF** from Home or use **Tools** with an open PDF.
Drop one PDF, then choose:

- **No loss of quality**, selected by default: optimizes the file without degrading
  images or changing their resolution.
- **Stronger reduction** lets you choose **JPEG quality** from 40 to 95
  (default 85). Lower values favor smaller files and may lose detail.
  To preserve small images, select **Only images of at least 1 megapixel**.
  The **Custom** preset keeps original image dimensions by default.
- **Screen** (96 dpi, quality 65), **Sharing** (150 dpi, quality 78) and **Print** (300 dpi, quality 92) set both resolution and quality. Edit either value to return to Custom. Select **Original size** to disable resizing.
- Resizing targets plain RGB and grayscale images placed directly on the page. It uses their largest placement on each page and never enlarges them. Images with masks, images over 20 million pixels and resizing without savings are skipped.

Use **Save preset** to store up to 20 named presets on this computer. Only the name, quality, resolution and large image filter are saved. Choose a preset to apply or delete it. Saving with the same name replaces its settings after confirmation.

With either setting, select **Optimize for web viewing** to let compatible
readers and servers display the first page before the download finishes.
This option does not publish anything online. It allows a larger copy and
resets when you change documents.

A destination file is proposed in the PDF's folder, for example
`report_compressed.pdf`; **CHANGE…** lets you pick another one. Click
**COMPRESS**. You can cancel while the operation is running.

### Repair the index on a copy

If a reader can no longer open your PDF, select **Repair index** and then
**REPAIR A COPY**. This option stays available when the initial check
reports an unreadable file. It never runs automatically.

Repair handles some missing indexes, invalid object offsets and incorrect object totals. A wrong page count can be corrected when the page list is simple and unambiguous.
The copy, for example `report_repaired.pdf`, is reopened with recovery disabled.
The structure, page dimensions and stream data are checked before saving the
copy. It may be larger. Check each page and keep your original. Missing content
cannot be recreated.

For a badly damaged PDF, select **Deep recovery** (up to 128 MiB). It also tries to restore a missing file trailer, data lengths and nested page counts. Remaining data must still be readable. Some metadata may already be lost. Check the contents against a reference copy if possible.

A page or a group of pages can also be recovered if the file still identifies its exact position. For example, if your reader skips page 2, PriveoPDF can reconnect it between pages 1 and 3 when its contents are intact, it fits the only empty slot in that group and all page counts agree. If two positions are possible, recovery stops.

No copy is created if no fault is detected or if the outcome is uncertain.
Signed PDFs, encrypted PDFs even without an opening password, forms and
documents with other errors are excluded. Image settings and web optimization
are unavailable in this mode.

## Result

After export, the result appears below the button: file created, original and
resulting sizes, size change and duration, with **OPEN PDF**, **OPEN FOLDER** and **CONTINUE WITH…**. Check pages, text and images. Your original
stays unchanged and an existing file is never replaced: the next destination
becomes `-2`, `-3`, and so on.

By default, only a smaller copy is saved. The web option saves the copy after
verifying its progressive layout (linearization), even without a reduction.
A positive percentage indicates an increase.

An integrity-check message means export was blocked, even if the PDF opens in
a reader. One known minor defect in the internal index is accepted after the
result is verified; other warnings block export. Your original remains
unchanged in every case.

## Limits

In compression mode, PDFs requiring a password to open and documents with a detected digital
signature are refused. Empty signature fields are accepted. When only
permission restrictions apply, the copy is unencrypted. No minimum saving is promised. Compression
does not remove metadata or add OCR. Process one file at a time. This operation does not certify PDF/A
or PDF/UA conformance.
