# Edit PDF

## What it does

Correct a simple passage of text or add annotations in a copy of a PDF.

## How to use it

Click **Annotate PDF** at the top of Home or the reader. It keeps the
current page and enables **Merge additions into PDF** when starting fresh.
Clear the box to keep new marks editable. **Edit PDF** in the catalogue
opens the same editor.

Choose **Text** and click on the page to write. **Image** imports PNG or
JPEG files. **Link** targets a page or an HTTPS address. **Delete** removes a
selection, a supported page object or an existing annotation. Use redaction
for sensitive information. To sign the result, choose **Sign** and then
**Visible electronic signature with certificate**. Save your changes to the
offered copy and check the page and position before confirming. A drawing or
image is a visual mark.

### Correct the original text

With **Text** active, double-click a word. The line opens on the page
with that word selected. Type the replacement and press **Ctrl+Enter** to
check the result. **Esc** cancels typing on the page. Use **Show original**
and **Show changes** to compare at the same zoom. Save a copy or add the
correction to the list.

**Style a word.** Double-click the month on a quote, for instance, then
pick a colour and turn on bold. Extend the selection to change several
words. Use **Ctrl+B**, **Ctrl+I** and **Ctrl+U** for bold, italics and
underline. Font and size also apply to the selection. Pick the original
setting to remove an override. Without a selection you edit the passage.

Check nearby words in the preview. When drafts are on, they retain up to
2,048 styled ranges across all corrections. You can also edit several
words on the same line after reopening a copy, even if the font changes
in the middle of a word.

In “**October** fare 100 EUR”, try replacing “October fare” with “January
fare”. The price stays in place. Check the new text style in the preview.
The editor can decline an edit if the line is ambiguous, the selection
crosses columns or the replacement is too wide.

**Remove a line of text.** Double-click the line or hold **Shift** and
double-click to select a paragraph. Choose **Remove this line** or **Remove this
paragraph** to preview it. **Undo removal** restores the passage. You can
also press **Ctrl+A** and **Backspace** in the text box. Press **Ctrl+Z** to restore the text while editing. Press
**Ctrl+Enter**, check the preview to see that only the intended occurrence
disappeared, then save the copy. Following lines stay in place. A line can
use several fonts. For sensitive information, use **Redact**.

**Edit a whole paragraph.** Hold **Shift** and double-click a line. Check
which lines are selected before typing. Press **Ctrl+Enter** to wrap the
new text to the width of the paragraph and see the result. If the next
line or the page edge is too close, your input stays in the editor.
Shorten it or select a larger passage. Check the preview for overlap with
pictures and other columns.

If two full lines are identical, double-click the one you want to change.
PriveoPDF stops if the reader and editor disagree on the occurrences.
With drafts enabled, recovery remembers the selected line and the paragraph
width. Check the change again before saving.

To choose the boundaries yourself, press **Ctrl+Shift+E**.

1. Open **Edit → Edit original text**. Select a passage on the page to fill
   the first field. If you type it yourself, match the spaces, letter case
   and line breaks. If the passage occurs more than once, include a few
   surrounding words.
2. Enter the replacement in the second field. You can add or remove lines,
   choose a local font and set the size (5 to 72 pt) and colour. To change
   only the style, enter the same text in both fields.
3. Choose **Check the change**. Review the surrounding words, margins and
   any overlaps, then choose **Save a copy** or **Continue annotating**.

**Correct and annotate in one copy.** After checking a change, choose
**Continue annotating** or a toolbar tool. Your corrections stay visible
as you type a note, paste an image or add a link. You can also annotate
first and correct the original text afterwards. Double-click a corrected
line to revise it. **Esc** keeps the previous correction. Use the original
wording when selecting a new passage with **Ctrl+Shift+E**.

For multiple corrections, choose **Add to list** after checking each change.
Select the next passage in the original, even on another page. You can
revise or remove any change. Each preview checks all edited pages. The limit
is 512 changes and 160,000 characters in total. The app asks for confirmation
if you leave this mode with unsaved changes.

A PDF may store a word in fragments. PriveoPDF joins adjacent fragments
with the same font and size, including some adjustments between letters
in standard PDF fonts and WinAnsi fonts with known character widths.
When you correct a word in the middle of such a line without changing its
style, surrounding words stay in place. A replacement that is too wide can
be refused.

You can also select several lines. If you combine them,
any unselected text at the end follows the replacement when the style and
alignment match. Subsequent lines stay in place. Scans without text, complex
fonts, incompatible columns, ambiguous passages and changes that cannot be
verified may be refused. Editing text does not redact the PDF.

