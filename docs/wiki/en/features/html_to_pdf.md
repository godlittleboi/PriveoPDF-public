# HTML to PDF

## What it does

Print local HTML with headings, lists, tables and embedded images. Text stays selectable.

## How to use it

Choose a UTF-8 HTML or HTM file. Set the paper, margins and orientation, then create the PDF. To include an image, embed the PNG or JPEG data as Base64 in the image tag.

For a catalogue with multiple columns, try landscape orientation. A responsive grid adjusts its column count to the paper size and margins. Preview the resulting PDF before sending it.

Simple containers such as `div`, `section` and `main` can arrange items in a CSS grid or a Flexbox row. The converter supports fixed and proportional widths, gaps, backgrounds, borders and embedded images. It also supports simple `@media print` rules and page breaks with `break-before: page` or `break-after: page`.

### Fit a catalogue to the paper

With 10 mm margins on A4 paper, these three cards fit on one line in landscape. In portrait, the third card moves to the next line and stays centred. Add an embedded image inside each card to illustrate the catalogue.

```html
<style>
  main { display: flex; flex-wrap: wrap; justify-content: center; gap: 12pt 16pt }
  article { flex: 0 0 216pt; padding: 8px; background-color: #e5f2f3 }
  article img { width: 100% }
</style>
<main>
  <article>Aster</article>
  <article>Cobalt</article>
  <article>Delta</article>
</main>
```

The first `gap` value separates rows and the second separates columns. You can also use `row-gap` and `column-gap`. To share the extra space among the cards on each line, change `flex: 0 0 216pt` to `flex: 1 1 216pt`.

## Result

Links become text. Images keep their proportions and shrink to fit. Image metadata is discarded and transparent areas become white.

## Limits

Grids and rows support up to 12 columns. They cannot be nested in one another or combined with tables inside the same layout. Wrapping works on horizontal rows. Specify `width` or `flex-basis` to control where the row breaks. The converter keeps items in source order. It does not reproduce browser flex shrinking or explicit positioning. Check the page breaks on large cards, which can span two pages.

Up to 1 MiB in total, 500 pages and 32 still images totalling 10 million pixels. No scripts, downloads, separate image files or SVG. Supported styles include RGB colours, borders, margins, alignment and page breaks. Embedded rules can target an element, class, ID and one parent or ancestor. Stylesheets are limited to 32 KiB and 128 selectors. Review tables and hidden content before sharing.
