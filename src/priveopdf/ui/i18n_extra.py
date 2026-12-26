"""Labels shared by the local actions and batch queue."""

_ROWS = {
    "tool_actions": ("Actions", "Actions", "Acciones"),
    "open_input": ("Choisir un fichier", "Choose a file", "Elegir archivo"),
    "tool_ready": (
        "Ctrl+Entrée pour lancer",
        "Press Ctrl+Enter to start",
        "Ctrl+Intro para iniciar",
    ),
    "preview_key": ("Ctrl+Maj+P", "Ctrl+Shift+P", "Ctrl+Mayús+P"),
    "destination_key": ("Ctrl+Maj+S", "Ctrl+Shift+S", "Ctrl+Mayús+S"),
    "run_key": ("Ctrl+Entrée", "Ctrl+Enter", "Ctrl+Intro"),
    "preview": ("Aperçu", "Preview", "Vista previa"),
    "preview_both": ("Avant / Après", "Before / After", "Antes / Después"),
    "preview_source": ("Original", "Original", "Original"),
    "preview_result": ("Résultat", "Result", "Resultado"),
    "preview_sync": ("Lier les pages", "Link pages", "Vincular páginas"),
    "preview_previous_file": ("Fichier précédent", "Previous file", "Archivo anterior"),
    "preview_next_file": ("Fichier suivant", "Next file", "Archivo siguiente"),
    "preview_images": ("Images créées", "Images created", "Imágenes creadas"),
    "preview_help": (
        "Voir les PDF et les images exportées sans changer de document",
        "View PDFs and exported images without switching documents",
        "Ver los PDF y las imágenes exportadas sin cambiar de documento",
    ),
    "preview_unavailable": (
        "Disponible avec un PDF en entrée ou en sortie",
        "Available for a PDF input or output",
        "Disponible para archivos PDF de entrada o salida",
    ),
    "preview_changed": (
        "Fichier absent ou modifié. Choisissez-le à nouveau.",
        "File missing or changed. Choose it again.",
        "Falta el archivo o se ha modificado. Vuelve a elegirlo.",
    ),
    "preview_ready": (
        "PDF créé",
        "PDF created",
        "PDF creado",
    ),
    "more": (
        ("Plus"),
        ("More"),
        ("Más"),
    ),
    "package_download": (
        "Télécharger le paquet signé",
        "Download the signed package",
        "Descargar el paquete firmado",
    ),
    "package_no_channel": (
        "Requiert une version stable isolée sous Linux et un canal de mise à jour signé.",
        "Requires a configured signed channel and Linux isolation on a stable version.",
        "Requiere un canal firmado configurado y aislamiento en Linux en una versión estable.",
    ),
    "package_requires_checks": (
        "Activez les vérifications automatiques pour autoriser aussi le téléchargement.",
        "Enable automatic checks before allowing downloads.",
        "Active las comprobaciones automáticas antes de permitir las descargas.",
    ),
    "package_dev": (
        "Si vous activez cette option, le paquet sera téléchargé en arrière-plan. À la fermeture, "
        "choisissez le dossier de destination et confirmez l'enregistrement. Aucune installation.",
        "If enabled, updates download in the background. On exit, choose a folder and confirm "
        "saving the package. Nothing is installed.",
        "Si se activa, las actualizaciones se descargarán en segundo plano. Al cerrar, "
        "elija una carpeta y confirme el guardado. No se instalará nada.",
    ),
    "package_install": (
        "Si vous activez cette option, le paquet sera téléchargé en arrière-plan. À la fermeture, "
        "le gestionnaire de paquets ne s'ouvrira qu'après votre confirmation.",
        "If enabled, updates download in the background. On exit, the package manager "
        "opens only after you confirm.",
        "Si se activa, las actualizaciones se descargarán en segundo plano. Al cerrar, "
        "el gestor de paquetes solo se abrirá tras su confirmación.",
    ),
    "package_failed": (
        "Le téléchargement ou la vérification du paquet a échoué. Réessayez au prochain lancement.",
        "Package download or verification failed. Try again at the next launch.",
        "Error al descargar o verificar el paquete. Vuelva a intentarlo en el próximo inicio.",
    ),
    "queue": (
        ("Traitement par lot"),
        ("Batch processing"),
        ("Procesamiento por lotes"),
    ),
    "privacy": (
        ("Confidentialité et pièces jointes"),
        ("Privacy and attachments"),
        ("Privacidad y adjuntos"),
    ),
    "ai": (
        ("Résumé et traduction hors ligne"),
        ("Offline summary and translation"),
        ("Resumen y traducción sin conexión"),
    ),
    "security": (
        ("Chiffrer par certificat"),
        ("Certificate encryption"),
        ("Cifrado con certificado"),
    ),
    "proof_intro": (
        "Le contrôle simple vérifie la signature et son empreinte. Pour examiner la chaîne, "
        "les révocations et un horodatage intégré, choisissez les preuves locales.",
        "The basic check verifies the signature and fingerprint. To inspect the chain, "
        "revocation and an embedded timestamp, select local evidence.",
        "La comprobación básica verifica la firma y la huella. Elija pruebas locales para "
        "revisar la cadena, la revocación y el sello de tiempo.",
    ),
    "proof_open": (
        "Vérifier avec des preuves locales…",
        "Verify with local evidence…",
        "Verificar con pruebas locales…",
    ),
    "proof_help": (
        "Choisissez une racine de confiance obtenue indépendamment. Certificats publics "
        "uniquement. Ajoutez les intermédiaires et les preuves de révocation des deux "
        "chaînes. Sans racine TSA distincte, la même racine sert aux deux contrôles.",
        "Choose a root you trust independently. Public certificates only. Include "
        "intermediates and revocation evidence for both chains. Without a separate TSA root, "
        "both checks use the same root.",
        "Elija una raíz de confianza obtenida por otro canal. Solo certificados públicos. "
        "Añada los intermedios y las pruebas de revocación de ambas cadenas. Si no indica "
        "otra raíz TSA, se usa la misma para ambas.",
    ),
    "proof_limits": (
        "Évaluation à la date du PC, sans réseau. Un résultat manquant ou incertain reste à "
        "vérifier. Une correspondance de certificat ne prouve pas une identité civile.",
        "Checked at the computer's current time, offline. Missing or uncertain results "
        "require review. A matching certificate cannot establish a person's legal identity.",
        "Verificación sin conexión a la hora del equipo. Revise todo resultado ausente o "
        "incierto. La coincidencia de certificados no acredita la identidad civil.",
    ),
    "proof_root": (
        "Racine du signataire",
        "Signer root CA",
        "Raíz del firmante",
    ),
    "proof_identity": (
        "Certificat attendu",
        "Expected certificate",
        "Certificado esperado",
    ),
    "proof_tsa": (
        "Racine d'horodatage (TSA)",
        "Timestamp root CA (TSA)",
        "Raíz de sellado de tiempo (TSA)",
    ),
    "proof_support": (
        "Intermédiaires, CRL ou OCSP",
        "Intermediates, CRL or OCSP",
        "Intermedios, CRL u OCSP",
    ),
    "proof_required": (
        "Requis · X.509 public",
        "Required · public X.509",
        "Obligatorio · X.509 público",
    ),
    "proof_optional": (
        "Facultatif",
        "Optional",
        "Opcional",
    ),
    "proof_reset": (
        "Réinitialiser",
        "Reset",
        "Restablecer",
    ),
    "proof_verify": (
        "Vérifier les preuves",
        "Check evidence",
        "Verificar pruebas",
    ),
    "proof_intact": (
        "Signature intacte sur tout le fichier.",
        "Signature intact across the entire file.",
        "Firma íntegra en todo el archivo.",
    ),
    "proof_identity_absent": (
        "Signataire · aucun certificat ou empreinte de référence",
        "Signer · no reference certificate or fingerprint",
        "Firmante · sin certificado ni huella de referencia",
    ),
    "proof_identity_match": (
        "Signataire · le certificat correspond à la référence",
        "Signer · certificate matches the reference",
        "Firmante · el certificado coincide con la referencia",
    ),
    "proof_identity_mismatch": (
        "Attention · le certificat diffère de la référence",
        "Warning · certificate does not match the reference",
        "Atención · el certificado no coincide con la referencia",
    ),
    "proof_chain_verified": (
        "Chaîne · chemin établi vers la racine choisie",
        "Chain · path to selected root established",
        "Cadena · ruta hasta la raíz elegida verificada",
    ),
    "proof_chain_unverified": (
        "Chaîne · chemin non vérifié, contrôlez la racine et les intermédiaires",
        "Chain · path unverified, check root and intermediates",
        "Cadena · ruta sin verificar, revise la raíz y los intermedios",
    ),
    "proof_revocation_absent": (
        "Révocation · aucune preuve fournie",
        "Revocation · no evidence provided",
        "Revocación · no se aportaron pruebas",
    ),
    "proof_revocation_current": (
        "Révocation · aucune révocation selon les preuves valides fournies",
        "Revocation · none reported by the valid evidence supplied",
        "Revocación · ninguna según las pruebas válidas aportadas",
    ),
    "proof_revocation_revoked": (
        "Attention · certificat révoqué dans la chaîne du signataire",
        "Warning · revoked certificate in the signer chain",
        "Atención · certificado revocado en la cadena del firmante",
    ),
    "proof_revocation_unknown": (
        "Révocation · indéterminée, vérifiez chaque CRL ou réponse OCSP",
        "Revocation · undetermined, check every CRL or OCSP response",
        "Revocación · indeterminada, revise cada CRL o respuesta OCSP",
    ),
    "proof_timestamp_absent": (
        "Horodatage de la signature · absent",
        "Signature timestamp · absent",
        "Sello de tiempo de la firma · ausente",
    ),
    "proof_timestamp_incomplete": (
        "Horodatage · présent, aucune preuve de révocation TSA fournie",
        "Timestamp · present, no TSA revocation evidence supplied",
        "Sello de tiempo · presente, sin pruebas de revocación TSA",
    ),
    "proof_timestamp_verified": (
        "Horodatage · jeton et chaîne TSA vérifiés",
        "Timestamp · token and TSA chain verified",
        "Sello de tiempo · token y cadena TSA verificados",
    ),
    "proof_timestamp_unverified": (
        "Horodatage · non vérifié, contrôlez le jeton et les preuves TSA",
        "Timestamp · unverified, check token and TSA evidence",
        "Sello de tiempo · sin verificar, revise el token y las pruebas TSA",
    ),
    "proof_sha_signer": (
        "SHA-256 du signataire",
        "Signer SHA-256",
        "SHA-256 del firmante",
    ),
    "proof_sha_root": (
        "SHA-256 de la racine du signataire",
        "Signer root SHA-256",
        "SHA-256 de la raíz del firmante",
    ),
    "proof_invalid": (
        "Choisissez au plus huit fichiers locaux de 2 Mio chacun.",
        "Choose up to eight local files, maximum 2 MiB each.",
        "Elija hasta ocho archivos locales de 2 MiB cada uno.",
    ),
    "proof": (
        "Vérifiez les preuves. Il faut une racine publique autosignée en cours de validité et "
        "un certificat par fichier.",
        "Check the evidence. A current self-signed public root is required. Use one "
        "certificate per file.",
        "Revise las pruebas. Se requiere una raíz pública autofirmada vigente. Use un "
        "certificado por archivo.",
    ),
    "conflict_proof": (
        "Choisissez une CRL par autorité ou une réponse OCSP par certificat, sans les mélanger.",
        "Select one CRL per authority or one OCSP response per certificate. Do not mix them.",
        "Elija una CRL por autoridad o una respuesta OCSP por certificado, sin mezclarlas.",
    ),
    "stale_proof": (
        "Date de CRL ou OCSP invalide. Fournissez des preuves à jour.",
        "Invalid CRL or OCSP date. Provide current evidence.",
        "Fecha de CRL u OCSP no válida. Aporte pruebas actuales.",
    ),
    "integrity": (
        "Une seule signature intacte sur tout le fichier et un certificat en cours de "
        "validité sont requis.",
        "Requires one intact signature covering the entire file and a currently valid certificate.",
        "Se requiere una sola firma íntegra sobre todo el archivo y un certificado vigente.",
    ),
    "audit": (
        ("Analyser ce PDF"),
        ("Inspect this PDF"),
        ("Analizar este PDF"),
    ),
    "inspect": (
        "Examinez les pages et données signalées. Un calque OCR ou un texte blanc sur fond "
        "sombre peut être utile. Du contenu recouvert peut passer inaperçu.",
        "Review flagged pages and data. OCR and white text on dark backgrounds may be useful. "
        "Covered content can go undetected.",
        "Revise las páginas y los datos marcados. El OCR y el texto blanco sobre fondo oscuro "
        "pueden ser útiles. El contenido tapado puede pasar inadvertido.",
    ),
    "report": (
        "Pages · {pages}     Blocs XMP · {xmp}     Pièces jointes · {files}\n"
        "Texte invisible ou transparent · {hidden}",
        "Pages · {pages}     XMP blocks · {xmp}     Attachments · {files}\n"
        "Invisible or transparent text · {hidden}",
        "Páginas · {pages}     Bloques XMP · {xmp}     Adjuntos · {files}\n"
        "Texto invisible o transparente · {hidden}",
    ),
    "review_pages": ("Pages à examiner", "Pages to review", "Páginas que revisar"),
    "review_document": (
        "À examiner dans le document",
        "Document items to review",
        "Datos del documento que revisar",
    ),
    "hidden": (
        "Texte invisible ou transparent",
        "Invisible or transparent text",
        "Texto invisible o transparente",
    ),
    "covered": (
        "Texte sous un rectangle ?",
        "Text under a rectangle?",
        "¿Texto bajo un rectángulo?",
    ),
    "review_cover": (
        "On peut parfois copier ce texte. Pour le retirer, utilisez « Caviarder un PDF ».",
        "Text may still be copied. Check the area and use Redact PDF if needed.",
        "El texto puede seguir copiándose. Revise la zona y use Censurar PDF si es necesario.",
    ),
    "clipped": (
        "Texte potentiellement masqué par une découpe",
        "Text possibly hidden by clipping",
        "Texto posiblemente oculto por un recorte",
    ),
    "review_remaining": (
        "Relisez les pages signalées dans la copie. Le nettoyage peut conserver du contenu masqué.",
        "Review the flagged pages in the copy. Cleaning can leave hidden content behind.",
        "Revise las páginas indicadas en la copia. La limpieza puede conservar contenido oculto.",
    ),
    "review_content": (
        "Vérifiez ces pages. Le nettoyage conserve leur contenu, même invisible.",
        "Review these pages. Cleaning keeps page content, including invisible text.",
        "Revise estas páginas. La limpieza conserva su contenido, incluso el texto invisible.",
    ),
    "clean_photos": (
        "Nettoyer en profondeur retire les données photo reconnues sans recomprimer les images.",
        "Deep clean removes recognised photo metadata without recompressing the images.",
        "La limpieza profunda quita los datos de la foto sin recomprimir la imagen.",
    ),
    "clean_note": (
        "Après le nettoyage en profondeur, vérifiez ce qui reste visible.",
        "After deep cleaning, check what remains visible.",
        "Tras la limpieza profunda, compruebe qué queda visible.",
    ),
    "hidden_note": (
        "Annotation masquée ou hors cadre",
        "Hidden or off-page annotation",
        "Anotación oculta o fuera de página",
    ),
    "pending_redaction": (
        "Caviardage en attente",
        "Unapplied redaction",
        "Censura pendiente de aplicar",
    ),
    "thumbnail": ("Miniature intégrée", "Embedded thumbnail", "Miniatura incrustada"),
    "layer": ("Contenu sur calque", "Layered content", "Contenido en capas"),
    "tiny": ("Taille de texte très réduite", "Very small text", "Texto muy pequeño"),
    "faint": (
        "Texte très clair ou peu opaque",
        "Very light or faint text",
        "Texto muy claro o tenue",
    ),
    "outside_text": (
        "Début de ligne hors cadre",
        "Text line starts outside the page",
        "Inicio de línea fuera del marco",
    ),
    "cropped": ("Marges rognées", "Cropped margins", "Márgenes recortados"),
    "alternate": (
        "Texte alternatif ou de remplacement",
        "Alternate or replacement text",
        "Texto alternativo o de sustitución",
    ),
    "external_action": (
        "Actions interactives ou scripts",
        "Interactive actions or scripts",
        "Acciones interactivas o scripts",
    ),
    "replacement": ("Textes alternatifs", "Alternate text", "Textos alternativos"),
    "ocg": ("Calques optionnels", "Optional layers", "Capas opcionales"),
    "embedded": (
        "Fichiers intégrés, même hors liste",
        "Embedded files, including unlisted ones",
        "Archivos incrustados, incluso fuera de la lista",
    ),
    "field_data": ("Données de formulaire", "Form data", "Datos de formularios"),
    "app_private": (
        "Données privées de logiciels",
        "Application-specific data",
        "Datos privados de aplicaciones",
    ),
    "revisions": (
        "Révisions antérieures possibles",
        "Possible previous revisions",
        "Posibles revisiones anteriores",
    ),
    "doc_info": (
        "Propriétés classiques du PDF",
        "Standard PDF properties",
        "Propiedades clásicas del PDF",
    ),
    "unchanged": (
        ("Original conservé. Résultat de la copie"),
        ("Original preserved. Report for the copy"),
        ("Original conservado. Resultado de la copia"),
    ),
    "remove": (
        (
            "Cochez les pièces jointes à retirer de la copie. Les fichiers associés "
            "protégés restent dans le PDF."
        ),
        (
            "Check the attachments to remove from the copy. Protected associated files "
            "stay in the PDF."
        ),
        (
            "Marque los archivos que se deben quitar de la copia. Los adjuntos vinculados"
            " protegidos se conservan en el PDF."
        ),
    ),
    "attach": (
        "Joindre un fichier · 2 Mio max.",
        "Attach a file · max 2 MiB",
        "Adjuntar archivo · máx. 2 MiB",
    ),
    "detach": ("Retirer l'ajout", "Discard addition", "Quitar el añadido"),
    "extract_file": ("Extraire sous .bin", "Extract as .bin", "Extraer como .bin"),
    "extract_note": (
        "Fichier potentiellement dangereux. Extraction sans ouverture, jusqu'à 16 Mio. Continuer ?",
        "An attachment can be unsafe. Extract up to 16 MiB without opening it?",
        "Un adjunto puede ser peligroso. ¿Extraer hasta 16 MiB sin abrirlo?",
    ),
    "save_with": ("Copier avec la pièce jointe", "Save with attachment", "Guardar con adjunto"),
    "metadata": (
        ("Retirer les métadonnées XMP, y compris celles des images"),
        ("Remove XMP metadata, including image metadata streams"),
        ("Quitar metadatos XMP, incluidos los flujos de las imágenes"),
    ),
    "warning": (
        (
            "Supprimer le XMP peut invalider une archive ou une facture. Les propriétés "
            "classiques, le texte invisible et les autres contenus restent en place. "
            "Créer cette copie ?"
        ),
        (
            "Removing XMP may invalidate an archive or an invoice. Standard properties, "
            "invisible text and other content remain. Create this copy?"
        ),
        (
            "Eliminar XMP puede invalidar un archivo o una factura. Se conservan las "
            "propiedades clásicas, el texto invisible y el resto del contenido. ¿Crear la"
            " copia?"
        ),
    ),
    "clean": (
        ("Créer la copie nettoyée"),
        ("Save cleaned copy"),
        ("Crear la copia limpia"),
    ),
    "linked": (
        ("Cette pièce jointe est liée à un autre élément. Elle est conservée."),
        ("This attachment is referenced elsewhere and must be kept."),
        ("Este adjunto está vinculado a otro elemento y se conservará."),
    ),
    "none": (
        ("Aucun élément détecté"),
        ("None detected"),
        ("No se detectó ninguno"),
    ),
    "select": (
        ("Sélectionnez un PDF."),
        ("Select a PDF."),
        ("Seleccione un PDF."),
    ),
    "source": (
        ("PDF non lisible ou non pris en charge."),
        ("Unreadable or unsupported PDF."),
        ("PDF ilegible o incompatible."),
    ),
    "too_large": (
        ("Ce fichier dépasse 128 Mio, le maximum pour cette action."),
        ("This file is over 128 MiB, the maximum for this action."),
        ("Este archivo supera los 128 MiB, el máximo para esta acción."),
    ),
    "batch_too_large": (
        "« {name} » dépasse 128 Mio, le maximum du lot. Traitez-le seul, avec l'outil voulu.",
        "“{name}” is over 128 MiB, the batch maximum. Process it alone, with the tool you need.",
        "«{name}» supera los 128 MiB, el máximo del lote. Trátelo solo, con la herramienta que "
        "necesite.",
    ),
    "batch_over_limit": (
        "« {name} » dépasse 128 Mio, le maximum du lot.",
        "“{name}” is over 128 MiB, the batch maximum.",
        "«{name}» supera los 128 MiB, el máximo del lote.",
    ),
    "changed": (
        ("Le fichier a changé. Sélectionnez-le à nouveau."),
        ("File changed. Select it again."),
        ("El archivo ha cambiado. Vuelva a seleccionarlo."),
    ),
    "failed": (
        ("Échec du traitement. Vérifiez les fichiers, les droits et la destination."),
        ("Processing failed. Check files, permissions and output location."),
        ("Error de procesamiento. Compruebe los archivos, los permisos y el destino."),
    ),
    "signed": (
        "Ce PDF porte une signature numérique que l'opération supprimerait. Aucun fichier créé.",
        "This PDF has a digital signature that would be lost. No file created.",
        "Este PDF lleva una firma digital que se perdería. No se creó ningún archivo.",
    ),
    "isolation": (
        ("Relancez la DEV avec son raccourci sécurisé."),
        ("Restart the DEV build with its isolated launcher."),
        ("Vuelva a iniciar la versión DEV con su lanzador aislado."),
    ),
    "limit": (
        ("La sélection dépasse les limites de traitement."),
        ("The selection exceeds processing limits."),
        ("La selección supera los límites de procesamiento."),
    ),
    "cancel": (
        ("Traitement annulé."),
        ("Processing cancelled."),
        ("Proceso cancelado."),
    ),
    "timeout": (
        ("Délai dépassé. Réduisez la sélection."),
        ("Timed out. Reduce your selection."),
        ("Tiempo agotado. Reduzca la selección."),
    ),
    "done": (
        ("Copie enregistrée"),
        ("Copy saved"),
        ("Copia guardada"),
    ),
    "ready": (
        ("Vérification terminée"),
        ("Check complete"),
        ("Comprobación terminada"),
    ),
    "result": (
        ("Résultat"),
        ("Result"),
        ("Resultado"),
    ),
    "translate": (
        ("Traduire"),
        ("Translate"),
        ("Traducir"),
    ),
    "summarize": (
        ("Résumer"),
        ("Summarise"),
        ("Resumir"),
    ),
    "local": (
        "Qwen sur ce PC · Jusqu'à 2 000 pages et 1 Mo de texte, même invisible. "
        "Les longs documents prennent du temps. Vérifiez les traductions et les résumés.",
        "Qwen on this computer · Up to 2,000 pages and 1 MB of text, including hidden "
        "text. Long documents can take time. Check translations and summaries.",
        "Qwen en este equipo · Hasta 2000 páginas y 1 MB de texto, incluido el oculto. "
        "Los documentos largos pueden tardar. Revise las traducciones y los resúmenes.",
    ),
    "glossary_title": ("Glossaire", "Glossary", "Glosario"),
    "glossary": (
        "invoice=facture, Qwen",
        "facture=invoice, Qwen",
        "invoice=factura, Qwen",
    ),
    "glossary_help": (
        "Séparez les termes par des virgules. Indiquez terme=traduction ou un nom à préserver. "
        "Le glossaire reste en mémoire pour ce document.",
        "Separate entries with commas. Enter term=translation or a name to keep. "
        "The glossary stays in memory for this document.",
        "Separe las entradas con comas. Escriba término=traducción o un nombre que conservar. "
        "El glosario queda en memoria para este documento.",
    ),
    "glossary_error": (
        "Vérifiez le glossaire. Jusqu'à 16 termes distincts, 384 octets UTF-8 en tout. "
        "Exemple · invoice=facture, Qwen",
        "Check the glossary. Up to 16 unique entries, 384 UTF-8 bytes in total. "
        "Example · facture=invoice, Qwen",
        "Revise el glosario. Hasta 16 entradas distintas y 384 bytes UTF-8 en total. "
        "Ejemplo · invoice=factura, Qwen",
    ),
    "next_issue": ("Alerte suivante", "Next warning", "Siguiente aviso"),
    "check_references": (
        "Vérifiez les codes de référence.",
        "Check the reference codes.",
        "Compruebe los códigos de referencia.",
    ),
    "check_terms": (
        "Vérifiez les termes du glossaire.",
        "Check the glossary terms.",
        "Compruebe los términos del glosario.",
    ),
    "refine": (
        "Relecture grammaticale (plus lent)",
        "Second local grammar pass (slower)",
        "Revisión gramatical (más lenta)",
    ),
    "compare_parts": (
        "Choisissez un passage pour le comparer au texte extrait.",
        "Choose a section to compare it with the extracted text.",
        "Elija una sección para compararla con el texto extraído.",
    ),
    "full_result": ("Résultat complet", "Full result", "Resultado completo"),
    "original": ("Texte extrait", "Extracted text", "Texto extraído"),
    "part": (
        "Passage {number} · p. {pages}",
        "Section {number} · p. {pages}",
        "Sección {number} · p. {pages}",
    ),
    "flagged": (
        "Passages à vérifier (!) · {count}. Sélectionnez-les pour voir les écarts possibles.",
        "Sections to review (!) · {count}. Select them to see possible discrepancies.",
        "Secciones que revisar (!) · {count}. Selecciónelas para ver posibles discrepancias.",
    ),
    "original_result": (
        "À gauche, texte extrait. À droite, résultat.",
        "Extracted text on the left. Result on the right.",
        "Texto extraído a la izquierda. Resultado a la derecha.",
    ),
    "check_numbers": (
        "Vérifiez les chiffres, les dates et les devises.",
        "Check numbers, dates and currencies.",
        "Compruebe las cifras, las fechas y las divisas.",
    ),
    "check_short": (
        "Traduction très courte. Vérifiez les omissions.",
        "Very short translation. Check for omissions.",
        "Traducción muy breve. Compruebe si hay omisiones.",
    ),
    "check_same": (
        "Le texte semble inchangé.",
        "The text appears unchanged.",
        "El texto parece no haber cambiado.",
    ),
    "processing": (
        "Passages traités sur ce PC",
        "Sections processed locally",
        "Secciones procesadas aquí",
    ),
    "model": (
        ("Le modèle local ou son moteur est indisponible. Aucune requête en ligne."),
        ("The local model or runtime is unavailable. No online request was made."),
        ("El modelo local o su motor no está disponible. No se hizo ninguna consulta en línea."),
    ),
    "empty": (
        ("Aucun texte sélectionnable. Passez d'abord par la reconnaissance de texte."),
        ("No selectable text. Run OCR first."),
        ("Sin texto seleccionable. Aplique primero el OCR."),
    ),
    "long": (
        ("Trop de texte pour une demande. Sélectionnez moins de pages."),
        ("Too much text. Select fewer pages."),
        ("Demasiado texto. Seleccione menos páginas."),
    ),
    "partial": (
        ("La réponse serait incomplète. Réduisez la sélection."),
        ("Incomplete response. Select less text."),
        ("Respuesta incompleta. Reduzca la selección."),
    ),
    "pages": (
        ("Vérifiez la plage de pages. Le PDF peut contenir jusqu'à 2 000 pages."),
        ("Check page range. Up to 2,000 pages per PDF."),
        ("Compruebe el intervalo. Hasta 2000 páginas por PDF."),
    ),
    "first": (
        ("De la page "),
        ("From page "),
        ("Desde la página "),
    ),
    "last": (
        ("À la page "),
        ("To page "),
        ("Hasta la página "),
    ),
    "end": (
        ("Dernière page"),
        ("Last page"),
        ("Última página"),
    ),
    "language": (
        ("Langue du résultat"),
        ("Output language"),
        ("Idioma del resultado"),
    ),
    "save": (
        ("Tout enregistrer…"),
        ("Save full result…"),
        ("Guardar todo…"),
    ),
    "parts": (
        ("Parties traitées séparément · {count}. Vérifiez le résultat."),
        ("{count} parts processed separately. Review the result."),
        ("{count} partes procesadas por separado. Revise el resultado."),
    ),
    "encrypt": (
        ("Chiffrer une copie"),
        ("Encrypt a copy"),
        ("Cifrar una copia"),
    ),
    "decrypt": (
        ("Déchiffrer une copie"),
        ("Decrypt a copy"),
        ("Descifrar una copia"),
    ),
    "credentials": (
        ("Choisir une clé privée P12 ou PFX…"),
        ("Choose P12 or PFX private key…"),
        ("Elegir clave privada P12 o PFX…"),
    ),
    "recipients": (
        ("Choisir les certificats publics…"),
        ("Choose public certificates…"),
        ("Elegir certificados públicos…"),
    ),
    "secret": (
        ("Mot de passe du P12 ou PFX"),
        ("P12 or PFX password"),
        ("Contraseña P12 o PFX"),
    ),
    "keys": (
        (
            "PDF 2.0. Jusqu'à huit certificats RSA de chiffrement. Incluez le vôtre pour "
            "rouvrir la copie. Comparez chaque empreinte SHA-256 avec celle du "
            "destinataire. L'identité et la révocation ne sont pas vérifiées."
        ),
        (
            "PDF 2.0. Up to eight RSA encryption certificates. Include your own to reopen"
            " the copy. Check each SHA-256 fingerprint with its recipient. Identity and "
            "revocation are not verified."
        ),
        (
            "PDF 2.0. Hasta ocho certificados RSA de cifrado. Incluya el suyo para volver"
            " a abrir la copia. Compruebe cada huella SHA-256 con el destinatario. No se "
            "verifica la identidad ni la revocación."
        ),
    ),
    "verified": (
        ("J'ai vérifié les empreintes et les destinataires."),
        ("I checked the fingerprints and recipients."),
        ("He comprobado las huellas y los destinatarios."),
    ),
    "credential": (
        ("Vérifiez la clé privée, le certificat et le mot de passe."),
        ("Check the private key, certificate and password."),
        ("Compruebe la clave privada, el certificado y la contraseña."),
    ),
    "cert_error": (
        (
            "Certificat non accepté. Utilisez un certificat RSA valide, d'au moins 2048 "
            "bits, autorisé pour le chiffrement de clés."
        ),
        (
            "Certificate rejected. Use a current RSA certificate of at least 2048 bits "
            "with key encipherment usage."
        ),
        (
            "Certificado rechazado. Use un certificado RSA vigente de al menos 2048 bits "
            "que permita el cifrado de claves."
        ),
    ),
    "pending": (
        ("File en mémoire · {count}/50"),
        ("In memory · {count}/50"),
        ("En memoria · {count}/50"),
    ),
    "batch_note": (
        "Choisissez une action ou un scénario. La file reste en mémoire jusqu'au lancement ou "
        "à la fermeture de PriveoPDF. Fermer cette fenêtre retire les tâches avec mot de passe.",
        "Choose an action or workflow. Tasks stay in memory until run or app exit. Closing "
        "this window removes tasks with passwords.",
        "Elija una acción o un escenario. La cola se conserva en memoria hasta ejecutarla o salir "
        "del programa. Cerrar esta ventana elimina las tareas con contraseña.",
    ),
    "batch_more": (
        ("Même action sur d'autres fichiers…"),
        ("Same action on other files…"),
        ("Misma acción en otros archivos…"),
    ),
    "batch_current": (
        ("Ajouter l'action préparée"),
        ("Add current action"),
        ("Añadir acción preparada"),
    ),
    "batch_add": (
        ("Ajouter des PDF…"),
        ("Add PDFs…"),
        ("Añadir PDF…"),
    ),
    "batch_help": (
        (
            "Vérifiez les pages et les destinations. Un numéro saisi reste identique "
            "pour chaque fichier. Les copies terminées sont conservées en cas "
            "d'annulation."
        ),
        (
            "Check page numbers and destinations. Explicit page numbers apply to every "
            "file. Completed copies remain if cancelled."
        ),
        (
            "Revise las páginas y destinos. Los números de página se aplican a todos los "
            "archivos. Las copias terminadas se conservan si cancela."
        ),
    ),
    "batch_office": ("Fichiers Office → PDF", "Office files → PDF", "Archivos de Office → PDF"),
    "batch_files": ("Ajouter des fichiers…", "Add files…", "Añadir archivos…"),
    "batch_export_confirm": (
        (
            "Toutes les pages seront converties. Du texte masqué peut réapparaître dans les "
            "documents et les tableaux. Continuer ?"
        ),
        "Convert all pages? Hidden text may reappear in documents and spreadsheets.",
        (
            "¿Convertir todas las páginas? El texto oculto puede reaparecer en documentos y "
            "hojas de cálculo."
        ),
    ),
    "batch_office_confirm": (
        (
            "Créer un PDF par fichier en incluant toutes les feuilles visibles de chaque "
            "classeur ? Vérifiez les zones d'impression. Les liens et annotations PDF sont "
            "retirés."
        ),
        (
            "Create one PDF per file, including all visible sheets in each workbook? Check "
            "print areas. PDF links and annotations are removed."
        ),
        (
            "¿Crear un PDF por archivo con todas las hojas visibles de cada libro? Revise "
            "las áreas de impresión. Se eliminan enlaces y anotaciones del PDF."
        ),
    ),
    "batch_subset_confirm": (
        (
            "Exporter uniquement les feuilles visibles portant exactement les mêmes noms "
            "dans chaque classeur ? Si une feuille manque, ce classeur sera ignoré."
        ),
        (
            "Export only visible sheets with the exact same names in each workbook? A "
            "missing sheet skips that workbook."
        ),
        (
            "¿Exportar únicamente hojas visibles con los mismos nombres exactos en cada "
            "libro? Si falta alguna, se omitirá ese libro."
        ),
    ),
    "batch_visible": (
        "Toutes les feuilles visibles",
        "All visible sheets",
        "Todas las hojas visibles",
    ),
    "batch_missing_sheet": (
        "Feuille absente ou masquée",
        "Missing or hidden sheet",
        "Hoja ausente u oculta",
    ),
    "batch_attachments": ("Choisir les annexes…", "Choose appendices…", "Elegir anexos…"),
    "batch_main": ("Ajouter les PDF principaux…", "Add main PDFs…", "Añadir PDF principales…"),
    "batch_shared": (
        "Choisissez d'abord les PDF communs aux copies.",
        "First choose the PDFs shared by all copies.",
        "Elija primero los PDF comunes a todas las copias.",
    ),
    "batch_duplicate": (
        "Choisissez des PDF différents pour les documents et les annexes.",
        "Use different PDFs for the documents and appendices.",
        "Elija PDF distintos para los documentos y los anexos.",
    ),
    "batch_plan_merge": (
        "Chaque fichier choisi remplacera le premier PDF. Les annexes ({count}) seront ajoutées "
        "dans le même ordre à l'étape de fusion du scénario. Continuer ?",
        "Each file replaces the first PDF. The workflow will add the same appendices ({count}) "
        "in order at the merge step. Continue?",
        "Cada archivo sustituirá al primer PDF. El escenario añadirá los mismos anexos ({count}) "
        "en el mismo orden en el paso de unión. ¿Continuar?",
    ),
    "batch_retry": ("Remettre en file", "Requeue unfinished tasks", "Volver a poner en cola"),
    "batch_merge": (
        "Chaque fichier choisi remplacera le premier PDF. Les autres PDF ({count}) seront "
        "ajoutés à la fin de chaque copie dans le même ordre. Continuer ?",
        "Each selected file replaces the first PDF. The remaining PDFs ({count}) will be "
        "appended to every copy in the same order. Continue?",
        "Cada archivo elegido sustituirá al primer PDF. Los demás PDF ({count}) se añadirán "
        "al final de cada copia en el mismo orden. ¿Continuar?",
    ),
    "batch_insert": (
        "Chaque fichier choisi remplacera le premier PDF. Les pages sélectionnées dans le "
        "second PDF seront insérées à la même position dans chaque copie. Continuer ?",
        "Each selected file replaces the first PDF. The selected pages from the second PDF "
        "will be inserted at the same position in every copy. Continue?",
        "Cada archivo elegido sustituirá al primer PDF. Las páginas seleccionadas del "
        "segundo PDF se insertarán en la misma posición en cada copia. ¿Continuar?",
    ),
    "batch_insert_pages": (
        "Pages du second PDF · {pages} · {position}",
        "Pages from the second PDF · {pages} · {position}",
        "Páginas del segundo PDF · {pages} · {position}",
    ),
    "batch_split": (
        "Diviser en PDF d'une page",
        "Split into single-page PDFs",
        "Dividir en PDF de una página",
    ),
    "batch_prefix": (
        "Début des noms de fichier · {name}",
        "File name prefix · {name}",
        "Prefijo de los archivos · {name}",
    ),
    "batch_every": (
        "Pages par fichier · {size}",
        "Pages per file · {size}",
        "Páginas por archivo · {size}",
    ),
    "batch_short": (
        "Trop peu de pages pour créer au moins deux fichiers.",
        "Too few pages to create at least two files.",
        "Faltan páginas para crear al menos dos archivos.",
    ),
    "batch_repeat": (
        (
            "Les mêmes réglages seront appliqués aux fichiers sélectionnés. Pour les "
            "protections et déverrouillages, le même mot de passe sera réutilisé. "
            "Confirmer ?"
        ),
        (
            "Use the same settings on the selected files? For protection or unlocking, "
            "the same password will be reused."
        ),
        (
            "¿Usar los mismos ajustes en los archivos seleccionados? Al proteger o "
            "desbloquear, se reutilizará la misma contraseña."
        ),
    ),
    "batch_run": (
        ("Exécuter la file"),
        ("Run queue"),
        ("Ejecutar cola"),
    ),
    "batch_wait": (
        ("En attente"),
        ("Waiting"),
        ("Pendiente"),
    ),
    "batch_running": (
        ("Action {index} sur {count}"),
        ("Action {index} of {count}"),
        ("Acción {index} de {count}"),
    ),
    "batch_done": (
        ("Actions réussies · {done}/{count}"),
        ("Successful actions · {done}/{count}"),
        ("Acciones correctas · {done}/{count}"),
    ),
    "batch_select": (
        ("Sélectionnez une ligne pour voir les fichiers concernés."),
        ("Select an item to review the files involved."),
        ("Seleccione una fila para ver los archivos."),
    ),
    "batch_clear": (
        ("Vider"),
        ("Clear all"),
        ("Vaciar"),
    ),
    "batch_remove": (
        ("Retirer"),
        ("Remove"),
        ("Quitar"),
    ),
    "batch_plan": (
        ("Scénario"),
        ("Workflow"),
        ("Escenario"),
    ),
    "batch_plan_error": (
        (
            "Aucune action disponible. Préparez le document et sa destination dans un "
            "outil, sans remplacer l'original."
        ),
        (
            "No available action. Set up the document and destination in a tool without "
            "replacing the original."
        ),
        (
            "No hay ninguna acción disponible. Prepare el documento y el destino sin "
            "sustituir el original."
        ),
    ),
    "collision": (
        ("Cette destination existe déjà ou est réservée. Choisissez un autre nom."),
        ("This destination exists or is reserved. Choose a different name."),
        ("El destino existe o está reservado. Elija otro nombre."),
    ),
    "batch_empty": (
        ("Ajoutez une action ou plusieurs PDF."),
        ("Add an action or several PDFs."),
        ("Añada una acción o varios PDF."),
    ),
    "copy": (
        ("Copier à l'identique"),
        ("Exact copy"),
        ("Copia exacta"),
    ),
    "inspect_count": (
        ("Vérifier et compter les pages"),
        ("Check and count pages"),
        ("Verificar y contar páginas"),
    ),
    "batch_compare": (
        ("Comparer les octets"),
        ("Compare file bytes"),
        ("Comparar los bytes"),
    ),
    "batch_verify": (
        ("Vérifier la signature"),
        ("Verify signature"),
        ("Verificar firma"),
    ),
    "batch_text": (
        ("Extraire le texte"),
        ("Extract text"),
        ("Extraer texto"),
    ),
    "batch_compress": (
        ("Compression sans perte"),
        ("Lossless compression"),
        ("Compresión sin pérdidas"),
    ),
    "batch_clean": (
        ("Retirer les métadonnées globales"),
        ("Remove global metadata"),
        ("Quitar los metadatos globales"),
    ),
    "batch_label": (
        ("Traitement rapide"),
        ("Quick task"),
        ("Tarea rápida"),
    ),
    "identical": (
        ("Fichiers identiques"),
        ("Identical files"),
        ("Archivos idénticos"),
    ),
    "different": (
        ("Octets différents"),
        ("Different file bytes"),
        ("Bytes diferentes"),
    ),
    "intact": (
        ("Signature intacte, confiance non vérifiée"),
        ("Intact signature, trust not checked"),
        ("Firma intacta, confianza sin verificar"),
    ),
    "unverified": (
        ("Signature non vérifiée"),
        ("Unverified signature"),
        ("Firma sin verificar"),
    ),
    "count": (
        ("Pages · {number}"),
        ("Pages · {number}"),
        ("Páginas · {number}"),
    ),
    "skip": (
        ("Non traité"),
        ("Skipped"),
        ("Omitido"),
    ),
}
EXTRA = {
    language: {"extra." + key: row[index] for key, row in _ROWS.items()}
    for index, language in enumerate(("fr", "en", "es"))
}