You can also edit lines in some PDFs created by Qt or LibreOffice,
including accented and Cyrillic words. The embedded font must provide
character mappings and widths. A single part of a ligature cannot be
changed separately.

A PDF often carries only the letters it uses. If your correction needs another
one, the word is redrawn with a similar font from your PC. If that is not
possible, the correction is refused.

### Add text, images and annotations

- Click on the page to type. Double-click a new label to edit it again.
  Select words to change their font, size, colour, bold, italics or underline.
  Without a selection, style changes apply to the block. Use **Format** for
  alignment, justification, line spacing and bullets. Font and glyph coverage
  depends on your computer. As you type, the cursor follows your text to the
  next page. Extra sheets match the last page of the original. Check for
  overlaps on pages that already contain text or images.
- Press **Ctrl+G**, type a page number and press **Enter**. Double-click a
  word on a later page to resume editing the same block. You can paste an
  image on a new page or link to it. Shortening the text removes unused
  trailing sheets. A sheet with another addition or an incoming link stays
  in the copy.
- Choose **Table**, between **Image** and **Link**, to insert a blank grid.
  Set the number of rows and columns in one dialog.
- To reuse a table, copy a range of spreadsheet cells. Choose **Text**,
  click on the PDF and press **Ctrl+V**. For a single column, choose
  **Table → Paste cells**. Values remain editable. PriveoPDF reads
  tab-separated text, up to 100 rows and 100 columns per paste. It does
  not import spreadsheet styling or evaluate formulas.
- Click in a cell to type. **Tab** selects the contents of the next cell,
  **Shift+Tab** the previous one. Choose **Table** or right-click in a cell
  to add or remove rows and columns.
- Pasting a range replaces values starting at the current cell and expands
  the grid as needed. **Ctrl+Z** undoes the entire paste in one step.
- For a quote, click in the amounts column, choose **Table → Select column**,
  then **Format → Align right**. To make the headings bold, click in the
  first row, choose **Table → Select row** and turn on bold.
- Columns adapt to their contents. If space is tight, choose **Table →
  Fit block to page width**. The entire block, including any text, is
  centered between the margins. Check for overlap. If the table still
  does not fit, reduce the font size or remove columns before saving.
- **Ctrl+V** pastes plain text or an image. A pasted image appears near the
  cursor or in the visible part of the page. You can move and resize it.
  Pasting HTML does not download any resources.
- Choose **Image**, load a PNG or JPEG and drag a box. You can also import
  a signature. Pasted and imported images keep their proportions and are
  scaled down if either side exceeds 2,048 pixels. All added images together
  can contain up to 4,194,304 pixels per document. If an image is refused,
  reduce its resolution before importing it again. Shrinking its box leaves
  the pixel count unchanged.
- Use an image watermark to repeat a logo at 35% opacity on every page
  (up to 500 pages).
- To draw, highlight, add shapes or point with an arrow, choose a tool and
  drag on the page. Use **Ctrl + wheel** to zoom.
- Choose a mark from the list or use **Select and move**. Drag the lower-right
  corner to resize. Change the colour, text or size where applicable.
- **Remove** deletes the selection. **Undo** and **Redo** step through recent
  changes.
- To edit an existing annotation, display its page
  and click **Read page annotations**. Select the number and type. Adjust
  text, colour or position. **Restore** cancels its replacement. Only
  one annotation remains at that location in the copy.

Supported annotations include simple free text, rectangles, ovals,
rectangular highlights, single strokes and open arrows. Styles are adapted
to the available fonts and colours. Check the preview. Locked annotations,
discussions and unsupported formats remain untouched. Replaced annotations
stay editable even when you flatten your additions.

### Clickable link

Choose **Clickable link**, then **HTTPS web address** or **Page in this PDF**.
Enter the full address or the destination page number. Draw a rectangle over
text or an image. You can also place the box in the centre and move it.
Select the blue box to change its target, resize it or remove it. Avoid
overlapping other links or form fields.

The box is a guide. The saved link is invisible and stays clickable even
when you flatten other marks. Open the copy in the reader to test it.
Internal links jump to the chosen page. The reader requests confirmation
before handing a web address to the browser.

HTTPS addresses must use up to 512 ASCII characters, with no credentials,
port or local address. The address is stored in the copy and any drafts.
Keep secrets out of it. The editor does not contact the website.

### Delete an existing annotation

Choose **Read page annotations**, select an item and click **Delete from
copy** or press **Delete** with the page focused. Check the preview before
saving. **Ctrl+Z** undoes the last change. **Restore** returns the original
annotation, even if you edited it before deletion.

