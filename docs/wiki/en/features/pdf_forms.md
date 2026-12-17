# PDF forms

## What it does

Fill in an existing PDF form or add fields to a document, including a scan.
Your original stays intact. If a PDF opens without a password, you can fill
it in and the copy does not retain usage restrictions.

## How to use it

1. Open **PDF forms** from Home or the document tools.
2. Under **Fill in fields**, click a field on the page or move between fields
   with the arrows beside the list. Type text, tick a checkbox or select a
   value from a list. In a radio group the new choice replaces the previous one.
3. Choose text, a multiline box, a checkbox, a drop-down list or a radio group.
   A unique field name is optional. For a list or group, enter 2 to 32 different
   options, one per line. Draw one rectangle for the whole group. Radio buttons
   stack vertically. Select a value or leave the field blank. **Remove last addition**
   removes an entire group at once.
4. To fix the answers onto the pages, select **Flatten copy**. Review the
   destination and choose **Save copy**.

Select a field to make it required, lock it on the copy or lower its character
limit. Complete required fields before locking them or flattening the form.
These restrictions cannot be relaxed once the copy has been saved.

### Review answers across pages

In **Fill in fields**, **Review answers** counts empty required fields and
answers to correct, such as a name that is too long. A radio group counts
once. The count updates as conditions change.

Click **Review answers** or press **F8** to visit the next field in page order.
**Shift+F8** goes back. The page appears and the answer control receives focus.
Press **Space** to tick a checkbox or choose a radio button. Moving to a field
leaves the answer unchanged. After the last field, navigation wraps to the first.

The button disappears when no fields need attention. You can keep required
fields blank in an interactive copy if you leave them editable.

### Require an address only for delivery

1. Create a checkbox named “Delivery” and a text field named “Address”.
   Select “Address” when filling the form.
2. Tick **Required field**, change **Always** to **If Delivery** and choose
   **Box checked**. You can also choose **Box unchecked** or a specific
   answer from a dropdown list or radio group, even on another page.
3. Toggle “Delivery”. An asterisk in the list marks the fields currently
   required. An answer stays in the field when it becomes optional again.
   Clear it if you do not want to share it.

You can save a blank interactive template. Before flattening, fill in
all fields marked with an asterisk. Conditional fields remain editable.
To unlink a field before saving, clear **Required field**.

Each field accepts one condition. PriveoPDF updates it without JavaScript.
Other readers see the last saved state. If another application changes an
answer without updating that state, PriveoPDF may refuse to reopen the form.

### Calculate an invoice across pages

1. Create text fields for quantities, prices and the tax rate.
2. Choose **Add a calculated field** and **Multiply (×)**. Select the quantity
   and price, name the line and draw the box for its amount. Repeat for each line.
3. For the subtotal, choose **Sum of multiple fields**. Check 2 to 32 line amounts,
   even across different pages. Check the preview and draw the subtotal box.
4. For tax, choose **Percentage (%)**, then the subtotal and rate, in that order.
   Enter 20 in the rate field for 20%. For the total, use **Add (+)** to add the
   subtotal and tax.

Each number used in a calculation can have up to 12 digits before the decimal
point or comma and 6 after, without thousands separators. Percentages round to
two decimal places and other results to six. Blank inputs leave dependent
results blank. Enter 0 for an unused line. Non-numeric inputs and division by
zero prevent saving.

PriveoPDF recalculates these fields as you type, without JavaScript. Other
readers show the last saved result. Editing values in another app may leave
a stale result and prevent this tool from reopening the form.

## Result

By default, the copy retains the interactive fields. In a flattened copy,
the answers stay visible, the fields disappear and text remains selectable.
PriveoPDF reopens the file and checks the fields or their presence in the
page content before delivering your copy.

## Limits

The reader displays fields when it recognizes their PriveoPDF appearance.
If another app has modified the form or a value is missing in the reader,
open **PDF forms** to check it. A flattened copy also works in viewers
that ignore interactive widgets.

Fields get a white background and black border. Review the result, especially
where the background may cover printed content. Flattening does not prevent
PDF edits or remove sensitive data.

Up to 500 pages, 80 fields and 32 options per list. Latin text must fit
the field (up to 120 characters including line breaks). Rectangles must be at least 10
points wide and tall on an unrotated page. Read-only fields stay locked.
Signed PDFs and files that require an opening password, XFA forms, passwords, fields shared across multiple
locations and forms with scripts or external calculations are unsupported.
