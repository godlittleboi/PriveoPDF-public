# Recognize text (OCR)

## What it does

Make a scanned PDF searchable: the text of scanned pages is recognized on this
computer, then added invisibly. You can then search, select and copy that text
in a PDF reader.

## How to use it

Open **Recognize text (OCR)** from **Home → Optimize** or use
**Tools** with an open PDF. To process a single PDF, drop it in the input area.

Check the selected language. When you load a document, the tool looks for a
page without text among the first three pages and reads just one locally.
It can suggest English, French, German, Spanish, Italian, Portuguese, Dutch, Polish,
Romanian, Russian, Ukrainian, Arabic, Japanese and Simplified Chinese if the
corresponding models are installed. Check the selection yourself on short
or multilingual pages. Detection stops after eight seconds. If the result is uncertain,
the selection stays unchanged. Click **CANCEL** during detection or tick your
preferred languages directly to override the suggestion.

Tick the document's language or languages, three at most. **English**,
**French** and **Spanish** are always shown; any other language whose model is
installed joins the list. The interface language is ticked by default when its
model is installed. A greyed-out language is not installed; its tooltip gives
the command to type in a terminal, for example:

```bash
sudo apt install tesseract-ocr tesseract-ocr-eng
```

To add a language, click **ADD A LANGUAGE…**, pick it in the list (search by
name) and click **INSTALL**: the system installer asks your password and
installs the model; PriveoPDF downloads nothing itself. The language is ticked
as soon as the model is present. Without a graphical installer, **COPY THE
COMMAND** gives the command to paste in a terminal (`sudo apt install
tesseract-ocr-<code>`). Codes of common languages: `deu` German, `ita` Italian, `por`
Portuguese, `nld` Dutch, `pol` Polish, `ron` Romanian, `rus` Russian, `ara`
Arabic, `tur` Turkish, `ell` Greek, `swe` Swedish, `dan` Danish, `nor`
Norwegian, `fin` Finnish, `ces` Czech, `hun` Hungarian, `ukr` Ukrainian, `heb`
Hebrew, `jpn` Japanese, `kor` Korean, `chi_sim` Simplified Chinese, `chi_tra`
Traditional Chinese, `hin` Hindi, `vie` Vietnamese, `cat` Catalan, `eus`
Basque, `bre` Breton, `lat` Latin. Full list: `apt search tesseract-ocr-`. A
language PriveoPDF does not know is shown by its code.

When no model is installed, the button stays disabled and the same command is
shown below it. A destination file is proposed in the PDF's folder, for example
`invoice_searchable.pdf`; **CHANGE…** lets you pick another one. Click
**RECOGNIZE TEXT**. Progress is shown page by page and you can cancel.

To process only some pages (a photo or a handwritten page to leave aside, or a
document with more than 50 scanned pages), open **ADVANCED OPTIONS** and type
the pages to recognize, for example `1-50, 52`. Left empty, the field processes
every scanned page. The other pages stay as they are; a long document is
processed in several passes, by running the tool again on the file produced with
the next pages.

### Process several PDFs

Click **Choose a batch of 2 to 50 PDFs…** and select the files together.
Check the proposed copy names and shared output folder. If a name is taken,
the tool proposes a free numbered name. You can change the folder before
starting.

Choose up to three languages for the batch, then click **RECOGNIZE TEXT IN BATCH**.
The tool processes one PDF at a time in the order shown, including all scanned
pages. The limits below apply to each PDF. To select pages, detect a language
or process a signed PDF, return to **Single PDF**. Remove signed, protected
or damaged files before starting the batch.

If one PDF fails during processing, the tool continues with the next.
**CANCEL** stops the current job and prevents the remaining jobs from starting.
Copies already created stay in the folder. The numbered summary identifies
saved copies, errors and skipped files.

Dropping a batch in batch mode replaces the list. Output names are fixed when the batch starts. Changes to neutral naming apply to the next selection.

## Result

Each copy reports the mean confidence across recognised pages out of 100 and the number below 70. Use this indicator to plan your review. Even a high score cannot guarantee accurate text. A second pass can help when a scan is faint, dark or partly in shadow. PriveoPDF boosts contrast on a temporary image, taking the lighting around the text into account. The PDF keeps its original appearance.

The result appears below the button: file created, then the number of pages made
searchable, of pages left intact (already with text, or not chosen), and of
pages where no text was found. **OPEN PDF** and **OPEN FOLDER** are offered.

Pages that already contain text stay intact. PriveoPDF can detect a sideways
or upside-down scan even with a single, clear line of Latin text. If the
lines tilt by about 2 to 15°, it can straighten a temporary image to suggest
a language and recognise the words. Text selection follows the original slant.

The copy keeps the original page orientation. On upside-down or tilted pages,
some readers may reverse the word order or separate letters when you copy
and paste. Check important reference numbers. Use [Rotate pages](rotate.md)
before OCR to correct a quarter or half turn. Your original stays intact
and existing files are never overwritten.

No file is created when every page (or every chosen page) already contains text
or when no text is recognized. Then check the ticked language and the sharpness
of the scan.

## Limits

Recognition can be wrong, especially on a blurry scan, handwriting, a complex
table or a small font: proofread important text. A page that already mixes
text and a scanned image is left as it is. Three languages at most per pass.

A document is limited to 500 pages, with at most 50 scanned A4 pages (25 in A3;
largest size A2) per pass, and to thirty minutes of processing. Beyond that,
choose the pages under **ADVANCED OPTIONS** and proceed in several passes, or
split the document with [Split PDF](split.md). Encrypted or damaged PDFs
are refused, as is a scanned page carrying an annotation, a form field or a
crop. PDF/A conversion is unavailable.

A PDF carrying a digital signature is reported as soon as it is loaded: OCR
would invalidate it. Tick **Produce a copy without the signature** to
continue; the copy no longer carries the digital signature, the original is
not modified and a visible signature remains a plain image. The box is
unticked for every new file. If the signature sits on a scanned page, that
page stays refused like any annotation.

The Tesseract models come from the system packages (Linux Mint 22, Ubuntu
24.04); PriveoPDF never downloads them. The Linux DEV build can also read verified private models without replacing system models.
