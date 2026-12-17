# Compose a PDF

## What it does

Run a sequence of operations on a single copy.

## How to use it

Select the first PDF. To add others, insert a merge step where needed. Add steps to keep, remove, reverse, rotate, number or compress pages. Reorder the steps and create the copy.

**Save steps** keeps up to 30 named workflows on this computer without documents or paths. Choose a workflow, click **Load** and check the page numbers before creating the copy.

### Run a workflow on several PDFs

To attach the same terms to each quote and number the combined pages, save a workflow with a merge step followed by page numbering.

1. Open **More → Batch processing** and choose the workflow from the list.
2. If it includes a merge, click **Choose appendices…** and select up to 19 shared PDFs at once.
3. Click **Add main PDFs…**, select the quotes and choose the output folder. For a workflow without a merge, use **Add PDFs…**.
4. Select a row to check the file order, steps and destination. Click **Run queue**.

You can also prepare the files and steps in Compose a PDF and choose **Same action on other files…**. Each selected file replaces the first PDF. The others are appended in order at the merge step.

Each copy is independent. If a quote lacks a required page, the queue identifies the affected step and continues with the other copies. After an error or cancellation, click **Requeue unfinished tasks** before closing the window. Review the remaining tasks and run them again. Prepare a new task if a file has changed or the steps need editing.

## Result

One PDF. Page references apply to the previous step’s result. Compression keeps that result if no space is saved.

## Limits

Up to 20 files, 12 steps and 5,000 pages. Signed PDFs are refused. Review ranges after changing the order.