A frame marks a selected simple internal or HTTPS link or image stamp.
These items support removal only. Removing a link leaves the words printed
on the page. Form fields, digital signatures and discussions are protected.
An annotation referenced elsewhere may prevent saving the copy. Removing
an annotation is not redaction.

### Edit PDF objects

Open **Edit → Edit PDF objects**. Set the page, then click an
object or choose its number in the list. The outline shows its approximate
location. Each occurrence can be edited independently.

- Drag the object or set the offsets in points. Positive X moves right and
  positive Y moves down.
- Drag the outline again to refine the position. When the page has focus,
  arrow keys move the object one point and **Shift + arrow** moves it ten
  points. Right-click or press **Shift + F10** to open the object menu.
  **Delete** selects removal without saving the file.
- To resize an image, shape, group or simple line of text, drag the bottom
  right handle or choose **Resize**. The top left corner stays in place. Clear
  **Keep proportions** to adjust width and height separately, from 5 to 1,000%.
- Choose **Remove this object** to delete the selected occurrence.
- Choose **Replace this image** and select a PNG or JPEG (up to 64 MB).
  The picture is centred within the frame without changing its aspect ratio.
  Transparent areas become white.

For a single object, choose **Check and preview**. To edit several objects,
choose **Add to list** before selecting another object or changing pages.
You can keep up to 64 changes, one per object. Continue selecting objects
on the original.

- Choose an entry under **Changes** to return to the object. Change the
  settings and choose **Update change**, or choose **Remove from list**.
  Remove edits inside a group from the list before removing the group.
- Choose **Check and preview**. The preview also includes the current change.
  Use the list to review each affected page or choose **Show original** to
  revise the settings.
- Choose **Save a copy**. If you cancel or verification fails, no partial copy
  is published. Closing the window or switching PDFs clears the list.

Groups are edited as a whole by default. Select **Show group contents** to
edit individual objects up to four levels deep. Click an object or choose
its level in the list. You can also edit simple text lines and stencil images,
including those inside tilted groups and groups with basic transparency.
Objects must stay within each enclosing group and rectangular clipping
path. Soft masks and complex clipping paths may prevent selection inside
a group.

Limits are 500 pages, 500 recognised objects per page and 2 MiB of decoded
drawing commands across the explored groups on that page.
Signed, encrypted, tagged and layered PDFs are
refused, as are changes without a verifiable visible effect. **Removing or
replacing an object does not redact the file.** Original resources may remain
in the PDF.

## Result

**Save a copy** creates a PDF with your corrections and annotations. Save before changing
documents or quitting the app.

Use **Place in centre** to add a mark to the current page without a mouse,
except for freehand strokes. Use the arrow keys to move the selection and
**Shift + arrows** to resize it. Press **Delete** with the page focused to remove it.

**Merge additions into PDF** embeds your new marks into the page content, except links.
Other annotations and forms are preserved. A flattened white cover
still leaves the original content accessible.

## Limits

A drawn signature is a visual mark without a certificate.
A white cover can be removed and the original content remains accessible.
To remove information, use [Redact PDF](redact_pdf.md).
Digitally signed PDFs are refused. Copies of restricted PDFs that open without
a password no longer have those restrictions.

### Recover work after an interruption

Choose **File → Automatic drafts and recovery…** and select a local folder
for this document. **Choose a private location that does not sync.**
PriveoPDF creates a subfolder for two kinds of files.

- After a pause, the app keeps the two latest verified PDF drafts. Corrections
  to original text must pass the preview check before appearing in these copies.
- An **unencrypted JSON file** periodically saves your work in progress,
  including the original file path, text, images, links and pending corrections.

After an interruption, start **PriveoPDF without opening a file**. If the
original and saved edits are intact, the editor restores your page, editable
additions and cursor position. Automatic drafts stay on. If your session
already contains annotations, PriveoPDF rechecks listed corrections. Use
**Ctrl+Shift+E** to verify an unfinished entry. Your last keystrokes may be missing.
Undo history is not restored.

If your current edits are unavailable, PriveoPDF opens the latest available
verified PDF draft. Turn drafts back on in **File** to continue. If nothing
opens, look for the copies in your chosen folder. After several interruptions,
your latest work comes back first, then another one at each start.

Turning drafts off, saving a copy or discarding changes removes the active
JSON file if it is unchanged. PDF drafts remain on disk, even if you undo
every addition. Files modified elsewhere are kept. Delete any sensitive
copies you no longer need. Enable drafts separately for each new document.
