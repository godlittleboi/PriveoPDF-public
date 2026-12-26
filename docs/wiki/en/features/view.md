# View PDF

## What it does

Read a PDF, browse its pages, and check its content without changing it.

## How to use it

Drop a PDF or select **Browse**. The mouse wheel and trackpad scroll smoothly
through the document. Up/Down scroll; Page Up/Down move one screen. Use the
page controls or thumbnail drawer to jump directly to a page. **Ctrl + wheel**
changes zoom, centred on the pointer: the spot you aim at stays under the
mouse. The page keeps its display while the new rendering arrives, with no
blank page in between; **Fit** adjusts the page or its width to the window. On a new
installation, a PDF opens fitted to the width; an updated installation keeps
its setting (**Settings → PDF reading**). The file name appears at the top of the window.
The **+** and **−** buttons change zoom by 5 percentage points per click.
Manual zoom ranges from 1% to 400%; **Fit** may use a different value to
display an unusually sized page in full.
Reading mode (**More**, or **Ctrl+Shift+R**; **Escape** to leave it) fits the width; when it ends, the
zoom chosen before comes back.

Press **Ctrl+D** or choose **More → Bookmark this page** to mark the current
page. Return to it from **More → Session bookmarks**. Press **Ctrl+D** again
to remove the current bookmark, or choose **Clear bookmarks for this PDF** to
remove them all for this document. Each session has its own bookmarks.
They disappear when you remove the PDF from Open documents or quit the app.
The PDF stays unchanged.

To export a local copy of the open PDF, choose **More → Export a copy…**
or press **Ctrl+Shift+S**. Check the proposed destination and use **Change…**
to choose a filename and folder. **Export a copy** creates a separate file.
If the name is taken, the app adds a number. Existing PDFs stay intact.
If the source changed after opening, reopen it before exporting.

The copy is verified byte for byte. It keeps metadata, invisible text,
attachments and any existing file protection. Session bookmarks stay in
the reader. To prepare a document for sharing, see
[Check before sharing](share_check.md).

To copy text, drag the mouse over the lines you want, as in an ordinary PDF
reader: the drag may start or end in the margin, and the highlight follows the
text. **Ctrl+C** copies the selection; clicking elsewhere clears it. Over text,
the pointer becomes a vertical bar.
On a tilted scan with an OCR text layer, follow the slope of the word as
you drag in either direction. Check the copied text, especially when the
lines are very close together.

To find a word, press **Ctrl+F** or select the magnifier, then type the text:
the whole document is searched. Results are highlighted; **Enter** goes to the
next one, **Shift+Enter** to the previous one, and the counter shows the
position, for example `2 / 5`. **Esc** closes the search.

## Result

The PDF remains open in the application and appears under **Open documents**.
Reading alone creates no files. After export, the result appears in the
same dialog. **Open PDF** adds the copy to Open documents. **Continue with…**
lets you use the copy in another tool. PriveoPDF sends no copy to a recipient.

## Limits

A protected, damaged, or unusual PDF may fail to open or render only partially.
Viewing never starts text recognition automatically: a scanned PDF, made of
images, has no text to select or search. [Recognize text (OCR)](ocr_pdf.md) makes a copy
whose text can be selected and searched. Selection stays on a single page.
Search ignores letter case but not accents ("réunion" does not find "reunion")
and stops at 1,000 results (the counter then shows "1000+"). On a very long or
damaged document it may fail: the message "Search failed in this document" then
appears.

### Local printing

Open **More → Print** or press **Ctrl+P**. Choose pages, copies and a local queue already configured in CUPS. Only recognised USB, parallel and serial connections are available. Confirm the destination in the second window. The job is a 200 dpi image copy, limited to 256 MiB of pixel data. Signed and protected documents and filled forms are refused. The system print service may keep copies. Acceptance does not guarantee printed pages. Check the queue before retrying after an interruption.

### Saved bookmarks

Mark pages with **Ctrl+D**, then choose **More → Session bookmarks → Save copy
with bookmarks**. New bookmarks use the page number and follow the existing
outline. Reopen the copy and choose **More → Bookmarks saved in this PDF**.
An exact copy is a separate option. The bookmarked copy retains private data.
Signed or encrypted files and outlines over 1,000 entries or 32 levels are
not supported.

### Display, search and keyboard

In **More**, select **Two pages side by side** (**Ctrl+Shift+2**) or **Rotate
view clockwise** (**Ctrl+Shift+Right**). Each rotation adds a quarter turn.
These settings reset when switching PDFs and leave the file unchanged.

After **Ctrl+F**, press Down to list results with page numbers and excerpts.
Select a row and press **Enter**.

### Read with the keyboard or a screen reader

Open **More → Page text** (**Ctrl+Shift+T**). Use the arrow keys to read.
Hold **Shift** while moving to select text.

- Press **Ctrl+Page Down** or **Ctrl+Page Up** to change pages. Use
  **Ctrl+G** to enter a page number and press **Enter**.
- Use **Ctrl+F** to search the PDF. Press **Enter** for the first match
  starting on the displayed page. Press **F3** or **Shift+F3** to move
  forward or back through up to 1,000 matches.
- Press **Esc** to return to the PDF on the last page you read.

Text loads one page at a time in the order provided by the PDF. Pages
longer than 100,000 characters may be unavailable. For a scan without
text, start with [Recognize text (OCR)](ocr_pdf.md).

Across the application, **F6** and **Shift+F6** move between the sidebar,
toolbar and current screen. **Tab** and **Shift+Tab** move between controls.
Press **F2** on a session to rename it.

### Links and email

Click a PDF link or choose **More → Page links** (**Ctrl+Shift+L**).
Select a destination with the arrow keys and press **Enter**. Internal links
go to the relevant page. The reader checks up to 256 links per page and
ignores scripts, local files and unsupported addresses.

For an HTTPS link, check the domain and the entire address. It can contain a
private identifier. **Request confirmation** opens a separate prompt. Only
confirming there allows your desktop to receive the address. Your browser may
then contact the site.

To attach the PDF, choose **More → Draft an email with this PDF…**. Check
the filename and confirm in the separate window. PriveoPDF offers your email
app **document.pdf**, an exact copy of the saved file with its private data.
It sets no recipient and sends no email. Thunderbird installed as a .deb
package, as on Linux Mint, attaches the copy to the draft. Its snap and Flatpak
versions and other email apps may ignore it. If it is not among the
attachments, add the PDF yourself. Your email app may sync drafts. Keep
PriveoPDF open until the message is sent, because it removes its temporary
copies on exit. Limits are 25 MiB per PDF and 100 MiB per session.

Both actions require the Linux launcher, GTK 3, Python GI, xdg-dbus-proxy
and a compatible desktop portal. Choose **Cancel** before confirming to stop
the request. Once confirmed, manage the request in the browser or email app.
