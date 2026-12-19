# PriveoPDF

**Merge, compress and search PDFs without uploading your files.**

Five documents. One attachment allowed. Drop in your résumé, cover letter and supporting documents, arrange the pages and compress a copy. Your originals stay right where you left them.

**[Download PriveoPDF for Linux (.deb)](https://github.com/godlittleboi/PriveoPDF-public/releases/latest/download/priveopdf_amd64.deb)** · [Verify the download](https://github.com/godlittleboi/PriveoPDF-public/releases/latest) · [Run from source](docs/INSTALL_DEV.md)

Open source · Works offline · No account · Linux Mint 22.x and Ubuntu 24.04 on 64-bit Intel or AMD

## What you can do today

Open the downloaded `.deb` with your package manager, follow the prompts, then launch **PriveoPDF** from the applications menu.

| When you need to… | Try this in the stable app |
| --- | --- |
| Send one attachment instead of three | Merge your cover letter, report and estimate in the order you want. |
| Meet an upload limit | Compress the PDF and compare the file sizes before choosing the copy to send. |
| Find a reference in a stack of scans | Run local text recognition (OCR) in an installed language, then search for the reference. |
| Share just one section of a report | Extract the pages you need, rotate any sideways scans and save a separate PDF. |
| Limit who can open a file | Protect a copy with a password and share the password separately. |

<details>
<summary>See three documents merged in the stable app</summary>

![The Merge PDF tool with a cover letter, project report and estimate combined into one file](docs/screenshots/merge.png)

</details>

## Inside the new editor

**New in 0.2.0** · Find any of the 28 tools from the home screen and edit text directly on the page. Upgrading from 0.1.0? [Open the latest release](https://github.com/godlittleboi/PriveoPDF-public/releases/latest) and install the new `.deb` over your current version.

1. Drop in a PDF and choose **Annotate PDF**. Click where you want to type.
2. Select a word to change its font or colour. Paste an image or a range of spreadsheet cells with **Ctrl+V**. Fit the table to the page, then select a row or column to format it.
3. Keep the merge option on to make your text part of the page, or turn it off to keep annotations editable. Press **Ctrl+S** to save a copy.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/editor-dark.png">
  <img alt="Typing a day heading into a travel journal in PriveoPDF with the font, size and colour toolbar above the page" src="docs/screenshots/editor.png">
</picture>

[Explore the editor](docs/wiki/en/features/edit_pdf.md) · [Fill out a form](docs/wiki/en/features/pdf_forms.md) · [Draw a signature or sign with a certificate](docs/wiki/en/features/sign_pdf.md)

**Need more room?** Start a note near the bottom of a page and keep typing. When you run out of pages, PriveoPDF adds another one. Press **Ctrl+G** to revisit a page, then double-click a word to continue editing.

**Updating a brochure?** Replace a cover photo, select an item inside a group and use the arrow keys to nudge it into place. Preview the changes together and save one copy.

**Only have the PDF?** Double-click a word on a quote and extend the selection to replace a phrase, even if one word is bold. Press **Ctrl+B** to style a selection and **Ctrl+Enter** to check that the amount stays in place. A duplicate line? Double-click it and choose **Remove this line**. To edit a paragraph, hold **Shift** and double-click. Some fonts and layouts prevent direct editing.

## Find the right tool

The new home screen brings together **28 tools** in English, French and Spanish. Press **Ctrl+F**, type “Word” or “compress” and press **Enter** to open the first match.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/home-dark.png">
  <img alt="Development home screen with a PDF drop area, searchable tools and filters for organizing, editing, converting, optimizing and securing documents" src="docs/screenshots/home.png">
</picture>

- **Working with a client?** [Compare two drafts](docs/wiki/en/features/compare_pdf.md) and [check for hidden text and photo metadata](docs/wiki/en/features/share_check.md). Check the flagged pages. A white box can hide text that someone can still copy.
- **Rebuilding the same report every month?** [Save a sequence of steps](docs/wiki/en/features/create_from_pages.md) to merge files, number pages and compress the result. The saved steps contain no documents or paths.
- **Reading a faint scan?** [Run OCR locally](docs/wiki/en/features/ocr_pdf.md). With the matching models installed, PriveoPDF can suggest a language from 14 options and recognise text on some tilted or unevenly lit pages.
- **Printing a catalogue?** [Convert local HTML to PDF](docs/wiki/en/features/html_to_pdf.md) with embedded photos. Cards in supported Flexbox layouts wrap to fit your paper size.
- **Taking orders?** [Make the address required](docs/wiki/en/features/pdf_forms.md) when someone checks “Delivery”. Press **F8** to find the next missing or invalid answer. Other readers may show only the last saved values and requirements.
- **Reading a contract with the keyboard?** Press **Ctrl+Shift+T** to [open the text view](docs/wiki/en/features/view.md). Find a clause with **Ctrl+F** and use **F3** to jump to the next match across pages.
- **Exporting a few pages as images?** [Save pages 2 and 4 as PNG or JPG](docs/wiki/en/features/convert_pdf.md), then press **Ctrl+Shift+P** to compare each image with its original page.
- **Need an editable table?** [Export to Word, Excel or PowerPoint](docs/wiki/en/features/convert_pdf.md). Clear grid lines help PriveoPDF recognise side-by-side tables, merged cells and multiline labels.
- **Sending the same terms with every quote?** [Choose the attachment once](docs/wiki/en/getting-started.md) and apply your saved workflow to each PDF. After cancelling a batch, requeue unfinished tasks without repeating completed work.
- **Translating a report?** [Set a glossary for the document](docs/wiki/en/getting-started.md), compare flagged passages with the source and export the text. Translation requires a local Qwen model and llama.cpp. Check the wording and numbers before sharing.

## What’s next

Correct a name throughout a contract, fill a set of forms from Excel or split a scan at blank pages. These are proposals for future versions. Other priorities include keeping images alongside editable text in Office exports and making all 28 tools easier to use with a keyboard.

[Explore the 35 proposals](docs/wiki/en/addons/index.md) · [Français](docs/wiki/addons/index.md) · [Español](docs/wiki/es/addons/index.md)

## Your files stay under your control

PDF processing runs locally in a Linux sandbox. Update checks run separately. When you choose to open a web link or create an email draft, the app asks for confirmation before handing the address or file to another application. Your email provider may sync drafts.

## Help and verification

[Installation help](docs/INSTALL_USER.md) · [Guide to all 28 tools](docs/wiki/en/features/README.md) · [Troubleshooting](docs/wiki/en/troubleshooting.md) · [Ask a question](https://github.com/godlittleboi/PriveoPDF-public/discussions)

Check the [release checksums and signatures](https://github.com/godlittleboi/PriveoPDF-public/releases/latest) against the [signing key](SECURITY.md) with fingerprint `34A3 6EB8 81F3 5C88 DA61 0396 0285 072F 74B3 80F2`.

## License

PriveoPDF’s code and documentation use the [Apache 2.0 license](LICENSE). See the [third-party notices](THIRD_PARTY_NOTICES.md) and the [trademark policy](docs/legal/TRADEMARKS.md) for the name and logo.
