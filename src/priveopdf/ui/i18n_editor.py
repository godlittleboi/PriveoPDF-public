"""Editor and form messages, in the three interface languages."""

EDITOR_TRANSLATIONS: dict[str, dict[str, str]] = {
    "fr": {
        "edit.format_menu": "Format",
        "edit.paste_image": "Coller une image",
        "edit.left": "Aligner à gauche",
        "edit.right": "Aligner à droite",
        "edit.center": "Centrer le paragraphe",
        "edit.justify": "Justifier",
        "edit.bullet": "Liste à puces",
        "edit.spacing": "Interligne",
        "edit.table": "Tableau",
        "edit.table_fit": "Ajuster le bloc à la largeur de la page",
        "edit.table_select_row": "Sélectionner la ligne",
        "edit.table_select_col": "Sélectionner la colonne",
        "edit.table_overflow": (
            "Le tableau dépasse le cadre. Ajustez le bloc à la page ou réduisez la taille du texte."
        ),
        "edit.table_create": "Insérer le tableau",
        "edit.table_paste": "Coller des cellules",
        "edit.table_help": "Tab / Maj+Tab · Clic droit pour modifier le tableau",
        "edit.table_invalid": (
            "Copiez une plage rectangulaire de texte, au plus 100 lignes et 100 colonnes. "
            "Si elle ne tient pas, réduisez la sélection."
        ),
        "edit.table_insert": "Insérer un tableau…",
        "edit.table_add_row": "Insérer une ligne dessous",
        "edit.table_add_col": "Insérer une colonne à droite",
        "edit.table_remove_row": "Supprimer la ligne",
        "edit.table_remove_col": "Supprimer la colonne",
        "edit.table_remove_table": "Supprimer le tableau",
        "edit.rows": "Lignes",
        "edit.columns": "Colonnes",
        "edit.flow": "Le texte continue sur les pages suivantes de la copie.",
        "edit.smaller": "Réduire la taille",
        "edit.larger": "Augmenter la taille",
        "edit.file_menu": "Fichier",
        "edit.edit_menu": "Édition",
        "edit.insert_menu": "Insertion",
        "edit.view_menu": "Affichage",
        "edit.panel": "Afficher ou masquer les annotations",
        "edit.save_as": "Choisir la destination…",
        "edit.center_text": "Texte au centre de la page",
        "edit.click": (
            "Cliquez pour écrire. Double-clic pour corriger "
            "un mot. Maj + double-clic pour un paragraphe."
        ),
        "edit.collision": (
            "Pas assez de place pour les nouvelles lignes. "
            "Raccourcissez le texte ou sélectionnez un passage plus long."
        ),
        "edit.empty": "Cliquez sur la page pour écrire ou choisissez un outil dans la barre.",
        "edit.typing": "Entrée à la ligne · Ctrl+Entrée pour valider · Échap pour annuler",
        "edit.unsaved": "Changer de document et perdre les modifications non enregistrées ?",
        "edit.leave_passage": "Abandonner la saisie actuelle ? La liste reste intacte.",
        "edit.continue_annotating": "Continuer à annoter",
        "edit.recheck": "Vérifiez les corrections avec Ctrl+Maj+E avant d'enregistrer.",
        "edit.error.text_overflow": (
            "Le texte sort de la page. Réduisez la taille ou ajoutez un retour à la ligne."
        ),
        "edit.error.font_unavailable": (
            "Une police choisie est réservée à votre compte ou absente de ce PC. "
            "Choisissez une police installée pour tout le PC."
        ),
        "edit.confirm_leave": "Quitter et perdre les modifications non enregistrées ?",
        "annotate.title": ("Annoter PDF"),
        "annotate.heading": ("Annoter et modifier PDF"),
        "annotate.help": ("Écrire, ajouter une image ou un lien, retirer un objet ou signer."),
        "annotate.merge": ("Fusionner les ajouts au PDF"),
        "annotate.merge_help": (
            "Le texte, les images et les dessins font partie de la page. "
            "Les liens restent actifs. Décochez pour garder les ajouts "
            "modifiables."
        ),
        "annotate.image": ("Image"),
        "annotate.link": ("Lien"),
        "annotate.pen": ("Dessin"),
        "annotate.highlight": ("Surligner"),
        "annotate.more": ("Autres"),
        "annotate.delete": ("Supprimer"),
        "annotate.sign": ("Signer"),
        "annotate.remove": ("L'élément sélectionné"),
        "annotate.object": ("Un objet dans la page"),
        "annotate.existing": ("Une annotation existante…"),
        "annotate.certificate": ("Signature électronique visible avec certificat…"),
        "annotate.signature_image": ("Importer une image de signature…"),
        "annotate.save_first": (
            "Enregistrer les modifications sur une copie et continuer avec cette copie ?"
        ),
        "edit.link_edit": (
            "Changez la destination ou déplacez le cadre. Dans la copie, le lien "
            "reste invisible et cliquable même après aplatissement."
        ),
        "edit.link": "Lien cliquable",
        "edit.link_web": "Adresse web HTTPS",
        "edit.link_page": "Page de ce PDF",
        "edit.link_target": "Destination du lien",
        "edit.link_help": (
            "Tracez un cadre sur du texte ou une image. Il sera invisible "
            "dans la copie. Les liens restent actifs après aplatissement."
        ),
        "edit.link_invalid": (
            "Saisissez une adresse https:// sans identifiant ni port (512 caractères maximum)."
        ),
        "edit.flatten_links": "Fusionner les ajouts sauf les liens",
        "edit.separate": "Ouvre la source. Pour garder vos ajouts, ouvrez la copie enregistrée.",
        "edit.bold": "Gras",
        "edit.italic": "Italique",
        "edit.underline": "Souligné",
        "edit.write": "Écrivez ici ou cliquez dans le PDF.",
        "edit.write_limit": "Vérifiez les caractères de contrôle et la taille du texte.",
        "edit.marks": "Annotations modifiées",
        "edit.list": "Annotations ({count})",
        "forms.empty": "Choisissez un type de champ et tracez un rectangle sur la page.",
        "forms.unsupported": (
            "Formulaire trop complexe. Choisissez un PDF avec des "
            "champs simples et des choix uniques."
        ),
        "forms.invalid": (
            "Vérifiez le champ nº {number}. Le texte latin doit "
            "tenir dans le cadre ({limit} caractères maximum)."
        ),
        "edit.import_marks": "Lire les annotations de la page",
        "edit.loading_marks": "Lecture des annotations…",
        "edit.import_error": "Lecture des annotations impossible.",
        "edit.no_marks": "Aucune annotation simple et déverrouillée sur cette page.",
        "edit.available": "Page {page} · Choisir une annotation",
        "edit.import_help": "Choisissez une annotation à modifier ou à supprimer sur la copie.",
        "edit.erase_original": "Supprimer de la copie",
        "edit.existing_link": "Lien existant",
        "edit.existing_stamp": "Tampon image",
        "edit.removed": "Retrait · {kind}",
        "edit.remove_only": (
            "Le cadre indique la zone. Supprimer retire seulement cette annotation de la copie."
        ),
        "edit.removal_help": (
            "Retrait prévu sur la copie. Annuler revient à l'étape précédente. "
            "Restaurer remet l'original."
        ),
        "edit.imported": (
            "Style adapté. Rétablissez l'original avec Restaurer. "
            "Cette annotation restera interactive."
        ),
        "edit.restore": "Restaurer",
        "edit.font": "Police",
        "edit.changes": "Corrections",
        "edit.source_font": "Police d'origine",
        "edit.source_ink": "Couleur d'origine",
        "edit.source_size": "Taille auto",
        "edit.keep_change": "Ajouter à la liste",
        "edit.revise": "Reprendre",
        "edit.correction": "{n} · Page {page}",
        "edit.original_help": (
            "Double-cliquez sur une ligne pour la modifier ou sélectionnez un passage à remplacer."
        ),
        "edit.removal_label": "Passage à supprimer",
        "edit.remove_line": "Supprimer cette ligne",
        "edit.remove_paragraph": "Supprimer ce paragraphe",
        "edit.undo_removal": "Annuler la suppression",
        "edit.preview_removal": "Vérifier la suppression",
        "edit.removal_hint": "Ctrl+Entrée pour vérifier la suppression. Ctrl+Z pour annuler.",
        "edit.removal_preview": "Pour des données sensibles, utilisez plutôt Caviarder.",
        "edit.line_help": (
            "Sélectionnez les mots à formater. Ctrl+Entrée pour vérifier, Échap pour annuler."
        ),
        "edit.show_before": "Voir l'original",
        "edit.show_after": "Voir la correction",
        "edit.replace_required": "Choisissez un passage unique et une taille auto ou de 5 à 72 pt.",
        "edit.replace_ready": (
            "Relisez la correction. Vous pouvez annoter la page ou enregistrer la copie."
        ),
        "edit.auto": "Brouillons et reprise automatique…",
        "edit.auto.input": "La saisie en cours est sauvegardée dans {folder}.",
        "edit.auto.resumed": (
            "Saisie récupérée, brouillons actifs. Vérifiez les corrections "
            "avant de les enregistrer."
        ),
        "edit.auto.choose": (
            "Choisir où conserver les deux brouillons PDF et la saisie en cours de ce document"
        ),
        "edit.auto.manual": "Dans {folder}. Reprise manuelle uniquement.",
        "edit.auto.recovered": "Brouillon récupéré. Réactivez les brouillons dans Fichier.",
        "edit.auto.lost": (
            "Un travail interrompu n'a pas pu être repris. "
            "Ses fichiers restent dans le dossier {folder}."
        ),
        "edit.auto.ready": "Deux copies des modifications vérifiées resteront dans {folder}.",
        "edit.auto.error": "Échec du brouillon. Vérifiez le dossier et vos modifications.",
        "forms.add_calculated": "Ajouter un champ calculé",
        "forms.left_operand": "Premier champ",
        "forms.right_operand": "Second champ",
        "forms.operator": "Opération",
        "forms.length": "Caractères max.",
        "forms.required": "Champ obligatoire",
        "forms.review": "À vérifier ({count}) · F8",
        "forms.review_help": "Réponse suivante à vérifier (F8) ou précédente (Maj+F8).",
        "forms.condition": "Quand rendre le champ obligatoire",
        "forms.condition_value": "Réponse attendue",
        "forms.always": "Toujours",
        "forms.when": "Si {field}",
        "forms.state.1": "Case cochée",
        "forms.state.0": "Case décochée",
        "forms.active": ("Obligatoire maintenant. La condition se met à jour dans PriveoPDF."),
        "forms.optional": "Facultatif maintenant. La condition se met à jour dans PriveoPDF.",
        "forms.in_use": (
            "Décochez Champ obligatoire pour retirer ce lien avant de supprimer le dernier champ."
        ),
        "forms.lock": "Verrouiller sur la copie",
        "forms.operation.add": "Addition (+)",
        "forms.operation.subtract": "Soustraction (\N{MINUS SIGN})",
        "forms.operation.multiply": "Multiplication (\N{MULTIPLICATION SIGN})",
        "forms.operation.divide": "Division (÷)",
        "forms.operation.percent": "Pourcentage (%)",
        "forms.operation.sum": "Somme de plusieurs champs",
        "forms.calc_help": "Choisissez deux champs, puis tracez le résultat.",
        "forms.summands": "Cochez 2 à 32 champs, puis tracez la somme.",
        "forms.sum_ready": "Tracez la somme de {count} champs.",
        "forms.percent_help": "Montant puis taux (20 pour 20 %). Arrondi au centime.",
        "forms.calc_sources": "Ajoutez d'abord des champs de texte.",
        "forms.preview": "Aperçu {value} · Recalcul dans PriveoPDF uniquement.",
        "forms.calc_invalid": "Vérifiez les nombres et évitez de diviser par zéro.",
        "forms.missing": (
            "Remplissez le champ obligatoire nº {number} avant de verrouiller ou d'aplatir."
        ),
        "forms.add_choice": "Ajouter une liste déroulante",
        "forms.add_radio": "Ajouter un groupe radio",
        "forms.add_multiline": "Ajouter une zone multiligne",
        "forms.name": "Nom du champ (facultatif)",
        "forms.options": "Une option par ligne, puis tracez un rectangle pour le groupe.",
        "forms.lines": "Texte sur plusieurs lignes, 120 caractères au total.",
        "forms.invalid_options": "Entrez 2 à 32 options différentes, une par ligne.",
        "forms.option_size": "Raccourcissez les options ou tracez une zone plus grande et libre.",
        "forms.invalid_name": "Choisissez un nom de champ unique sans point.",
    },
    "en": {
        "edit.format_menu": "Format",
        "edit.paste_image": "Paste image",
        "edit.left": "Align left",
        "edit.right": "Align right",
        "edit.center": "Center paragraph",
        "edit.justify": "Justify",
        "edit.bullet": "Bulleted list",
        "edit.spacing": "Line spacing",
        "edit.table": "Table",
        "edit.table_fit": "Fit block to page width",
        "edit.table_select_row": "Select row",
        "edit.table_select_col": "Select column",
        "edit.table_overflow": (
            "The table does not fit. Fit the block to the page or reduce the font size."
        ),
        "edit.table_create": "Insert table",
        "edit.table_paste": "Paste cells",
        "edit.table_help": "Tab / Shift+Tab · Right-click to edit the table",
        "edit.table_invalid": (
            "Copy a rectangular text range of up to 100 rows and 100 columns. "
            "If it does not fit, reduce the selection."
        ),
        "edit.table_insert": "Insert table…",
        "edit.table_add_row": "Insert row below",
        "edit.table_add_col": "Insert column to the right",
        "edit.table_remove_row": "Delete row",
        "edit.table_remove_col": "Delete column",
        "edit.table_remove_table": "Delete table",
        "edit.rows": "Rows",
        "edit.columns": "Columns",
        "edit.flow": "Text continues on the next pages of the copy.",
        "edit.smaller": "Decrease font size",
        "edit.larger": "Increase font size",
        "edit.file_menu": "File",
        "edit.edit_menu": "Edit",
        "edit.insert_menu": "Insert",
        "edit.view_menu": "View",
        "edit.panel": "Show or hide annotations",
        "edit.save_as": "Choose destination…",
        "edit.center_text": "Text at the centre of the page",
        "edit.click": (
            "Click to type. Double-click to edit a word. Shift + double-click to edit a paragraph."
        ),
        "edit.collision": (
            "There is not enough room for the new lines. "
            "Shorten the text or select a longer passage."
        ),
        "edit.empty": "Click the page to type or choose a tool from the toolbar.",
        "edit.typing": "Enter for a new line · Ctrl+Enter to finish · Esc to cancel",
        "edit.unsaved": "Change document and discard unsaved edits?",
        "edit.leave_passage": "Discard this entry? Your listed changes will be kept.",
        "edit.continue_annotating": "Continue annotating",
        "edit.recheck": "Check your corrections with Ctrl+Shift+E before saving.",
        "edit.error.text_overflow": (
            "Text goes off the page. Reduce its size or add a line break."
        ),
        "edit.error.font_unavailable": (
            "A chosen font is only installed for your account or is missing on this PC. "
            "Choose a font installed for the whole PC."
        ),
        "edit.confirm_leave": "Leave the editor and discard unsaved changes?",
        "annotate.title": ("Annotate PDF"),
        "annotate.heading": ("Annotate and edit PDF"),
        "annotate.help": ("Write, add an image or a link, remove an object or sign."),
        "annotate.merge": ("Merge additions into PDF"),
        "annotate.merge_help": (
            "Embed text, images and drawings in the page. Links stay "
            "active. Clear to keep additions editable."
        ),
        "annotate.image": ("Image"),
        "annotate.link": ("Link"),
        "annotate.pen": ("Draw"),
        "annotate.highlight": ("Highlight"),
        "annotate.more": ("More"),
        "annotate.delete": ("Delete"),
        "annotate.sign": ("Sign"),
        "annotate.remove": ("Selected item"),
        "annotate.object": ("Object on this page"),
        "annotate.existing": ("Existing annotation…"),
        "annotate.certificate": ("Visible electronic signature with certificate…"),
        "annotate.signature_image": ("Import a signature image…"),
        "annotate.save_first": ("Save the edits to a copy and continue with it?"),
        "edit.link_edit": (
            "Change the destination or move the box. The link stays invisible "
            "and clickable in the copy even after flattening."
        ),
        "edit.link": "Clickable link",
        "edit.link_web": "HTTPS web address",
        "edit.link_page": "Page in this PDF",
        "edit.link_target": "Link destination",
        "edit.link_help": (
            "Draw a box over text or an image. The box is invisible "
            "in the copy. Links remain active after flattening."
        ),
        "edit.link_invalid": (
            "Enter an https:// address without credentials or a port (up to 512 characters)."
        ),
        "edit.flatten_links": "Merge additions except links",
        "edit.separate": "Opens the original. To keep your changes, open the saved copy.",
        "edit.bold": "Bold",
        "edit.italic": "Italic",
        "edit.underline": "Underline",
        "edit.write": "Type here or click in the PDF.",
        "edit.write_limit": "Check the text, control characters and size of the addition.",
        "edit.marks": "Edited annotations",
        "edit.list": "Annotations ({count})",
        "forms.empty": "Choose a field type and draw a rectangle on the page.",
        "forms.unsupported": (
            "Unsupported form. Choose a PDF with simple fields and single selections."
        ),
        "forms.invalid": (
            "Check field {number}. The Latin text must fit in the box (up to {limit} characters)."
        ),
        "edit.import_marks": "Read page annotations",
        "edit.loading_marks": "Reading annotations…",
        "edit.import_error": "Cannot read page annotations.",
        "edit.no_marks": "No supported unlocked annotations on this page.",
        "edit.available": "Page {page} · Choose an annotation",
        "edit.import_help": "Choose an annotation to edit or delete from the copy.",
        "edit.erase_original": "Delete from copy",
        "edit.existing_link": "Existing link",
        "edit.existing_stamp": "Image stamp",
        "edit.removed": "Delete · {kind}",
        "edit.remove_only": (
            "The frame shows the area. Delete removes only this annotation from the copy."
        ),
        "edit.removal_help": (
            "Marked for deletion on the copy. Undo goes back one step. Restore "
            "brings back the original."
        ),
        "edit.imported": (
            "Style adapted. Restore reverts to the original. This annotation stays editable."
        ),
        "edit.restore": "Restore",
        "edit.font": "Font",
        "edit.changes": "Changes",
        "edit.source_font": "Original font",
        "edit.source_ink": "Original colour",
        "edit.source_size": "Auto size",
        "edit.keep_change": "Add to list",
        "edit.revise": "Revise",
        "edit.correction": "{n} · Page {page}",
        "edit.original_help": "Double-click a line to edit it or select a passage to replace.",
        "edit.removal_label": "Text to remove",
        "edit.remove_line": "Remove this line",
        "edit.remove_paragraph": "Remove this paragraph",
        "edit.undo_removal": "Undo removal",
        "edit.preview_removal": "Preview removal",
        "edit.removal_hint": "Press Ctrl+Enter to preview removal or Ctrl+Z to restore the text.",
        "edit.removal_preview": "Review the removed passage. Use Redact for sensitive information.",
        "edit.line_help": ("Select words to format them. Ctrl+Enter to preview, Escape to cancel."),
        "edit.show_before": "Show original",
        "edit.show_after": "Show changes",
        "edit.replace_required": "Choose a unique passage and automatic size or 5 to 72 pt.",
        "edit.replace_ready": "Check the change. You can annotate the page or save a copy.",
        "edit.auto": "Automatic drafts and recovery…",
        "edit.auto.input": "Your current edits are saved in {folder}.",
        "edit.auto.resumed": "Edits restored. Drafts are on. Preview corrections before saving.",
        "edit.auto.choose": (
            "Choose where to keep the last two PDF drafts and your work in progress"
        ),
        "edit.auto.manual": "Saved in {folder}. Reopen manually.",
        "edit.auto.recovered": "Draft recovered. Re-enable drafts in File.",
        "edit.auto.lost": (
            "Interrupted work could not be restored. Its files remain in the folder {folder}."
        ),
        "edit.auto.ready": "Two copies of checked changes will remain in {folder}.",
        "edit.auto.error": "Draft not saved. Check the folder and your changes.",
        "forms.add_calculated": "Add a calculated field",
        "forms.left_operand": "First field",
        "forms.right_operand": "Second field",
        "forms.operator": "Operation",
        "forms.length": "Max. characters",
        "forms.required": "Required field",
        "forms.review": "Review answers ({count}) · F8",
        "forms.review_help": "Check the next answer (F8) or the previous one (Shift+F8).",
        "forms.condition": "When to require this field",
        "forms.condition_value": "Expected answer",
        "forms.always": "Always",
        "forms.when": "If {field}",
        "forms.state.1": "Box checked",
        "forms.state.0": "Box unchecked",
        "forms.active": "Required now. PriveoPDF updates this condition as you type.",
        "forms.optional": "Optional now. PriveoPDF updates this condition as you type.",
        "forms.in_use": ("Clear Required field to unlink this field before removing the last one."),
        "forms.lock": "Lock on the copy",
        "forms.operation.add": "Add (+)",
        "forms.operation.subtract": "Subtract (\N{MINUS SIGN})",
        "forms.operation.multiply": "Multiply (\N{MULTIPLICATION SIGN})",
        "forms.operation.divide": "Divide (÷)",
        "forms.operation.percent": "Percentage (%)",
        "forms.operation.sum": "Sum of multiple fields",
        "forms.calc_help": "Choose two fields, then draw the result.",
        "forms.summands": "Check 2 to 32 fields, then draw the sum.",
        "forms.sum_ready": "Draw the sum of {count} fields.",
        "forms.percent_help": "Amount then rate (20 for 20%). Rounded to two decimal places.",
        "forms.calc_sources": "Add text fields first.",
        "forms.preview": "Preview {value} · Only PriveoPDF updates the result.",
        "forms.calc_invalid": "Check the numbers and avoid division by zero.",
        "forms.missing": "Complete required field no. {number} before locking or flattening.",
        "forms.add_choice": "Add a drop-down list",
        "forms.add_radio": "Add a radio group",
        "forms.add_multiline": "Add a multiline box",
        "forms.name": "Field name (optional)",
        "forms.options": "One option per line, then draw a rectangle for the group.",
        "forms.lines": "Text over several lines, up to 120 characters in total.",
        "forms.invalid_options": "Enter 2 to 32 distinct options, one per line.",
        "forms.option_size": "Shorten the options or draw a bigger area clear of other fields.",
        "forms.invalid_name": "Choose a unique field name without periods.",
    },
    "es": {
        "edit.format_menu": "Formato",
        "edit.paste_image": "Pegar imagen",
        "edit.left": "Alinear a la izquierda",
        "edit.right": "Alinear a la derecha",
        "edit.center": "Centrar párrafo",
        "edit.justify": "Justificar",
        "edit.bullet": "Lista con viñetas",
        "edit.spacing": "Interlineado",
        "edit.table": "Tabla",
        "edit.table_fit": "Ajustar el bloque al ancho de la página",
        "edit.table_select_row": "Seleccionar fila",
        "edit.table_select_col": "Seleccionar columna",
        "edit.table_overflow": (
            "La tabla no cabe. Ajuste el bloque a la página o reduzca el tamaño de letra."
        ),
        "edit.table_create": "Insertar tabla",
        "edit.table_paste": "Pegar celdas",
        "edit.table_help": "Tab / Mayús+Tab · Clic derecho para editar la tabla",
        "edit.table_invalid": (
            "Copie un rango rectangular de texto de hasta 100 filas y 100 columnas. "
            "Si no cabe, reduzca la selección."
        ),
        "edit.table_insert": "Insertar tabla…",
        "edit.table_add_row": "Insertar fila debajo",
        "edit.table_add_col": "Insertar columna a la derecha",
        "edit.table_remove_row": "Eliminar fila",
        "edit.table_remove_col": "Eliminar columna",
        "edit.table_remove_table": "Eliminar tabla",
        "edit.rows": "Filas",
        "edit.columns": "Columnas",
        "edit.flow": "El texto continúa en las páginas siguientes de la copia.",
        "edit.smaller": "Disminuir tamaño",
        "edit.larger": "Aumentar tamaño",
        "edit.file_menu": "Archivo",
        "edit.edit_menu": "Editar",
        "edit.insert_menu": "Insertar",
        "edit.view_menu": "Ver",
        "edit.panel": "Mostrar u ocultar anotaciones",
        "edit.save_as": "Cambiar destino…",
        "edit.center_text": "Texto en el centro de la página",
        "edit.click": (
            "Clic para escribir. Doble clic para editar una "
            "palabra. Mayús + doble clic para un párrafo."
        ),
        "edit.collision": (
            "No hay espacio para más líneas. Acorte el texto o seleccione un fragmento más largo."
        ),
        "edit.empty": "Haz clic en la página para escribir o elige una herramienta de la barra.",
        "edit.typing": "Intro para nueva línea · Ctrl+Intro para terminar · Esc para cancelar",
        "edit.unsaved": "¿Cambiar de documento y descartar los cambios sin guardar?",
        "edit.leave_passage": "¿Descartar esta entrada? Se conservará la lista de cambios.",
        "edit.continue_annotating": "Seguir anotando",
        "edit.recheck": "Compruebe los cambios con Ctrl+Mayús+E antes de guardar.",
        "edit.error.text_overflow": (
            "El texto sale de la página. Reduzca el tamaño o añada un salto de línea."
        ),
        "edit.error.font_unavailable": (
            "Una fuente elegida solo está instalada para su cuenta o falta en este PC. "
            "Elija una fuente instalada para todo el PC."
        ),
        "edit.confirm_leave": "¿Salir del editor y descartar los cambios sin guardar?",
        "annotate.title": ("Anotar PDF"),
        "annotate.heading": ("Anotar y editar PDF"),
        "annotate.help": ("Escriba, añada imágenes o enlaces, quite objetos o firme."),
        "annotate.merge": ("Integrar los cambios en el PDF"),
        "annotate.merge_help": (
            "Integra texto, imágenes y dibujos en la página. Los enlaces "
            "siguen activos. Desmarque para poder editar los cambios."
        ),
        "annotate.image": ("Imagen"),
        "annotate.link": ("Enlace"),
        "annotate.pen": ("Dibujo"),
        "annotate.highlight": ("Resaltar"),
        "annotate.more": ("Más"),
        "annotate.delete": ("Eliminar"),
        "annotate.sign": ("Firmar"),
        "annotate.remove": ("Elemento seleccionado"),
        "annotate.object": ("Un objeto de la página"),
        "annotate.existing": ("Anotación existente…"),
        "annotate.certificate": ("Firma electrónica visible con certificado…"),
        "annotate.signature_image": ("Importar una imagen de firma…"),
        "annotate.save_first": ("¿Guardar los cambios en una copia y continuar con ella?"),
        "edit.link_edit": (
            "Cambie el destino o mueva el marco. En la copia, el enlace seguirá "
            "invisible y activo incluso después de aplanar."
        ),
        "edit.link": "Enlace clicable",
        "edit.link_web": "Dirección web HTTPS",
        "edit.link_page": "Página de este PDF",
        "edit.link_target": "Destino del enlace",
        "edit.link_help": (
            "Dibuje un marco sobre texto o una imagen. Será invisible "
            "en la copia. Los enlaces seguirán activos tras aplanar."
        ),
        "edit.link_invalid": (
            "Escriba una dirección https:// sin credenciales ni puerto (hasta 512 caracteres)."
        ),
        "edit.flatten_links": "Integrar los cambios salvo los enlaces",
        "edit.separate": "Abre el original. Para conservar los cambios, abra la copia guardada.",
        "edit.bold": "Negrita",
        "edit.italic": "Cursiva",
        "edit.underline": "Subrayado",
        "edit.write": "Escriba aquí o haga clic en el PDF.",
        "edit.write_limit": "Revise el texto, los caracteres de control y el tamaño del contenido.",
        "edit.marks": "Anotaciones modificadas",
        "edit.list": "Anotaciones ({count})",
        "forms.empty": "Elija un tipo de campo y dibuje un rectángulo en la página.",
        "forms.unsupported": (
            "Formulario incompatible. Elija un PDF con campos "
            "sencillos y opciones de selección única."
        ),
        "forms.invalid": (
            "Revise el campo {number}. El texto latino debe caber "
            "en el recuadro (máximo {limit} caracteres)."
        ),
        "edit.import_marks": "Leer anotaciones de la página",
        "edit.loading_marks": "Leyendo anotaciones…",
        "edit.import_error": "No se pudieron leer las anotaciones.",
        "edit.no_marks": "No hay anotaciones compatibles y desbloqueadas en esta página.",
        "edit.available": "Página {page} · Elegir anotación",
        "edit.import_help": "Elija una anotación para modificarla o eliminarla de la copia.",
        "edit.erase_original": "Eliminar de la copia",
        "edit.existing_link": "Enlace existente",
        "edit.existing_stamp": "Sello de imagen",
        "edit.removed": "Eliminar · {kind}",
        "edit.remove_only": (
            "El marco señala la zona. Eliminar quita solo esta anotación de la copia."
        ),
        "edit.removal_help": (
            "Se eliminará de la copia. Deshacer vuelve al paso anterior. "
            "Restaurar recupera el original."
        ),
        "edit.imported": (
            "Estilo adaptado. Restaurar recupera el original. La anotación seguirá siendo editable."
        ),
        "edit.restore": "Restaurar",
        "edit.font": "Fuente",
        "edit.changes": "Cambios",
        "edit.source_font": "Fuente original",
        "edit.source_ink": "Color original",
        "edit.source_size": "Tamaño auto",
        "edit.keep_change": "Añadir a la lista",
        "edit.revise": "Revisar",
        "edit.correction": "{n} · Página {page}",
        "edit.original_help": (
            "Haga doble clic en una línea para editarla o seleccione un pasaje para sustituirlo."
        ),
        "edit.removal_label": "Texto que se eliminará",
        "edit.remove_line": "Eliminar esta línea",
        "edit.remove_paragraph": "Eliminar este párrafo",
        "edit.undo_removal": "Deshacer eliminación",
        "edit.preview_removal": "Revisar eliminación",
        "edit.removal_hint": "Ctrl+Intro para revisar la eliminación. Ctrl+Z para deshacer.",
        "edit.removal_preview": "Para datos sensibles, use la herramienta de censura.",
        "edit.line_help": (
            "Seleccione las palabras. Ctrl+Intro para ver la vista previa, Esc para cancelar."
        ),
        "edit.show_before": "Ver original",
        "edit.show_after": "Ver cambios",
        "edit.replace_required": "Elija un texto único y tamaño automático o de 5 a 72 pt.",
        "edit.replace_ready": ("Revise el cambio. Puede anotar la página o guardar una copia."),
        "edit.auto": "Borradores y recuperación automática…",
        "edit.auto.input": "Cambios guardados en {folder}.",
        "edit.auto.resumed": (
            "Cambios recuperados. Borradores activos. Revise las correcciones antes de guardar."
        ),
        "edit.auto.choose": (
            "Elija dónde guardar los dos últimos borradores PDF y los cambios en curso"
        ),
        "edit.auto.manual": "Guardado en {folder}. Ábralo manualmente.",
        "edit.auto.recovered": "Borrador recuperado. Reactive los borradores en Archivo.",
        "edit.auto.lost": (
            "No se pudo recuperar un trabajo interrumpido. "
            "Sus archivos siguen en la carpeta {folder}."
        ),
        "edit.auto.ready": "Se guardarán dos copias de los cambios verificados en {folder}.",
        "edit.auto.error": "No se guardó el borrador. Compruebe la carpeta y los cambios.",
        "forms.add_calculated": "Añadir un campo calculado",
        "forms.left_operand": "Primer campo",
        "forms.right_operand": "Segundo campo",
        "forms.operator": "Operación",
        "forms.length": "Máx. de caracteres",
        "forms.required": "Campo obligatorio",
        "forms.review": "Revisar ({count}) · F8",
        "forms.review_help": "Revise la respuesta siguiente (F8) o la anterior (Mayús+F8).",
        "forms.condition": "Cuándo exigir el campo",
        "forms.condition_value": "Respuesta esperada",
        "forms.always": "Siempre",
        "forms.when": "Si {field}",
        "forms.state.1": "Casilla marcada",
        "forms.state.0": "Casilla sin marcar",
        "forms.active": (
            "Obligatorio ahora. PriveoPDF actualiza esta condición al rellenar el formulario."
        ),
        "forms.optional": (
            "Opcional ahora. PriveoPDF actualiza esta condición al rellenar el formulario."
        ),
        "forms.in_use": (
            "Desmarque Campo obligatorio para quitar el vínculo antes de eliminar el último campo."
        ),
        "forms.lock": "Bloquear en la copia",
        "forms.operation.add": "Suma (+)",
        "forms.operation.subtract": "Resta (\N{MINUS SIGN})",
        "forms.operation.multiply": "Multiplicación (\N{MULTIPLICATION SIGN})",
        "forms.operation.divide": "División (÷)",
        "forms.operation.percent": "Porcentaje (%)",
        "forms.operation.sum": "Suma de varios campos",
        "forms.calc_help": "Elija dos campos y dibuje el resultado.",
        "forms.summands": "Marque de 2 a 32 campos y dibuje la suma.",
        "forms.sum_ready": "Dibuje la suma de {count} campos.",
        "forms.percent_help": "Importe y tasa (20 para el 20 %). Se redondea al céntimo.",
        "forms.calc_sources": "Añada primero campos de texto.",
        "forms.preview": "Vista previa {value} · Solo PriveoPDF recalcula el resultado.",
        "forms.calc_invalid": "Revise los números y evite dividir por cero.",
        "forms.missing": "Complete el campo obligatorio n.º {number} antes de bloquear o aplanar.",
        "forms.add_choice": "Añadir lista desplegable",
        "forms.add_radio": "Añadir grupo de opciones",
        "forms.add_multiline": "Añadir campo multilínea",
        "forms.name": "Nombre del campo (opcional)",
        "forms.options": "Una opción por línea. Dibuje un rectángulo para el grupo.",
        "forms.lines": "Texto en varias líneas, hasta 120 caracteres en total.",
        "forms.invalid_options": "Escriba de 2 a 32 opciones distintas, una por línea.",
        "forms.option_size": "Use opciones más cortas o dibuje una zona libre más grande.",
        "forms.invalid_name": "Elija un nombre de campo único sin puntos.",
    },
}
