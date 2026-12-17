"""User-facing scanner messages shared by the Qt page and the standalone helper."""

from __future__ import annotations

_MESSAGES = {
    "scan.title": ("Scanner vers PDF", "Scan to PDF", "Escanear a PDF"),
    "scan.help": (
        "Recherchez un scanner USB, puis numérisez et confirmez chaque page. Les images "
        "temporaires sont retirées après création du PDF ou à la fermeture de "
        "l'application.",
        "Find a USB scanner, then scan and confirm each page. Temporary images are "
        "removed after the PDF is created or when the app closes.",
        "Busque un escáner USB, escanee y confirme cada página. Las imágenes temporales "
        "se borran al crear el PDF o cerrar la aplicación.",
    ),
    "scan.loading": ("Vérification de la page…", "Checking the page…", "Comprobando la página…"),
    "scan.find": ("Rechercher les scanners USB", "Find USB scanners", "Buscar escáneres USB"),
    "scan.device": ("Scanner", "Scanner", "Escáner"),
    "scan.source": ("Source", "Source", "Origen"),
    "scan.auto": ("Par défaut", "Device default", "Predeterminado"),
    "scan.flatbed": ("Vitre", "Flatbed", "Cristal"),
    "scan.adf": ("Chargeur (une page)", "Feeder (one page)", "Alimentador (una página)"),
    "scan.mode": ("Couleurs", "Colour mode", "Modo de color"),
    "scan.color": ("Couleur", "Colour", "Color"),
    "scan.gray": ("Niveaux de gris", "Grayscale", "Escala de grises"),
    "scan.dpi": ("Résolution", "Resolution", "Resolución"),
    "scan.resolution": ("{dpi} ppp", "{dpi} dpi", "{dpi} ppp"),
    "scan.add": ("Numériser une page", "Scan one page", "Escanear una página"),
    "scan.page": ("Page {number}", "Page {number}", "Página {number}"),
    "scan.search": (
        "Recherche des scanners USB…",
        "Finding USB scanners…",
        "Buscando escáneres USB…",
    ),
    "scan.wait": (
        "Confirmez sur la fenêtre du scanner, puis attendez la fin de la numérisation.",
        "Confirm in the scanner window, then wait for the scan to finish.",
        "Confirme en la ventana del escáner y espere a que finalice el escaneo.",
    ),
    "scan.confirm": (
        "Numériser maintenant une page avec {device} à {dpi} ppp ?",
        "Scan one page now with {device} at {dpi} dpi?",
        "¿Escanear ahora una página con {device} a {dpi} ppp?",
    ),
    "scan.empty": (
        "Aucun scanner USB compatible détecté. Vérifiez le branchement, le pilote SANE et "
        "les autorisations USB.",
        "No compatible USB scanner found. Check the cable, SANE driver and USB permissions.",
        "No se detectó un escáner USB compatible. Compruebe el cable, el controlador SANE "
        "y los permisos USB.",
    ),
    "scan.unavailable": (
        "Service USB indisponible. Vérifiez la présence de scanimage (sane-utils) et de "
        "Zenity, puis relancez PriveoPDF.",
        "USB service unavailable. Check that scanimage (sane-utils) and Zenity are "
        "available, then restart PriveoPDF.",
        "Servicio USB no disponible. Compruebe que scanimage (sane-utils) y Zenity estén "
        "disponibles y reinicie PriveoPDF.",
    ),
    "scan.ready": (
        "Placez la feuille, choisissez les réglages et cliquez sur Numériser une page.",
        "Load the sheet, choose settings and click Scan one page.",
        "Coloque la hoja, elija los ajustes y pulse Escanear una página.",
    ),
    "scan.required": (
        "Ajoutez une page pour créer le PDF.",
        "Add a page to create the PDF.",
        "Añada una página para crear el PDF.",
    ),
    "scan.added": (
        "Page ajoutée. Ajoutez la suivante ou créez le PDF.",
        "Page added. Add another or create the PDF.",
        "Página añadida. Añada otra o cree el PDF.",
    ),
    "scan.changed": (
        "Le scanner a changé. Relancez la recherche.",
        "The scanner changed. Find scanners again.",
        "El escáner cambió. Repita la búsqueda.",
    ),
    "scan.cancel": (
        "Numérisation annulée. Les pages déjà ajoutées sont conservées.",
        "Scan cancelled. Pages already added are kept.",
        "Escaneo cancelado. Se conservan las páginas ya añadidas.",
    ),
    "scan.timeout": (
        "Délai dépassé. Vérifiez le scanner et relancez la recherche.",
        "Timed out. Check the scanner and search again.",
        "Tiempo agotado. Compruebe el escáner y repita la búsqueda.",
    ),
    "scan.failed": (
        "Impossible de numériser. Essayez la source par défaut et une résolution inférieure.",
        "Could not scan. Try the default source and a lower resolution.",
        "No se pudo escanear. Pruebe el origen predeterminado y una resolución inferior.",
    ),
    "scan.limit": (
        "Limite atteinte. Créez le PDF ou retirez des pages (25 pages, 32 Mio par image, "
        "200 Mio au total).",
        "Limit reached. Create the PDF or remove pages (25 pages, 32 MiB per image, 200 "
        "MiB total).",
        "Límite alcanzado. Cree el PDF o quite páginas (25 páginas, 32 MiB por imagen, "
        "200 MiB en total).",
    ),
}
SCAN_TRANSLATIONS = {
    locale: {key: text[index] for key, text in _MESSAGES.items()}
    for index, locale in enumerate(("fr", "en", "es"))
}


def scan_text(key: str, locale: str, **kwargs: object) -> str:
    return SCAN_TRANSLATIONS[locale]["scan." + key].format(**kwargs)
