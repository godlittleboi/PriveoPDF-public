"""Labels for the reader and its isolated helpers."""

_LABELS = {
    "package.folder": (
        "Enregistrer le paquet vérifié PriveoPDF {version} dans ce dossier",
        "Save the verified PriveoPDF {version} package to this folder",
        "Guardar el paquete verificado de PriveoPDF {version} en esta carpeta",
    ),
    "package.open": (
        "Ouvrir le paquet PriveoPDF {version} avec le gestionnaire du système ?",
        "Open the PriveoPDF {version} package with the system handler?",
        "¿Abrir el paquete PriveoPDF {version} con el gestor del sistema?",
    ),
    "package.saved": (
        "Le paquet a été enregistré. Ouvrez-le depuis le dossier choisi.",
        "Package saved. Open it from the selected folder.",
        "Paquete guardado. Ábralo desde la carpeta elegida.",
    ),
    "package.failure": (
        "Vérification ou enregistrement impossible. Vérifiez le dossier et le nom du fichier.",
        "Verification or saving failed. Check the folder and file name.",
        "No se pudo verificar o guardar. Compruebe la carpeta y el nombre del archivo.",
    ),
    "association.help": (
        "Lecteur PDF par défaut pour ce compte Linux. Le changement prend effet après "
        "une confirmation séparée.",
        "Default PDF reader for this Linux account. The change takes effect after a "
        "separate confirmation.",
        "Lector PDF predeterminado para esta cuenta Linux. El cambio se aplica tras "
        "una confirmación independiente.",
    ),
    "association.set": (
        "Choisir PriveoPDF DEV",
        "Use PriveoPDF DEV",
        "Elegir PriveoPDF DEV",
    ),
    "association.restore": (
        "Rétablir le lecteur précédent",
        "Restore previous reader",
        "Restablecer el lector anterior",
    ),
    "association.refresh": (
        "Vérifier le lecteur par défaut",
        "Check default reader",
        "Comprobar el lector predeterminado",
    ),
    "association.none": (
        "Aucun choix par défaut",
        "No default",
        "Sin aplicación predeterminada",
    ),
    "association.set_prompt": (
        "Ouvrir les PDF avec PriveoPDF DEV par défaut sur ce compte Linux ?\n\nLecteur "
        "actuel\n{previous}\n\nVous pourrez rétablir ce choix dans les paramètres de la "
        "DEV.",
        "Open PDFs with PriveoPDF DEV by default for this Linux account?\n\nCurrent "
        "reader\n{previous}\n\nYou can restore this choice in DEV settings.",
        "¿Abrir los PDF con PriveoPDF DEV de forma predeterminada en esta cuenta "
        "Linux?\n\nLector actual\n{previous}\n\nPuede restablecer esta elección en los "
        "ajustes de la versión DEV.",
    ),
    "association.restore_prompt": (
        "Rétablir le choix précédent pour les PDF de ce compte Linux ?\n\n{previous}",
        "Restore the previous PDF default for this Linux account?\n\n{previous}",
        "¿Restablecer la opción anterior para los PDF de esta cuenta Linux?\n\n{previous}",
    ),
    "association.query": (
        "Vérification du lecteur PDF…",
        "Checking the PDF reader…",
        "Comprobando el lector PDF…",
    ),
    "association.active": (
        "PriveoPDF DEV est déjà le lecteur par défaut. Aucun choix précédent vérifiable.",
        "PriveoPDF DEV is already the default reader. No verified previous choice is available.",
        "PriveoPDF DEV ya es el lector predeterminado. No hay una elección anterior verificable.",
    ),
    "association.selected": (
        "PriveoPDF DEV est le lecteur PDF par défaut de ce compte Linux.",
        "PriveoPDF DEV is the default PDF reader for this Linux account.",
        "PriveoPDF DEV es el lector PDF predeterminado para esta cuenta Linux.",
    ),
    "association.restored": (
        "Choix précédent rétabli et vérifié.",
        "Previous choice restored and verified.",
        "Opción anterior restablecida y comprobada.",
    ),
    "association.waiting": (
        "Confirmez ou annulez dans la fenêtre séparée de PriveoPDF DEV.",
        "Confirm or cancel in the separate PriveoPDF DEV window.",
        "Confirme o cancele en la ventana independiente de PriveoPDF DEV.",
    ),
    "association.cancel": (
        "Choix inchangé.",
        "Choice unchanged.",
        "Sin cambios.",
    ),
    "association.busy": (
        "Une autre fenêtre vérifie déjà ce réglage. Réessayez ensuite.",
        "Another window is checking this setting. Try again later.",
        "Otra ventana está comprobando este ajuste. Vuelva a intentarlo más tarde.",
    ),
    "association.changed": (
        "Le réglage a changé entre-temps. Vérifiez le lecteur avant de réessayer.",
        "The setting changed. Check the reader before trying again.",
        "El ajuste ha cambiado. Compruebe el lector antes de volver a intentarlo.",
    ),
    "association.rollback": (
        "Le bureau n'a pas confirmé le changement. Le choix précédent a été rétabli.",
        "The desktop did not confirm the change. The previous choice has been restored.",
        "El escritorio no confirmó el cambio. Se ha restablecido la opción anterior.",
    ),
    "association.missing": (
        "Raccourci DEV absent ou différent. Vérifiez le lanceur Linux de cette installation.",
        "The DEV shortcut is missing or different. Check this installation's Linux launcher.",
        "Falta el acceso directo DEV o es diferente. Compruebe el lanzador Linux de "
        "esta instalación.",
    ),
    "association.failed": (
        "Vérification impossible. Contrôlez le lecteur PDF par défaut dans les "
        "paramètres de Linux.",
        "Unable to verify. Check the default PDF reader in Linux settings.",
        "No se pudo verificar. Compruebe el lector PDF predeterminado en los ajustes de Linux.",
    ),
    "reader.links": ("Liens de la page", "Page links", "Enlaces de la página"),
    "reader.mail": (
        "Préparer un courriel avec ce PDF…",
        "Draft an email with this PDF…",
        "Preparar un correo con este PDF…",
    ),
    "reader.web": ("Lien externe", "External link", "Enlace externo"),
    "reader.web_warning": (
        "Le navigateur recevra cette adresse complète, qui peut vous identifier. Vérifiez le "
        "domaine et le reste de l'adresse avant de confirmer. Aucune page du PDF ne sera "
        "jointe.",
        "Your browser will receive the entire address, which might identify you. Check the "
        "domain and full address before confirming. No PDF page will be attached.",
        "El navegador recibirá la dirección completa, que podría identificarle. Compruebe el "
        "dominio y toda la dirección antes de confirmar. No se adjuntarán páginas del PDF.",
    ),
    "reader.mail_warning": (
        "Une copie exacte nommée document.pdf, avec ses données privées, sera proposée à "
        "votre messagerie, sans adresse ni envoi automatique. Si document.pdf n'apparaît pas "
        "dans les pièces jointes, ajoutez le PDF à la main. Votre messagerie peut "
        "synchroniser ses brouillons.",
        "An exact copy named document.pdf, including private data, will be offered to your "
        "email app, with no recipient or automatic sending. If document.pdf is not among the "
        "attachments, add the PDF yourself. Your email app may sync drafts.",
        "Se ofrecerá a su aplicación de correo una copia exacta llamada document.pdf, con "
        "datos privados incluidos, sin destinatario ni envío automático. Si document.pdf no "
        "aparece entre los adjuntos, añada el PDF manualmente. La aplicación de correo puede "
        "sincronizar los borradores.",
    ),
    "reader.web_question": (
        "Ouvrir cette adresse dans le navigateur ?",
        "Open this address in your browser?",
        "¿Abrir esta dirección en el navegador?",
    ),
    "reader.mail_question": (
        "Confier une copie de ce PDF à votre messagerie ?",
        "Hand a copy of this PDF to your email app?",
        "¿Entregar una copia de este PDF a su aplicación de correo?",
    ),
    "reader.web_allow": ("Ouvrir le lien", "Open link", "Abrir enlace"),
    "reader.mail_allow": ("Préparer le brouillon", "Prepare draft", "Preparar borrador"),
    "reader.abort": ("Annuler", "Cancel", "Cancelar"),
    "reader.prepare": ("Demander confirmation", "Request confirmation", "Solicitar confirmación"),
    "reader.unsupported": (
        "Le service du bureau est indisponible. Utilisez le lanceur Linux avec le portail du "
        "bureau.",
        "Desktop service unavailable. Use the Linux launcher with a desktop portal.",
        "Servicio de escritorio no disponible. Utilice el lanzador Linux con el portal del "
        "escritorio.",
    ),
    "reader.limit": (
        "Choisissez un PDF de 25 Mio maximum, sans caractère de contrôle dans le nom.",
        "Choose a PDF up to 25 MiB with no control characters in the name.",
        "Elija un PDF de hasta 25 MiB sin caracteres de control en el nombre.",
    ),
    "reader.stale": (
        "Impossible de vérifier le fichier. Rouvrez le PDF.",
        "Unable to verify this file. Reopen the PDF.",
        "No se ha podido verificar el archivo. Vuelva a abrir el PDF.",
    ),
    "reader.preparing": (
        "Vérification de la copie…",
        "Verifying the copy…",
        "Verificando la copia…",
    ),
    "reader.waiting": (
        "Confirmez dans la fenêtre séparée de PriveoPDF, puis suivez les indications du bureau.",
        "Confirm in the separate PriveoPDF window, then follow the desktop prompts.",
        "Confirme en la ventana independiente de PriveoPDF y siga las indicaciones del escritorio.",
    ),
    "reader.ok": (
        "Demande acceptée par le bureau.",
        "Desktop request accepted.",
        "El escritorio ha aceptado la solicitud.",
    ),
    "reader.mail_ok": (
        "Demande acceptée. Si document.pdf n'apparaît pas dans les pièces jointes du "
        "brouillon, ajoutez le PDF à la main. Gardez PriveoPDF ouvert jusqu'à l'envoi.",
        "Request accepted. If document.pdf is not among the draft's attachments, add the PDF "
        "yourself. Keep PriveoPDF open until the message is sent.",
        "Solicitud aceptada. Si document.pdf no aparece entre los adjuntos del borrador, "
        "añada el PDF manualmente. Mantenga PriveoPDF abierto hasta enviar el mensaje.",
    ),
    "reader.failed": (
        "Demande refusée. Vérifiez les applications par défaut et le portail du bureau.",
        "Request failed. Check your default apps and desktop portal.",
        "Solicitud rechazada. Compruebe las aplicaciones predeterminadas y el portal del "
        "escritorio.",
    ),
    "reader.cancel": ("Demande annulée.", "Request cancelled.", "Solicitud cancelada."),
    "reader.unknown": (
        "Résultat inconnu. Vérifiez le navigateur ou la messagerie avant de réessayer.",
        "Outcome unknown. Check your browser or email app before retrying.",
        "Resultado desconocido. Compruebe el navegador o el correo antes de intentarlo de nuevo.",
    ),
    "reader.sidebar": (
        "Navigation et documents ouverts",
        "Navigation and open documents",
        "Navegación y documentos abiertos",
    ),
    "reader.toolbar": ("Barre d'outils", "Toolbar", "Barra de herramientas"),
    "reader.spread": (
        "Deux pages côte à côte",
        "Two pages side by side",
        "Dos páginas en paralelo",
    ),
    "reader.rotate": (
        "Pivoter la vue à droite",
        "Rotate view clockwise",
        "Girar la vista a la derecha",
    ),
    "reader.angle": (
        "Rotation de la vue à {angle}°",
        "View rotated to {angle}°",
        "Vista girada a {angle}°",
    ),
    "reader.page_text": ("Texte de la page", "Page text", "Texto de la página"),
    "reader.text_result": (
        "Résultat {count}, page {page}",
        "Match {count}, page {page}",
        "Resultado {count}, página {page}",
    ),
    "reader.matches": ("Liste des résultats", "List of matches", "Lista de resultados"),
    "reader.no_text": (
        "Aucun texte lisible sur cette page. Essayez la reconnaissance de texte.",
        "No readable text on this page. Try text recognition.",
        "No hay texto legible en esta página. Pruebe el reconocimiento de texto.",
    ),
    "reader.outline": (
        "Signets enregistrés dans le PDF",
        "Bookmarks saved in this PDF",
        "Marcadores guardados en el PDF",
    ),
    "reader.empty": (
        "Aucun élément disponible pour cette vue.",
        "No items available here.",
        "No hay elementos disponibles en esta vista.",
    ),
    "reader.read_error": (
        "Impossible de lire ces informations.",
        "Could not read this information.",
        "No se ha podido leer la información.",
    ),
    "reader.activate": ("Atteindre la sélection", "Go to selection", "Ir a la selección"),
    "reader.bookmark_save": (
        "Créer une copie avec signets",
        "Save copy with bookmarks",
        "Guardar copia con marcadores",
    ),
    "reader.bookmark_help": (
        "Ajoutez vos signets ({count}) à la fin du sommaire de la copie. Le document conserve "
        "ses données privées. Les PDF signés ou chiffrés sont refusés.",
        "Add your bookmarks ({count}) to the end of the copy's outline. Private data stays in "
        "the document. Signed or encrypted PDFs are not supported.",
        "Añada sus marcadores ({count}) al final del índice de la copia. Se conservan los "
        "datos privados. No se admiten PDF firmados o cifrados.",
    ),
    "copy_pdf.error.copy_bookmarks_failed": (
        "Impossible d'ajouter les signets. Vérifiez que le PDF est intact, non signé et non "
        "chiffré, avec un sommaire simple.",
        "Cannot add bookmarks. Check that the PDF is intact, unsigned and unencrypted, with a "
        "simple outline.",
        "No se pueden añadir los marcadores. Compruebe que el PDF esté intacto, sin firma ni "
        "cifrado y con un índice sencillo.",
    ),
}

READER = {
    locale: {key: texts[i] for key, texts in _LABELS.items()}
    for i, locale in enumerate(("fr", "en", "es"))
}
