# Privacy

## Local processing

PDFs, pages, thumbnails, passwords, names, and paths remain on the device. Core
tools require no account, cloud service, or document upload.

**Recognize text (OCR)** recognizes text on the device with the system Tesseract library.
Recognized text is neither logged nor sent: it is only added to the copy that
is created. There it becomes selectable, copyable and findable by your
computer's search tools.

## Before sharing a copy

- **Export a copy** in the [reader](features/view.md) keeps the entire file,
  including attachments and invisible text. Session bookmarks stay in the reader.
- [Create PDF](features/create_pdf.md) reads office documents without running
  macros, opening links or recalculating formulas. Review saved values and
  anything the original layout may have hidden.
- The white cover in [Edit PDF](features/edit_pdf.md) leaves the original
  content accessible. A drawn or imported signature can be copied and reused.
  Use [Redact PDF](features/redact_pdf.md) to black out an area on the copy.
- Flattening a [form](features/pdf_forms.md) keeps answers visible and text
  selectable. [Deep clean](features/share_check.md) removes interactive fields
  and their answers. Answers already embedded in the page remain. Removing
  an annotation may reveal what it covered.
- In [Protect PDF](features/protect.md), keep the owner password private.
  Some readers ignore restrictions on printing, copying or editing.

## Network access

Reading and editing PDFs require no connection. An update check requires a
separate action or consent and never authorizes sending a document.

## Remembered data

When restoration is enabled, PriveoPDF may locally retain open document paths,
session names, and the current selection. PDF binary content is not stored in a
session. The file picker remembers the last folder you used. **Clear local data**
removes that folder from your preferences.

In **Settings > Local privacy**, two independent history settings are off by
default. Each adds a menu to the home screen when enabled.

- **Recent PDFs** stores the paths of the last ten PDFs opened in the reader.
  Select a filename to reopen it. If the file has moved, open it from its new
  location.
- **Operations** lists the tool, date and time to the nearest minute for the
  last ten successful operations, without filenames or paths.

**Clear list** empties the selected menu. To stop recording and erase a list,
uncheck its setting and select **Apply**. **Clear local data** empties and
disables both lists. Your files stay intact. Restoring open documents is a
separate setting.

## Neutral output names

In **Settings > Local privacy**, check **Suggest neutral output names** and
select **Apply**. This setting is off by default. Suggested names omit the
source filename and tool name. For example, an export might be named
`document.pdf`, `document-2.pdf` if the first name is taken, or `document.docx`.

Images and split files still include page or part numbers. If a planned name
already exists, choose a different folder. Names entered with **Change…** are
kept. Explicit replacement keeps the original PDF name and still requires
confirmation. This setting does not hide the folder, contents or metadata.

[Bundled Help](index.md) also works offline.

## Local protection

PDF decoding and rendering use separate processes without access to the desktop
session. Required Linux confinement applies to each worker even when the
application is already offline. This reduces the consequences of a potential
PDF engine vulnerability; it does not guarantee the absence of vulnerabilities.
Outside the launcher, some page tools retain access to the output directory. The interface
keeps the access needed to open and save your documents.

### Worker isolation on Linux

Inside the launcher, workers use Landlock (ABI 3 or newer) and the system
`libseccomp2` library. Unsupported protection stops processing.
This setup avoids nested namespaces rejected by some AppArmor profiles.
Results are prepared privately. To replace an original, you must select that
option and confirm. The desktop interface still has access to your home folder.
File metadata may remain visible even where reading contents is denied.
