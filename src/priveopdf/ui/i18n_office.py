"""Messages for local LibreOffice conversion pages."""

OFFICE_TRANSLATIONS: dict[str, dict[str, str]] = {
    "fr": {
        "office.choose": "Choisir un fichier {formats}",
        "office.change": "Changer de fichier",
        "office.help": (
            "LibreOffice reprend la mise en page et les images en local. Les polices et les "
            "sauts de page peuvent varier. Le PDF ne conserve ni liens actifs ni commentaires."
        ),
        "office.limits": "Un fichier, 64 Mio max. Macros et actualisation des liens désactivées.",
        "office.sheets": "Feuilles visibles à exporter",
        "office.fit": "Colonnes sur une page en largeur",
        "office.calc": "Les zones d'impression du classeur déterminent les pages du PDF.",
        "office.all": "Toutes",
        "office.none": "Aucune",
        "office.inspect": "Lecture des feuilles visibles…",
        "office.progress": "Conversion locale avec LibreOffice…",
        "office.error.invalid": "Choisissez un seul fichier compatible non vide de 64 Mio maximum.",
        "office.error.changed": "Le fichier a changé. Choisissez-le à nouveau.",
        "office.error.unavailable": "LibreOffice ou son environnement isolé est indisponible.",
        "office.error.output": "Choisissez un nouveau nom de PDF.",
        "office.error.cancelled": "Traitement annulé. Aucun PDF créé.",
        "office.error.timeout": "Délai de conversion dépassé. Essayez un document plus petit.",
        "office.error.failed": (
            "Import impossible. Vérifiez le format et retirez les protections, macros ou "
            "liaisons externes sur une copie. Un classeur peut contenir jusqu'à 256 feuilles."
        ),
        "office.error.select": "Cochez au moins une feuille à exporter.",
    },
    "en": {
        "office.choose": "Choose a {formats} file",
        "office.change": "Change file",
        "office.help": (
            "LibreOffice converts the layout and images locally. Fonts and page breaks may vary. "
            "The PDF omits active links and comments."
        ),
        "office.limits": "One file up to 64 MiB. Macros and link updates are disabled.",
        "office.sheets": "Visible sheets to export",
        "office.fit": "Fit columns to one page wide",
        "office.calc": "The workbook's print areas determine which pages appear in the PDF.",
        "office.all": "All",
        "office.none": "None",
        "office.inspect": "Reading visible sheets…",
        "office.progress": "Converting locally with LibreOffice…",
        "office.error.invalid": "Choose one supported, non-empty file up to 64 MiB.",
        "office.error.changed": "The file has changed. Select it again.",
        "office.error.unavailable": "LibreOffice or its isolated environment is unavailable.",
        "office.error.output": "Choose a new PDF name.",
        "office.error.cancelled": "Cancelled. No PDF was created.",
        "office.error.timeout": "The conversion took too long. Try a smaller document.",
        "office.error.failed": (
            "Could not import the file. Check the format and remove protection, macros or "
            "external references from a copy. Workbooks can contain up to 256 sheets."
        ),
        "office.error.select": "Check at least one sheet to export.",
    },
    "es": {
        "office.choose": "Elegir un archivo {formats}",
        "office.change": "Cambiar de archivo",
        "office.help": (
            "LibreOffice convierte el diseño y las imágenes en el equipo. Las fuentes y los "
            "saltos de página pueden variar. El PDF omite los enlaces activos y los comentarios."
        ),
        "office.limits": "Un archivo, máx. 64 MiB. Macros y actualización de enlaces desactivadas.",
        "office.sheets": "Hojas visibles para exportar",
        "office.fit": "Ajustar columnas al ancho de una página",
        "office.calc": "Las áreas de impresión del libro determinan las páginas del PDF.",
        "office.all": "Todas",
        "office.none": "Ninguna",
        "office.inspect": "Leyendo las hojas visibles…",
        "office.progress": "Convirtiendo en el equipo con LibreOffice…",
        "office.error.invalid": "Elige un solo archivo compatible y no vacío de hasta 64 MiB.",
        "office.error.changed": "El archivo ha cambiado. Vuelve a elegirlo.",
        "office.error.unavailable": "LibreOffice o su entorno aislado no están disponibles.",
        "office.error.output": "Elige otro nombre para el PDF.",
        "office.error.cancelled": "Proceso cancelado. No se ha creado ningún PDF.",
        "office.error.timeout": "Se agotó el tiempo de espera. Prueba un archivo más pequeño.",
        "office.error.failed": (
            "No se pudo importar. Comprueba el formato y quita la protección, las macros o "
            "los vínculos externos de una copia. Se admiten libros de hasta 256 hojas."
        ),
        "office.error.select": "Marca al menos una hoja para exportar.",
    },
}
