"""Tool-specific strings, independent of the main translation catalogue."""

_LABELS = {
    "title": ("COMPOSER UN PDF", "COMPOSE A PDF", "COMPONER UN PDF"),
    "description": (
        "Enchaînez plusieurs opérations pour créer une seule copie.",
        "Combine operations to create a single copy.",
        "Combina operaciones para crear una sola copia.",
    ),
    "action": ("Créer le PDF", "Create PDF", "Crear PDF"),
    "suffix": ("_composé", "_composed", "_compuesto"),
    "search": (
        "enchaîner opérations étapes assembler pages ordre fusion rotation numéro compression",
        "combine operations workflow steps assemble pages order merge rotate number compress",
        "combinar operaciones pasos unir páginas ordenar girar numerar comprimir",
    ),
    "save": ("Enregistrer les étapes", "Save steps", "Guardar pasos"),
    "presets": ("Mes scénarios", "My workflows", "Mis escenarios"),
    "load": ("Charger", "Load", "Cargar"),
    "delete": ("Supprimer", "Delete", "Eliminar"),
    "name": (
        "Nom local du scénario, sans nom de fichier",
        "Local workflow name, without a filename",
        "Nombre local del escenario, sin nombre de archivo",
    ),
    "invalid_name": (
        "Choisissez un nom différent, sans caractères spéciaux. Limite de 30 scénarios.",
        "Choose a different name without special characters. Up to 30 workflows.",
        "Elige otro nombre sin caracteres especiales. Máximo de 30 escenarios.",
    ),
    "replace": (
        "Remplacer les étapes actuelles ?",
        "Replace the current steps?",
        "¿Reemplazar los pasos actuales?",
    ),
    "forget": (
        "Supprimer ce scénario enregistré ?",
        "Delete this saved workflow?",
        "¿Eliminar este escenario guardado?",
    ),
    "add": ("Ajouter une étape", "Add step", "Añadir paso"),
    "kind": ("Opération à ajouter", "Operation to add", "Operación que añadir"),
    "steps": ("Étapes dans l'ordre", "Steps in order", "Pasos en orden"),
    "files": ("Ordre des PDF", "PDF order", "Orden de los PDF"),
    "merge": ("Fusionner les PDF", "Merge PDFs", "Unir PDF"),
    "keep": ("Choisir et ordonner les pages", "Select and order pages", "Elegir y ordenar páginas"),
    "remove": ("Retirer des pages", "Remove pages", "Quitar páginas"),
    "reverse": (
        "Inverser l'ordre des pages",
        "Reverse page order",
        "Invertir el orden de las páginas",
    ),
    "rotate": ("Faire pivoter", "Rotate pages", "Girar páginas"),
    "numbers": ("Numéroter les pages", "Number pages", "Numerar páginas"),
    "compress": ("Compresser sans perte", "Compress losslessly", "Comprimir sin pérdida"),
    "help": (
        "Les étapes s'appliquent au premier PDF. La fusion y ajoute les suivants dans "
        "l'ordre affiché. Chaque étape reprend le résultat précédent. Pour plusieurs copies, "
        "utilisez Plus → Traitement par lot.",
        "Steps apply to the first PDF. Merge appends the others in the order shown. "
        "Each step uses the previous result. For multiple copies, use More → Batch processing.",
        "Los pasos se aplican al primer PDF. Unir añade los demás en el orden indicado. "
        "Cada paso usa el resultado anterior. Para varias copias, Más → Procesamiento por lotes.",
    ),
    "pages": (
        "Pages de cette étape, par exemple 3,1-2",
        "Pages for this step, e.g. 3,1-2",
        "Páginas de este paso, p. ej. 3,1-2",
    ),
    "all": ("Toutes les pages, ou 1-3,5", "All pages, or 1-3,5", "Todas las páginas, o 1-3,5"),
    "angle": ("Angle de rotation", "Rotation angle", "Ángulo de giro"),
    "choose": (
        "Choisissez une opération puis ajoutez-la à la liste.",
        "Choose an operation and add it to the list.",
        "Elige una operación y añádela a la lista.",
    ),
    "merge_required": (
        "Ajoutez une fusion pour inclure les autres PDF.",
        "Add a merge step to include the other PDFs.",
        "Añade un paso para unir los demás PDF.",
    ),
    "merge_invalid": (
        "La fusion nécessite au moins deux PDF et peut être utilisée une seule fois.",
        "Merge requires at least two PDFs and can be used only once.",
        "Se necesitan al menos dos PDF y solo se pueden unir una vez.",
    ),
    "limit": (
        "Maximum de 20 PDF, 12 étapes et 5 000 pages.",
        "Maximum of 20 PDFs, 12 steps and 5,000 pages.",
        "Máximo de 20 PDF, 12 pasos y 5000 páginas.",
    ),
    "source": (
        "Impossible de vérifier les pages. Rechargez les PDF.",
        "Could not check the pages. Reload the PDFs.",
        "No se han podido verificar las páginas. Vuelve a cargar los PDF.",
    ),
    "signed": (
        "Choisissez des PDF sans signature numérique.",
        "Choose PDFs without digital signatures.",
        "Elige PDF sin firmas digitales.",
    ),
    "invalid": (
        "Étape {index} · {count} p. Vérifiez les numéros et gardez au moins une page.",
        "Step {index} · {count} p. Check page numbers and keep at least one page.",
        "Paso {index} · {count} pág. Revisa los números y conserva al menos una página.",
    ),
    "row": (
        "{index}. {name} → {count} p.",
        "{index}. {name} → {count} p.",
        "{index}. {name} → {count} pág.",
    ),
    "progress": (
        "Étape {index}/{total} · {name}",
        "Step {index}/{total} · {name}",
        "Paso {index}/{total} · {name}",
    ),
    "publish": ("Vérification de la copie", "Checking the copy", "Verificando la copia"),
    "failed": ("Étape {index} · {message}", "Step {index} · {message}", "Paso {index} · {message}"),
    "skipped": (
        "Compression ignorée, aucun gain de taille.",
        "Compression skipped because it did not reduce file size.",
        "Se omitió la compresión porque no redujo el tamaño.",
    ),
    "no_gain": (
        "La compression seule ne réduit pas ce PDF. Aucune copie créée.",
        "Compression alone did not reduce this PDF. No copy created.",
        "La compresión no redujo el PDF. No se creó ninguna copia.",
    ),
    "clean": (
        "La suppression des fichiers temporaires a échoué.",
        "Temporary files could not be removed.",
        "No se han podido borrar los archivos temporales.",
    ),
    "generic": (
        "Composition impossible. Vérifiez les sources et la destination.",
        "Could not compose the PDF. Check the sources and destination.",
        "No se pudo componer el PDF. Comprueba los archivos y el destino.",
    ),
}

COMPOSE = {
    language: {f"compose.{key}": row[index] for key, row in _LABELS.items()}
    for index, language in enumerate(("fr", "en", "es"))
}
