# Rotate pages

## What it does

Correct the orientation of a document or hide margins in a copy.
The tool opens in **Rotate** mode.

## How to use it

Open the PDF. The default target is **All pages**. Choose **Selected pages**
to work on checked thumbnails or **Active page** for the displayed page only.

- In **Rotate** mode, click **ROTATE LEFT** or **ROTATE RIGHT**. Each click
  adds a quarter turn and shows the resulting angle. Check the preview,
  then click **ROTATE PAGES**.
- In **Crop** mode, set the left, right, top and bottom margins from 0 to 45%
  each. A left margin of 10% hides a tenth of the visible width of each
  targeted page, even on previously rotated pages. Check the preview,
  then click **CROP PAGES**.

Check the proposed destination before you run the operation. Use **CHANGE…**
to choose another location.

## Result

A new PDF contains the modified pages. The source file stays unchanged.
When cropping, the tool checks the dimensions and visible box of every page
before publishing the copy. The result appears below the button with
**OPEN PDF**, **OPEN FOLDER** and **CONTINUE WITH…**.

## Limits

**Cropping does not remove content.** It changes the visible area
(`CropBox`) of the PDF. Hidden text and images remain recoverable.
To remove confidential information, use **Redact PDF** on the original.
Cropping refuses digitally signed PDFs.

The action stays disabled for a rotation of 0° or when all crop margins
are zero. To apply both operations, use **CONTINUE WITH…** on the first
copy and select the other mode.
