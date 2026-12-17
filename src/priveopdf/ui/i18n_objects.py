"""Page drawing controls in all supported locales."""

_ROWS = {
    "title": ("Modifier les objets du PDF", "Edit PDF objects", "Editar objetos del PDF"),
    "suffix": ("_objets", "_objects", "_objetos"),
    "pick": ("Objet de la page", "Page object", "Objeto de la página"),
    "item": (
        "{n} · {kind} · {w} x {h} pt",
        "{n} · {kind} · {w} x {h} pt",
        "{n} · {kind} · {w} x {h} pt",
    ),
    "image": ("Image", "Image", "Imagen"),
    "group": ("Groupe", "Group", "Grupo"),
    "shape": ("Forme", "Shape", "Forma"),
    "text": ("Texte", "Text", "Texto"),
    "nested": ("Voir dans les groupes", "Show group contents", "Ver dentro de grupos"),
    "nested_help": (
        "Explorez quatre niveaux au maximum. Restez dans le cadre du groupe.",
        "Explore up to four levels of supported groups. Changes must fit inside the group.",
        "Explore hasta cuatro niveles. Los cambios deben caber dentro del grupo.",
    ),
    "inside": ("Niv. {depth} · {item}", "Level {depth} · {item}", "Nivel {depth} · {item}"),
    "resize": ("Redimensionner", "Resize", "Cambiar tamaño"),
    "width": ("Largeur", "Width", "Anchura"),
    "height": ("Hauteur", "Height", "Altura"),
    "linked": ("Garder les proportions", "Keep proportions", "Mantener proporciones"),
    "keys": (
        "Flèches pour déplacer, Maj pour un pas de dix points. Maj+F10 ouvre le menu de l'objet.",
        "Use arrows to move, Shift for ten-point steps. Shift+F10 opens the object menu.",
        "Flechas para mover, Mayús para pasos de diez puntos. Mayús+F10 abre el menú del objeto.",
    ),
    "resize_help": (
        "Tirez le coin inférieur droit ou réglez la taille. X et Y déplacent le cadre en points.",
        "Drag the bottom right corner or set the size. X and Y move the frame in points.",
        "Arrastre la esquina inferior derecha. X e Y mueven el marco en puntos.",
    ),
    "change_size": (
        "Choisissez une taille différente de 100 %.",
        "Choose a size other than 100%.",
        "Elija un tamaño distinto del 100 %.",
    ),
    "move": ("Déplacer", "Move", "Mover"),
    "remove": ("Supprimer cet objet", "Remove this object", "Eliminar este objeto"),
    "replace": ("Remplacer cette image", "Replace this image", "Reemplazar esta imagen"),
    "x": (
        "Décalage horizontal, positif vers la droite",
        "Horizontal offset, positive to the right",
        "Desplazamiento horizontal, positivo hacia la derecha",
    ),
    "y": (
        "Décalage vertical, positif vers le bas",
        "Vertical offset, positive downwards",
        "Desplazamiento vertical, positivo hacia abajo",
    ),
    "move_help": (
        "Glissez l'objet ou son coin. Flèches pour déplacer, clic droit pour les autres actions.",
        "Drag the object or its corner. Use arrows to move or right-click for more actions.",
        "Arrastre el objeto o su esquina. Flechas para mover, clic derecho para más acciones.",
    ),
    "remove_help": (
        "Seule cette occurrence sera retirée. Des données peuvent rester dans le fichier. "
        "Pour les informations sensibles, utilisez Caviarder.",
        "Only this occurrence will be removed. Data can remain in the file. "
        "Use Redact for sensitive information.",
        "Solo se quitará esta aparición. Pueden quedar datos en el archivo. "
        "Para información sensible, use Censurar.",
    ),
    "replace_help": (
        "Choisissez un PNG ou un JPEG. Il sera centré dans le cadre sans déformation. "
        "Les zones transparentes deviennent blanches.",
        "Choose a PNG or JPEG. It will fit the frame without stretching. "
        "Transparent areas become white.",
        "Elija un PNG o JPEG. Se centrará en el marco sin deformarse. "
        "Las zonas transparentes se vuelven blancas.",
    ),
    "review": (
        "Choisissez une modification pour voir sa page avant de créer la copie. "
        "Cette opération ne caviarde pas le PDF.",
        "Select a change to review its page before saving the copy. "
        "This operation does not redact the PDF.",
        "Elija un cambio para revisar su página antes de guardar la copia. "
        "Esta operación no censura el PDF.",
    ),
    "ready": (
        "Aperçu vérifié. Contrôlez le résultat avant de créer la copie. "
        "Cette opération ne caviarde pas le PDF.",
        "Verified preview. Review the result before saving the copy. "
        "This operation does not redact the PDF.",
        "Vista previa verificada. Revise el resultado antes de guardar la copia. "
        "Esta operación no censura el PDF.",
    ),
    "shift": (
        "Indiquez un déplacement ou changez d'action.",
        "Set an offset or choose a different action.",
        "Indique un desplazamiento o elija otra acción.",
    ),
    "empty": (
        "Aucun objet simple sur cette page. Essayez une autre page.",
        "No supported objects on this page. Try another page.",
        "No hay objetos compatibles en esta página. Pruebe otra página.",
    ),
    "keep": ("Ajouter à la liste", "Add to list", "Añadir a la lista"),
    "update": ("Actualiser la modification", "Update change", "Actualizar el cambio"),
    "discard": ("Retirer de la liste", "Remove from list", "Quitar de la lista"),
    "list": ("Modifications ({count})", "Changes ({count})", "Cambios ({count})"),
    "change": (
        "Page {page} · n° {n} · {action}",
        "Page {page} · #{n} · {action}",
        "Página {page} · n.º {n} · {action}",
    ),
    "continue": (
        "Choisissez un autre objet, reprenez une modification ou vérifiez le résultat.",
        "Pick another object, revise a change in the list or preview the result.",
        "Elija otro objeto, revise un cambio en la lista o compruebe el resultado.",
    ),
    "object_limit": (
        "Vous pouvez modifier 64 objets par copie.",
        "You can edit up to 64 objects per copy.",
        "Puede modificar hasta 64 objetos por copia.",
    ),
    "group_conflict": (
        "Pour supprimer ce groupe, retirez d'abord ses modifications internes de la liste.",
        "Remove edits inside this group from the list before removing the group.",
        "Para eliminar este grupo, quite primero sus cambios internos de la lista.",
    ),
    "preview": ("Vérifier et prévisualiser", "Check and preview", "Comprobar y previsualizar"),
    "back": ("Revoir l'original", "Show original", "Ver original"),
    "required": (
        "Vérifiez la modification avant de créer la copie.",
        "Preview the change before saving a copy.",
        "Compruebe el cambio antes de guardar una copia.",
    ),
    "pick_image": (
        "Choisissez une image dans la liste des objets.",
        "Choose an image in the object list.",
        "Elija una imagen en la lista de objetos.",
    ),
    "signed": (
        "Ce PDF est signé. Choisissez un PDF sans signature.",
        "Choose a PDF without a digital signature.",
        "Elija un PDF sin firma digital.",
    ),
    "layout": (
        "Modification impossible à vérifier. Essayez un PDF simple sans protection.",
        "Cannot verify this change. Try a simple, unprotected PDF.",
        "No se pudo verificar el cambio. Pruebe un PDF sencillo sin protección.",
    ),
    "outside": (
        "Gardez l'objet dans la page, son groupe et sa zone de découpe.",
        "Keep the object within the page, its group and its clipping area.",
        "Mantenga el objeto dentro de la página, su grupo y su zona de recorte.",
    ),
    "unchanged_object": (
        "Aucun changement visible vérifiable. Choisissez un autre objet.",
        "No verifiable visible change. Choose another object.",
        "No se detectó un cambio visible verificable. Elija otro objeto.",
    ),
    "limit": (
        "Limite de 500 pages et 500 objets par page. Image de 64 Mo maximum.",
        "Up to 500 pages and 500 objects per page. Images up to 64 MB.",
        "Hasta 500 páginas y 500 objetos por página. Imágenes de hasta 64 MB.",
    ),
    "invalid_image": (
        "Choisissez un PNG ou JPEG valide de 64 Mo maximum.",
        "Choose a valid PNG or JPEG up to 64 MB.",
        "Elija un PNG o JPEG válido de hasta 64 MB.",
    ),
}
OBJECTS = {
    locale: {"objects." + key: row[index] for key, row in _ROWS.items()}
    for index, locale in enumerate(("fr", "en", "es"))
}
