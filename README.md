# PriveoPDF

**28 PDF tools on your own computer. No upload, no account.**

Merge, compress, edit, convert and protect PDFs in a desktop app that works offline. By default, each tool saves a new copy and leaves your original untouched.

**[Download PriveoPDF for Linux (.deb)](https://github.com/godlittleboi/PriveoPDF-public/releases/latest/download/priveopdf_amd64.deb)** · [Verify the download](#help-and-verification) · [Run from source](docs/INSTALL_DEV.md)

Open source · Works offline · English, French and Spanish · Linux Mint 22.x and Ubuntu 24.04 on 64-bit Intel or AMD

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/home-dark.png">
  <img alt="PriveoPDF home screen with a PDF drop area, a search box and one card for each of the 28 tools" src="docs/screenshots/home.png">
</picture>

## Install

1. Download the [`.deb` package](https://github.com/godlittleboi/PriveoPDF-public/releases/latest/download/priveopdf_amd64.deb).
2. Open it with your package manager and follow the prompts.
3. Launch **PriveoPDF** from the applications menu.

Upgrading from an earlier version? Install the new `.deb` over your current version. More detail in the [installation help](docs/INSTALL_USER.md).

## How it works

Every tool follows the same three steps. Here, three documents become one attachment.

1. **Drop your PDFs** on the window, or choose **Select PDF files**.
2. **Pick a tool.** Press **Ctrl+F** on the home screen, type “merge” and press **Enter**.
3. **Press the action button.** PriveoPDF shows the file it created and where, then lets you open it or continue with another tool.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/merge-dark.png">
  <img alt="The Merge PDF tool after combining a cover letter, a project report and a cost estimate, with the created file and buttons to open it, open its folder or continue with another tool" src="docs/screenshots/merge.png">
</picture>

## The 28 tools

| To… | Use |
| --- | --- |
| Organize pages | [Merge PDF](docs/wiki/en/features/merge.md) · [Split PDF](docs/wiki/en/features/split.md) · [Extract pages](docs/wiki/en/features/extract.md) · [Remove pages](docs/wiki/en/features/remove.md) · [Reorder pages](docs/wiki/en/features/reorder.md) · [Rotate pages](docs/wiki/en/features/rotate.md) · [Insert pages](docs/wiki/en/features/insert.md) · [Add a blank page](docs/wiki/en/features/blank_page.md) |
| Edit and sign | [Edit PDF](docs/wiki/en/features/edit_pdf.md) · [PDF forms](docs/wiki/en/features/pdf_forms.md) · [Sign PDF](docs/wiki/en/features/sign_pdf.md) · [Watermark PDF](docs/wiki/en/features/watermark.md) · [Compose a PDF](docs/wiki/en/features/create_from_pages.md) |
| Create and convert | [Create PDF](docs/wiki/en/features/create_pdf.md) · [Scan to PDF](docs/wiki/en/features/scan_to_pdf.md) · [Word to PDF](docs/wiki/en/features/word_to_pdf.md) · [Excel to PDF](docs/wiki/en/features/excel_to_pdf.md) · [PowerPoint to PDF](docs/wiki/en/features/powerpoint_to_pdf.md) · [HTML to PDF](docs/wiki/en/features/html_to_pdf.md) · [Convert PDF](docs/wiki/en/features/convert_pdf.md) |
| Read and optimize | [View PDF](docs/wiki/en/features/view.md) · [Compress PDF](docs/wiki/en/features/compress.md) · [Recognize text (OCR)](docs/wiki/en/features/ocr_pdf.md) · [Compare PDF](docs/wiki/en/features/compare_pdf.md) |
| Protect and check | [Protect PDF](docs/wiki/en/features/protect.md) · [Unlock PDF](docs/wiki/en/features/unlock_pdf.md) · [Redact PDF](docs/wiki/en/features/redact_pdf.md) · [Check before sharing](docs/wiki/en/features/share_check.md) |

[Read the guide to all 28 tools](docs/wiki/en/features/README.md)

## Edit text on the page

**New in 0.2.0.** Choose **Annotate PDF**, click where you want to type and write on the page.

- Select a word to change its font, size or colour.
- Paste an image or a range of spreadsheet cells with **Ctrl+V**.
- Double-click existing text to change it. Some fonts and layouts prevent direct editing.
- Press **Ctrl+S** to save a copy.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/editor-dark.png">
  <img alt="Typing a day heading into a travel journal in the PriveoPDF editor, with the font, size and colour toolbar above the page" src="docs/screenshots/editor.png">
</picture>

[Explore the editor](docs/wiki/en/features/edit_pdf.md) · [Fill out a form](docs/wiki/en/features/pdf_forms.md) · [Draw a signature or sign with a certificate](docs/wiki/en/features/sign_pdf.md)

## Your files stay under your control

PDF processing runs locally in a Linux sandbox. Update checks run separately. When you choose to open a web link or create an email draft, the app asks for confirmation before handing the address or file to another application. Your email provider may sync drafts.

## What’s next

Proposals for future versions include correcting a name throughout a contract, filling a set of forms from Excel and splitting a scan at blank pages. [Explore the 35 proposals](docs/wiki/en/addons/index.md) · [Français](docs/wiki/addons/index.md) · [Español](docs/wiki/es/addons/index.md)

## Help and verification

[Installation help](docs/INSTALL_USER.md) · [Getting started](docs/wiki/en/getting-started.md) · [Troubleshooting](docs/wiki/en/troubleshooting.md) · [Ask a question](https://github.com/godlittleboi/PriveoPDF-public/discussions)

Check the [release checksums and signatures](https://github.com/godlittleboi/PriveoPDF-public/releases/latest) against the [signing key](SECURITY.md) with fingerprint `34A3 6EB8 81F3 5C88 DA61 0396 0285 072F 74B3 80F2`.

## License

PriveoPDF’s code and documentation use the [Apache 2.0 license](LICENSE). See the [third-party notices](THIRD_PARTY_NOTICES.md) and the [trademark policy](docs/legal/TRADEMARKS.md) for the name and logo.
