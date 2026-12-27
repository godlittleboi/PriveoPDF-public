# Getting started

The menu shows **PriveoPDF** separately from **PriveoPDF DEV** and the internal beta, with the official logo included in the package.

If the left sidebar is collapsed, click its logo or the three-line handle to
restore the full wordmark and privacy panel. DEV and the public package may
share their theme and collapsed sidebar preference while running different
versions.

Choose English, French or Spanish at first launch. To change the language later, open **Settings → Language**, select a language, apply the change and restart PriveoPDF.

In Linux DEV, enable your desktop screen reader before starting the app. Reading controls over AT-SPI requires the local accessibility service and `xdg-dbus-proxy`. Use **F6** to switch areas and **Tab** to move through controls.

## Linux installation

The first installable `.deb` beta for Ubuntu 24.04 / Linux Mint 22 (64-bit) is
still in preparation. Official downloads, when available, will appear in
[Releases](https://github.com/godlittleboi/PriveoPDF-public/releases), alongside
verification instructions. Public sources and an installable release are
separate distributions.

For a public source snapshot, follow the installation guide included in its
`docs/INSTALL_DEV.md`. Launch from its root using
`bash tools/launch_priveopdf.sh` after installing dependencies. Private DEV
shortcut installers and internal beta tools are not part of that snapshot.

After installing a validated package, **PriveoPDF** appears in the application menu. In a `.deb` installation, **Check for updates** queries only the public `PriveoPDF-public` Releases after your confirmation. When a newer version is detected, PriveoPDF shows its notes and lets you open that exact Release page; you then install the new `.deb` over the existing package with the system package manager. If too many requests come from your internet address, for example with a VPN, the version may be announced without its notes, or the message says when to try again and offers to open the download page. The private development Git updater is never used by the public package.

Removing the package preserves your documents and preferences. Launch is refused when mandatory network isolation is unavailable.

## Open a PDF

On the home screen, drop your files or click **Select PDF files**. They appear
under **Open documents**. You can also choose a tool before selecting files.

A session keeps up to 100 open documents. A message counts the PDFs that could
not be added. A tool still works on the ones you give it.

Choose a category above the cards to narrow the list. **Convert** covers both
converting files to PDF and exporting PDFs to other formats. On larger screens,
a short example below each title explains what the tool does.

Press **Ctrl+F** to focus the search field. As soon as you type, the search
covers all categories. Press **Enter** to open the first result. Click the
cross in the search field or **All** to see every tool again.

In a tool, you can drop a PDF anywhere on the window: it becomes the source of
the tool on screen. **Change PDF** and **Add PDF** open the file picker directly,
in the last folder you used.

## Edit a PDF

1. Choose the tool that matches your goal.
2. Select the local PDF or PDFs.
3. Set the required pages or options.
4. Check the proposed output: a new file, never an existing one.
5. Start the operation. The tool stays on screen with the result: file
   created, size, page count when known and folder.
6. Choose what comes next: **Open PDF**, **Open folder** or **Continue
   with…**, which opens another tool on the created file. The created file
   joins **Open documents** only through one of these actions; otherwise the
   next tool keeps working on your own file.

### Actions and preview

The **Actions** menu stays at the top as you scroll. Right-click the page background or press **Alt+M** to open it. In the viewer, use the same gestures to open **More**.

- **Ctrl+O** opens the file picker when available. **Ctrl+Shift+S** lets you change the destination.
- **Ctrl+Enter** runs the available action. **Esc** closes the preview or takes you back.
- **Ctrl+Shift+P** opens **Preview** to read the original. Once the PDFs or images are ready, **Before / After** shows both versions. Use the arrows next to the file number to switch files. **Ctrl+Page Up** and **Ctrl+Page Down** move between results or, when only the left column has multiple files, between originals.
- After splitting, extracting, reordering or converting to images or PDF/A, the left column shows the corresponding original page. For example, page 1 of the second file may come from page 3 of the original. Clear **Link pages** to browse the two pages independently.

Preview reads pages locally without adding the copy to your open documents. It can only show readable PDFs. When you create a PDF from another format or replace the original, only the resulting PDF is available. In the editor, **Ctrl+K** inserts a link. In other tools it opens the tool list.

The home screen suggests **View PDF** for one readable file and **Merge PDF**
for two to four readable files. When the viewer or a tool detects a password,
the file is marked **[protected]** under **Open documents**. Select it to see
**Unlock PDF**.

See [the available tools](features/README.md) to choose the right workflow.
If something blocks you, open [Troubleshooting](troubleshooting.md).

## More menu

The top bar’s **More** menu has these commands.

- **Batch processing**. Set up a task in a supported tool, then choose **Add current action** or **Same action on other files…**. Check page numbers and destinations before choosing **Run queue**. The queue holds up to 50 actions in memory. Repeating a task can reuse the same password after confirmation. Jobs with passwords disappear when you close the window. Cancelling keeps completed copies.
  - To [run a saved workflow](features/create_from_pages.md) on several PDFs, select it from the list. After an error or cancellation, **Requeue unfinished tasks** restores only unfinished, reusable tasks without passwords.
  - To attach the same appendix to several documents, prepare a merge or insertion. Each selected file replaces the first PDF. Confirm and review the remaining PDFs in the queue. An insertion keeps the selected pages and insertion position.
  - Rotating all pages, adding a blank page at the end and splitting every N pages adapt to each document. Explicit page numbers stay fixed. Splitting keeps the final partial group and skips documents too short to produce two files.
  - For one file per page, choose **Split into single-page PDFs**, PNG or JPG from the list. Check the file name prefix in the queue before starting.
  - **Office files → PDF** accepts a mix of documents, spreadsheets and presentations. Confirm the export of all visible sheets. For selected sheets only, set up the first workbook in the Excel tool and repeat the action.
  - To convert several PDFs, select DOCX, XLSX, PPTX, ODT, ODS or ODP directly from the list. All pages are included. Slides contain images. Review the other outputs for hidden text that may become readable again.
- **Privacy and attachments**. Inspect potentially invisible text and attachments before cleaning a copy. Removing XMP can invalidate an archive. Attach a TXT, PDF, JPG or PNG file up to 2 MiB, or extract an attachment up to 16 MiB as `.bin` without opening it. Its contents may be unsafe. The report separates invisible text from page-level hints such as white, tiny or off-page text, layers, hidden annotations, thumbnails and unapplied redactions. It also flags form data, actions, possible earlier revisions and embedded files that may not appear in the list. OCR text can be useful. Covered content, images and visible sensitive information can escape detection. Only selected removals are applied. Review the report on the copy.
- **Certificate encryption**. Check fingerprints with recipients. Include your own certificate among up to eight RSA certificates to reopen the copy with your P12 or PFX key. Decrypting creates an unencrypted file.
- **Offline summary and translation**. This entry appears only when llama.cpp and the Qwen model are installed. The `.deb` package does not include them. Choose a page range in a PDF of up to 2,000 pages and one of six languages. Extracted text may contain up to 1,000,000 UTF-8 bytes, including hidden text. Run OCR first if needed. Qwen and llama.cpp process up to 1,500 sections on this computer. Identical sections reuse the same result within one request. Long documents may take hours. Cancelling discards partial results.

  For translation, try entering `rapport trimestriel=quarterly report, Qwen` in the glossary. A single term asks the model to preserve that name. Separate entries with commas. Enter up to 16 unique terms and 384 UTF-8 bytes in total. Changing documents clears the glossary. The optional grammar pass takes extra time.

  Select a section to compare both texts. **Next warning** takes you to sections marked with an exclamation point. Check numbers, currencies, reference codes, missing terms and unusually short or unchanged translations. Also review unflagged sections. Saving a TXT file exports the entire result even when viewing a single section. The output limit is 4,000,000 bytes.

The [viewer](features/view.md) has its own **More** menu for paired pages, temporary rotation and saving a copy with bookmarks. After **Ctrl+F**, press Down to read excerpts. Opening an HTTPS link or preparing a draft with the saved PDF requires separate confirmation. Your email app may sync the attachment even before you send the message.

## Default Linux reader in the local DEV build

Open **Settings → PDF reading → Use PriveoPDF DEV**. Check the current
reader in the separate window and confirm. This takes effect immediately
for your Linux account. You can open several PDFs together from your
file manager.

Before uninstalling DEV, choose **Restore previous reader** in the same
place and confirm. This is available when DEV saved the previous choice
and the association has not changed since. If the shortcut does not match
or the desktop rejects the change, check the Linux default applications.
