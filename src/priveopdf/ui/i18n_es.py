"""Spanish interface strings, selected through the shared i18n catalogue."""

SPANISH: dict[str, str] = {
    "tool.convert_pdf.title": "CONVERTIR PDF",
    "tool.convert_pdf.description": (
        "Exporte páginas a JPG, PNG, TXT, DOCX, XLSX, PPTX, ODT, ODS u ODP."
    ),
    "convert.action": "Convertir el PDF",
    "convert.format": "Formato de salida",
    "convert.format.jpg": "JPG — imágenes",
    "convert.format.png": "PNG — imágenes",
    "convert.format.txt": "TXT — texto",
    "convert.pages": "Páginas que se convertirán",
    "convert.pages.placeholder": "Todas las páginas o 1-3,5",
    "convert.resolution": "Resolución de imagen",
    "convert.dpi": "{dpi} ppp",
    "convert.progress": "Convirtiendo las páginas…",
    "convert.help.images.neutral": (
        "Una imagen por página en la carpeta elegida (document_page-1, document_page-2…). Se "
        "incluyen las anotaciones visibles. Elija otra carpeta si ya existen esos nombres."
    ),
    "convert.help.images": (
        "Una imagen por página en la carpeta elegida, con el nombre del PDF seguido de _page-1, "
        "_page-2… Se incluyen las anotaciones visibles. Elija otra carpeta si ya existen esos "
        "nombres."
    ),
    "convert.help.text": (
        "Solo se extrae el texto seleccionable. Se pierde el diseño original. Si el escaneo no "
        "contiene texto, use antes Reconocer texto (OCR)."
    ),
    "convert.required.pages": (
        "Indique páginas entre 1 y {count}, por ejemplo 1-3,5. Deje el campo vacío para "
        "convertirlas todas."
    ),
    "convert.required.output_exists": (
        "Ya existe un archivo con este nombre. Elija otro nombre o carpeta."
    ),
    "convert.error.conversion_limit": (
        "Se supera el límite de tamaño o páginas. Seleccione menos páginas o una resolución "
        "menor. El PDF original puede tener hasta 2000 páginas para TXT y 500 para otros formatos."
    ),
    "convert.error.conversion_no_text": (
        "No se encontró texto seleccionable. Use Reconocer texto (OCR) y convierta la copia "
        "obtenida."
    ),
    "convert.error.conversion_failed": (
        "No se pudo convertir el PDF. Pruebe con una resolución menor o con otro PDF."
    ),
    "convert.error.conversion_signed_pdf": (
        "Este PDF lleva una firma digital y no se puede convertir. Elija un PDF sin firma."
    ),
    "convert.error.conversion_unsupported": (
        "Conversión detenida: no se puede reproducir un formulario, un contenido multimedia o el "
        "formato de una página. Para un formulario, cree primero una copia aplanada con "
        "Formularios PDF. Si lo rechaza, imprímalo como PDF desde su lector habitual."
    ),
    "convert.error.conversion_text_unsupported": (
        "El texto de este PDF contiene caracteres que este formato no puede guardar. "
        "Pruebe el formato TXT."
    ),
    "convert.format.odt": "ODT — texto editable",
    "convert.format.docx": "DOCX — texto editable",
    "convert.format.ods": "ODS — filas de texto",
    "convert.format.xlsx": "XLSX — tablas de texto",
    "convert.format.odp": "ODP — diapositivas con imágenes",
    "convert.format.pdfa": "PDF/A-2b — archivo",
    "convert.keep.pdfa": "Conservar el texto seleccionable",
    "convert.help.pdfa_text": (
        "Se comprueban las palabras por página y veraPDF valida la copia. El texto oculto puede "
        "volver a ser legible. No se añade texto a los escaneos."
    ),
    "convert.error.conversion_text_mismatch": (
        "No se pudo reproducir fielmente el texto seleccionable. No se creó ninguna copia. "
        "Inténtelo sin conservar el texto."
    ),
    "convert.help.pdfa": (
        "Copia en imágenes verificada por veraPDF. El texto dejará de ser seleccionable. Aplane "
        "los formularios antes de convertir."
    ),
    "output.suffix.archive": "_archivo",
    "convert.validated": "Conformidad con PDF/A-2b verificada por veraPDF.",
    "convert.error.pdfa_invalid": "veraPDF rechazó la copia PDF/A-2b. No se creó ningún archivo.",
    "convert.error.pdfa_unavailable": (
        "veraPDF no pudo validar la copia. No se creó ningún archivo. Consulte la ayuda para "
        "instalar el validador local."
    ),
    "convert.format.pptx": "PPTX — diapositivas",
    "convert.keep.pptx": "Cuadros de texto editables sin imágenes",
    "convert.help.pptx_text": (
        "Coloca el texto seleccionable en una diapositiva en blanco según su posición "
        "aproximada. Se omiten las imágenes. Revise las superposiciones y el texto oculto."
    ),
    "convert.help.pptx": (
        "Una imagen por diapositiva con las proporciones de la primera página. El texto de las "
        "imágenes es fijo."
    ),
    "convert.help.docx": (
        "Extrae el texto y aproxima las sangrías, los tamaños y las tablas sencillas. Se omiten "
        "las imágenes. Revise las columnas y el texto oculto."
    ),
    "convert.help.xlsx": (
        "Una hoja por página. El espaciado permite reconstruir columnas. Los valores siguen "
        "siendo texto. Revise las celdas y el texto oculto."
    ),
    "convert.help.odt": (
        "Extrae el texto seleccionable con un salto entre páginas. Se omiten las imágenes y el "
        "formato."
    ),
    "convert.help.ods": (
        "Una hoja por página y una fila por línea de texto. Solo las tabulaciones separan "
        "columnas. No se reconstruyen las tablas."
    ),
    "convert.help.odp": "Una imagen por diapositiva en formato 16:9. El texto no será editable.",
    "output.suffix.slides": "_diapositivas",
    "output.suffix.convert_pdf": "_texto",
    "output.filter.text": "Texto (*.txt)",
    "output.suffix.pdf_forms": "_rellenado",
    "forms.action": "GUARDAR COPIA",
    "forms.mode": "Acción en el formulario",
    "forms.field": "Página y campo",
    "forms.fill": "Rellenar campos",
    "forms.add_text": "Añadir campo de texto",
    "forms.add_check": "Añadir casilla",
    "forms.value": "Valor del campo",
    "forms.checked": "Casilla marcada",
    "forms.radio": "Elegir esta opción",
    "forms.previous": "Campo anterior",
    "forms.next": "Campo siguiente",
    "forms.left": "←",
    "forms.right": "→",
    "forms.flatten": "Aplanar la copia",
    "forms.help": (
        "Los valores seguirán visibles en la copia aplanada y los campos dejarán de ser editables."
    ),
    "forms.undo": "Quitar el último añadido",
    "forms.ready": "Pulse un campo de la página o use las flechas para pasar de un campo a otro.",
    "forms.locked": "Este campo es de solo lectura.",
    "forms.draw": "Trace un rectángulo en la página sin superponerlo a otros campos.",
    "forms.maximum": "El formulario ya tiene el máximo de {count} campos.",
    "forms.rectangle": (
        "Trace un rectángulo de al menos 10 puntos de ancho y alto fuera de los demás campos."
    ),
    "forms.stale": "El PDF ha cambiado. Vuelva a cargarlo antes de rellenar los campos.",
    "forms.loading": "Buscando campos…",
    "forms.unavailable": "No se pudieron leer los campos. Vuelva a cargar el PDF.",
    "forms.signed": "Este PDF está firmado. Elija uno sin firma.",
    "forms.unsupported": (
        "El formulario es demasiado complejo. Elija un PDF sencillo con campos de una línea, "
        "casillas o listas de selección única."
    ),
    "forms.empty": "Aún no hay campos. Añada un campo de texto o una casilla en la página.",
    "forms.invalid": (
        "Revise el campo n.º {number}. Use caracteres latinos en una línea y acorte el texto para "
        "que quepa (máximo de {limit} caracteres)."
    ),
    "forms.unchanged": "Modifique o añada un campo, o marque Aplanar la copia.",
    "forms.flattened": "Campos integrados en las páginas y verificados · {count}",
    "forms.editable": "Campos conservados y verificados · {count}",
    "forms.error.share_signed": "Este PDF está firmado. Elija uno sin firma.",
    "forms.error.share_integrity": "El PDF cambió o falló la verificación. Vuelva a cargarlo.",
    "forms.error.form_integrity": (
        "No se pudieron verificar los campos. No se guardó ninguna copia."
    ),
    "forms.error.form_unsupported": (
        "No se pudieron reproducir estos campos. Use páginas sin rotación y campos sencillos."
    ),
    "forms.error.generic": (
        "No se pudo guardar una copia del formulario. Revise el PDF y el destino."
    ),
    "tool.share_check.title": "REVISAR ANTES DE COMPARTIR",
    "tool.share_check.description": (
        "Consulte, edite o elimine metadatos, o reconstruya el PDF con imágenes."
    ),
    "share.refresh": "Repetir la revisión",
    "share.details": "Detalles técnicos de la revisión",
    "share.details_toggle": "Detalles técnicos",
    "share.synthesis.none": "Sin incidencias en los elementos revisados.",
    "share.synthesis.one": "Hay 1 elemento que revisar antes de compartir el PDF.",
    "share.synthesis.many": "Hay {count} elementos que revisar antes de compartir el PDF.",
    "share.column.item": "Elemento",
    "share.column.value": "En este PDF",
    "share.column.todo": "Qué hacer",
    "share.element.metadata": "Metadatos",
    "share.value.present": "Presentes",
    "share.value.none": "Ninguno",
    "share.todo.metadata": "Use ELIMINAR METADATOS.",
    "share.todo.form": (
        "Revise el formulario. ELIMINAR METADATOS lo conserva. Si no se puede reproducir "
        "fielmente, se rechazará la fotocopia."
    ),
    "share.synthesis.incomplete": (
        "Revisión incompleta. Consulte los detalles técnicos antes de compartir el PDF."
    ),
    "share.todo.kept": (
        "Revise este elemento. ELIMINAR METADATOS lo conserva. La fotocopia solo mantiene el "
        "aspecto visible de las páginas."
    ),
    "share.todo.signed": "Un PDF firmado solo se puede revisar.",
    "share.todo.details": "Consulte los detalles técnicos.",
    "share.todo.nothing": "No requiere ninguna acción.",
    "share.property.Title": "Título",
    "share.property.Author": "Autor",
    "share.property.Subject": "Asunto",
    "share.property.Keywords": "Palabras clave",
    "share.property.Creator": "Aplicación de origen",
    "share.property.Producer": "Generador del PDF",
    "share.property.CreationDate": "Fecha de creación",
    "share.property.ModDate": "Fecha de modificación",
    "share.preview": "Preparar vista previa de la fotocopia",
    "share.metadata_action": "Eliminar metadatos",
    "share.photo_action": "Crear fotocopia",
    "share.photo_mode": "Fotocopiar PDF — solo imágenes",
    "share.fit": "Ajustar página",
    "share.mode": "Acción antes de compartir",
    "share.column.before": "Antes",
    "share.column.after": "Después",
    "share.clean_action": "Limpieza profunda",
    "share.clean_pages": "Páginas",
    "share.clean_help": (
        "La copia perderá los metadatos globales y los de las fotos JPEG reconocidas, "
        "la segunda imagen o el vídeo que un teléfono guarda en esas fotos, "
        "anotaciones, enlaces, formularios, acciones, "
        "marcadores y etiquetas de accesibilidad. Quitar una anotación puede revelar lo que "
        "ocultaba. Se conservan el texto, incluso el invisible, y las imágenes mostradas. Esta "
        "operación no censura el PDF. Revise las páginas antes de compartirlo."
    ),
    "share.clean_before": (
        "Revisión del original. La columna Después mostrará los resultados de la copia."
    ),
    "share.clean_after": (
        "No se detectaron restos en las categorías revisadas. Compruebe también el contenido de "
        "las páginas."
    ),
    "share.clean_residue": "Quedan elementos en la copia. Revise el informe antes de compartirla.",
    "share.clean_consent": "Acepto eliminar estos elementos en una copia aparte.",
    "share.clean_remove_files": "Acepto también quitar los archivos adjuntos detectados ({count}).",
    "share.clean_required": "Revise el informe y confirme qué se eliminará.",
    "share.clean_recheck": "Vuelva a revisar el original antes de repetir la limpieza.",
    "share.clean_done": "Copia verificada. El informe compara el original y la copia.",
    "share.error.cleanup_attachments": (
        "Confirme que desea quitar los adjuntos. Si el informe no logra identificarlos, se "
        "bloqueará la limpieza."
    ),
    "share.error.cleanup_refused": (
        "La limpieza se bloqueó por una revisión incompleta, capas, elementos residuales o un "
        "fallo de verificación. No se creó ninguna copia."
    ),
    "share.error.cleanup_redaction": (
        "Una marca de censura pendiente puede ocultar información. Aplique la censura antes de la "
        "limpieza."
    ),
    "share.error.share_integrity": (
        "El archivo ha cambiado o no se pudo verificar. Repita la revisión del original."
    ),
    "share.edit_action": "Editar metadatos",
    "share.edit_keep": "Conservar el valor actual",
    "share.edit_remove": "Quitar",
    "share.edit_help": (
        "En la copia solo cambian las propiedades estándar que introduzca o marque para quitar. "
        "Los demás metadatos se conservan y algunos lectores podrían mostrar valores anteriores. "
        "Consulte los detalles técnicos."
    ),
    "share.required.edit": "Introduzca otro valor o marque Quitar.",
    "share.invalid_edit": "Use hasta 256 caracteres imprimibles por campo.",
    "share.edit_done": (
        "Propiedades actualizadas y verificadas en la copia. Se conservaron los demás metadatos."
    ),
    "share.error.metadata_unchanged": "Las propiedades ya coinciden. No se creó ningún archivo.",
    "share.page": "Página de la vista previa",
    "share.zoom": "Zoom de la vista previa",
    "share.report": "Revisar antes de compartir",
    "share.inspecting": "Revisando el documento…",
    "share.processing": "Preparando el proceso…",
    "share.progress": "Generación y verificación · {done}/{total} pasos",
    "share.no_report": "No hay revisión disponible. Repita la revisión.",
    "share.complete": (
        "Revisión completa de los elementos indicados. Compare los valores de Info y XMP, que "
        "aparecen por separado."
    ),
    "share.partial": (
        "Revisión incompleta. Los recuentos son mínimos y un cero no confirma la ausencia."
    ),
    "share.error.analysis_failed": "El archivo no se pudo leer como PDF y no se pudo revisar.",
    "share.error.analysis_incomplete": (
        "La revisión se detuvo por límite de objetos o tiempo, o porque la estructura era ilegible."
    ),
    "share.empty": "(valor vacío)",
    "share.truncated": "[vista recortada]",
    "share.no_extra": "No hay más propiedades que mostrar.",
    "share.encrypted": (
        "Este PDF está protegido con contraseña. Use Desbloquear PDF antes de modificarlo."
    ),
    "share.changed": "El documento cambió. Repita la revisión y prepare una vista previa nueva.",
    "share.preview_ready": (
        "Vista previa de la fotocopia verificada. Recorra las páginas y ajuste el zoom para "
        "comprobar que se leen bien."
    ),
    "share.metadata_done": (
        "Se verificó la eliminación de los metadatos globales. Se conservó el resto del "
        "contenido. La revisión muestra el resultado."
    ),
    "share.photo_done": (
        "Se reconstruyeron y verificaron las páginas como imágenes, sin texto seleccionable ni "
        "estructuras ocultas del original. Los datos visibles se mantienen. La revisión muestra "
        "el resultado."
    ),
    "share.sizes": "Antes · {before} · Después · {after}",
    "share.line": "{name}: {value}",
    "share.at_least": "≥ {count}",
    "share.zoom_value": "{value}%",
    "share.required.preview": "Prepare y revise la vista previa antes de crear la fotocopia.",
    "share.standard_help": (
        "Solo elimina los metadatos globales del documento (título, autor, fechas…). Conserva el "
        "texto, comentarios, formularios, enlaces y adjuntos, incluidos sus propios datos. No "
        "anonimiza el nombre del archivo ni la información visible. No se garantiza la "
        "conformidad con PDF/A o PDF/UA tras la limpieza."
    ),
    "share.warning": (
        "Se convertirá cada página en una imagen. Perderá la selección y búsqueda de texto, "
        "enlaces, formularios y estructura de accesibilidad. Se quitarán los adjuntos y los "
        "comentarios no visibles. Los nombres visibles, firmas dibujadas, anotaciones y marcas de "
        "agua pueden quedar a la vista. No se garantiza el anonimato. El archivo puede crecer y "
        "perder nitidez al ampliar. Sin OCR ni certificación PDF/A o PDF/UA. Revise la vista "
        "previa antes de seguir."
    ),
    "share.replace": (
        "¿Reemplazar el original por la versión sin metadatos globales? La versión anterior se "
        "perderá. Si hay un error o cancela antes de guardar, se conservará el original."
    ),
    "share.replace_photo": (
        "¿Reemplazar el original por imágenes? Perderá el texto seleccionable, los enlaces, los "
        "formularios y otras funciones del original. La versión anterior se perderá. Si hay un "
        "error o cancela antes de guardar, se conservará el original."
    ),
    "share.state.absent": "Ausente en lo revisado",
    "share.state.present": "Detectado",
    "share.state.unreadable": "Presente pero ilegible",
    "share.state.limited": "Revisión limitada",
    "share.state.not_analyzed": "Sin analizar",
    "share.category.jpeg_metadata": "Fotos JPEG con datos incrustados",
    "share.category.alternate_texts": "Textos alternativos (accesibilidad)",
    "share.category.comments": "Comentarios",
    "share.category.links": "Enlaces",
    "share.category.widgets": "Zonas interactivas del formulario",
    "share.category.attachments": "Archivos adjuntos",
    "share.category.forms": "Campos de formulario",
    "share.category.internal_navigation": "Navegación interna",
    "share.category.external_references": "Referencias externas",
    "share.category.active_actions": "Acciones automáticas reconocidas",
    "share.category.unknown_actions": "Acciones automáticas desconocidas",
    "share.category.signatures": "Firmas aplicadas",
    "share.category.empty_signatures": "Campos de firma vacíos",
    "share.error.metadata_absent": (
        "No hay metadatos globales que eliminar. No se creó ningún archivo. Puede usar la "
        "fotocopia."
    ),
    "share.error.share_signed": "Este PDF está firmado. Solo se permite revisarlo.",
    "share.error.encrypted_pdf": (
        "Este PDF está protegido con contraseña. Use Desbloquear PDF antes de modificarlo."
    ),
    "share.error.photocopy_limit": (
        "El PDF supera el límite de páginas, píxeles o tamaño. La calidad no se reduce "
        "automáticamente."
    ),
    "share.error.photocopy_unsupported": (
        "No se puede reproducir fielmente un formulario o un elemento interactivo. Para un "
        "formulario, cree primero una copia aplanada con Formularios PDF. Si lo rechaza, "
        "imprímalo como PDF desde su lector habitual. No se creó ningún archivo."
    ),
    "share.error.user_cancelled": "Operación cancelada.",
    "share.error.worker_timeout": (
        "Se agotó el tiempo de procesamiento. No se guardó ningún resultado."
    ),
    "share.error.generic": (
        "Falló el procesamiento o la verificación. No se guardó ningún resultado. Compruebe "
        "también el destino."
    ),
    "share.error.network_isolation_unavailable": (
        "Falta el aislamiento necesario. No se inició el proceso."
    ),
    "share.error.render_memory_unavailable": (
        "No se pudo crear la fotocopia con la protección de memoria de este equipo. No se guardó "
        "ningún resultado. El documento también podría haber superado el límite de procesamiento. "
        "Consulte Solución de problemas en Ayuda."
    ),
    "share.error.render_memory_or_worker_failed": (
        "No se pudo crear la fotocopia con la protección de memoria de este equipo. No se guardó "
        "ningún resultado. El documento también podría haber superado el límite de procesamiento. "
        "Consulte Solución de problemas en Ayuda."
    ),
    "share.error.photocopy_renderer_unavailable": (
        "No se pudo crear la fotocopia con la protección de memoria de este equipo. No se guardó "
        "ningún resultado. El documento también podría haber superado el límite de procesamiento. "
        "Consulte Solución de problemas en Ayuda."
    ),
    "viewer.isolation_unavailable": "No hay aislamiento local disponible. No se abrió ningún PDF.",
    "viewer.render_error": "Página no disponible. Vuelva a abrir el PDF para reintentarlo.",
    "viewer.accessible": "Lector de PDF con navegación, zoom, selección de texto y búsqueda",
    "viewer.search.open": "Buscar en el PDF (Ctrl+F)",
    "viewer.search.placeholder": "Buscar en el PDF",
    "viewer.search.previous": "Resultado anterior (Mayús+Intro)",
    "viewer.search.next": "Resultado siguiente (Intro)",
    "viewer.search.close": "Cerrar búsqueda (Esc)",
    "viewer.search.running": "Buscando…",
    "viewer.search.none": "Sin resultados",
    "viewer.search.failed": "No se pudo buscar en este documento",
    "viewer.search.count": "{current} / {total}",
    "viewer.search.count_more": "{current} / {total}+",
    "viewer.loading": "Abriendo PDF…",
    "password.error.replacement_refused": (
        "Este archivo cambió o no se puede reemplazar de forma segura. Inténtelo con una copia."
    ),
    "viewer.password_required": (
        "Este PDF está protegido con contraseña. Desbloquéelo para ver las páginas."
    ),
    "password.show": "Mostrar",
    "password.hide": "Ocultar",
    "password.show_accessible": "Mostrar contraseña",
    "password.hide_accessible": "Ocultar contraseña",
    "password.replace_title": "¿Reemplazar el PDF actual?",
    "password.replace_confirmation": (
        "¿Reemplazar «{name}» por el resultado? La versión anterior se perderá. Si la contraseña "
        "es incorrecta, se produce un error o cancela antes de guardar, se conservará el archivo."
    ),
    "password.new": "Nueva contraseña",
    "password.known": "Contraseña actual",
    "password.help_known": "Introduzca la contraseña del PDF. No se guardará.",
    "password.help_restricted": (
        "Este PDF se abre sin contraseña, pero está protegido: su uso puede estar limitado "
        "(impresión, copia o cambios). Introduzca la contraseña de propietario para quitar esta "
        "protección. No se guardará."
    ),
    "password.confirm": "Confirmar contraseña",
    "password.no_print": "Impedir impresión",
    "password.no_copy": "Impedir copia",
    "password.no_modify": "Impedir cambios",
    "password.owner": "Contraseña de propietario",
    "password.owner_confirm": "Confirmar contraseña de propietario",
    "password.owner_required": "Introduzca otra contraseña para el propietario.",
    "password.owner_distinct": "Use contraseñas distintas para la apertura y el propietario.",
    "password.owner_mismatch": "Revise la confirmación de la contraseña de propietario.",
    "password.permissions_help": (
        "Algunos lectores ignoran estas restricciones. Mantenga en secreto la contraseña de "
        "propietario. Comparta solo la contraseña de apertura."
    ),
    "password.help": "Use una frase larga y guárdela. PriveoPDF no recuerda la contraseña.",
    "password.invalid": (
        "Contraseña demasiado larga o con un carácter no admitido (máximo de 127 bytes UTF-8)."
    ),
    "password.not_portable": (
        "Algunos lectores de PDF no reconocerían esta contraseña. Vuelva a escribirla sin "
        "caracteres como ², µ, ½, emojis ni espacios de no separación, y sin mezclar el hebreo o "
        "el árabe con otros caracteres."
    ),
    "password.mismatch": "Las contraseñas no coinciden.",
    "password.required": "Introduzca la contraseña.",
    "output.suffix.sign_pdf": "_firmado",
    "cert.mode": "Protección o firma",
    "cert.encrypt_mode": "Proteger con contraseña",
    "cert.sign_mode": "Firmar con certificado",
    "cert.verify_mode": "Verificar una firma",
    "cert.sign_action": "Firmar copia",
    "cert.verify_action": "Verificar firma",
    "cert.choose": "Elegir certificado…",
    "cert.filter": "Certificados PKCS#12 (*.p12 *.pfx *.P12 *.PFX)",
    "cert.unlock_help": "La contraseña del certificado no se guardará.",
    "cert.unlock_label": "Contraseña del certificado",
    "cert.required": "Seleccione su certificado PKCS#12 con la clave privada (.p12 o .pfx).",
    "cert.profile": "Formato de firma",
    "cert.visible": "Mostrar la firma del certificado en una página",
    "cert.visible_help": (
        "Compruebe que el recuadro blanco no tape nada. Mostrará el nombre del certificado "
        "si es posible, la huella abreviada y la hora UTC del equipo. Identidad sin verificar."
    ),
    "cert.visible_preview": "Vista previa de la posición de la firma",
    "cert.error.signature_placement": (
        "Vista previa o posición no disponible. Elija otra página o desactive la firma visible."
    ),
    "cert.pades": "PAdES-B-B · firma PDF",
    "cert.cms": "CMS · compatibilidad",
    "cert.sign_help": (
        "La firma incluye su certificado público y los datos de identidad que "
        "contiene. La hora procede del equipo. No se determina la validez jurídica."
    ),
    "cert.verify_help": (
        "Compare la huella con la obtenida por otro canal. Este control sin conexión no "
        "verifica identidad, cadena de confianza, revocación ni sello de tiempo."
    ),
    "cert.consent": "He revisado este PDF y acepto firmar la copia con este certificado.",
    "cert.consent_required": "Confirme su consentimiento antes de firmar.",
    "cert.expected": "Huella SHA-256 esperada del certificado (opcional)",
    "cert.bad_fingerprint": "Introduzca los 64 dígitos hexadecimales de la huella SHA-256.",
    "cert.match": "La huella del certificado coincide con la indicada.",
    "cert.mismatch": "Atención, el certificado no coincide con la huella indicada.",
    "cert.profile.pades": "Indicadores PAdES detectados",
    "cert.profile.cades": "Firma CAdES",
    "cert.profile.cms": "Firma CMS",
    "cert.dates": "Certificado del {start} al {end} UTC",
    "cert.progress": "Verificando la firma…",
    "cert.sign_progress": "Firmando y verificando la copia…",
    "cert.signed": "Copia firmada. Integridad verificada con el certificado elegido.",
    "cert.intact": "Firma íntegra en todo el archivo. Identidad del firmante sin verificar.",
    "cert.outside_validity": "Firma íntegra, pero el certificado no está vigente a fecha de hoy.",
    "cert.fingerprint": "Huella SHA-256 del certificado",
    "cert.invalid": "Falló la verificación de integridad. La firma no corresponde al archivo.",
    "cert.missing": "No se detectó ninguna firma digital.",
    "cert.partial": "La firma no cubre todo el archivo. No se confirma la integridad.",
    "cert.unsupported": "PDF o firma no compatibles. No se confirma la integridad.",
    "cert.multiple": "Se detectaron varias firmas. Solo se admite una firma por documento.",
    "cert.unavailable": (
        "No se pudo verificar este documento. Vuelva a abrir el PDF e inténtelo de nuevo."
    ),
    "cert.limit": "Solo se pueden verificar PDF de hasta 36 MiB.",
    "cert.cancelled": "Verificación cancelada.",
    "cert.changed": "El archivo elegido ha cambiado. Vuelva a seleccionarlo.",
    "cert.error.signature_limit": (
        "Se superaron los límites de firma. El PDF admite hasta 32 MiB y el certificado hasta 2 "
        "MiB."
    ),
    "cert.error.signature_source": "Elija un PDF legible y sin cifrar.",
    "cert.error.signature_already_signed": "Este PDF ya está firmado. Elija uno sin firma.",
    "cert.error.signature_credentials": "Revise el certificado PKCS#12 y su contraseña.",
    "cert.error.signature_key": (
        "Falta la clave de firma o no es compatible. Use RSA de al menos 2048 bits o EC de al "
        "menos 256 bits."
    ),
    "cert.error.signature_dates": "Este certificado está fuera de su periodo de validez.",
    "cert.error.signature_integrity": (
        "No se pudo verificar la copia firmada. No se guardó ninguna copia."
    ),
    "cert.error.signature_failure": "No se puede firmar este PDF con el certificado seleccionado.",
    "password.protect.action": "Proteger PDF",
    "password.unlock_pdf.action": "Desbloquear PDF",
    "password.progress": "Procesando el PDF…",
    "password.protected": (
        "Copia protegida creada. Ábrala en su lector de PDF e introduzca la contraseña para "
        "comprobarla."
    ),
    "password.unlocked": "Copia desbloqueada creada. Se abre sin contraseña.",
    "password.protected_replaced": "PDF reemplazado. Ahora está protegido con contraseña.",
    "password.unlocked_replaced": "PDF reemplazado. Ahora se abre sin contraseña.",
    "password.error.wrong_password": (
        "Contraseña incorrecta. Vuelva a introducir la contraseña del PDF."
    ),
    "password.error.password_signed_pdf": (
        "El PDF lleva una firma digital. Se bloqueó la operación para no invalidarla."
    ),
    "password.error.password_integrity": (
        "No se pudo verificar la integridad del PDF. No se creó ningún archivo."
    ),
    "password.error.pdf_not_encrypted": "Este PDF no está cifrado. No hace falta desbloquearlo.",
    "password.error.pdf_already_encrypted": (
        "Este PDF ya está cifrado. Desbloquee una copia antes de protegerla con otra contraseña."
    ),
    "password.error.invalid_pdf": "El PDF no es válido o está dañado. No se creó ningún archivo.",
    "password.error.dangerous_output": (
        "El destino ya existe o coincide con el original. Elija otro nombre."
    ),
    "password.error.user_cancelled": "Operación cancelada. No se creó ningún archivo.",
    "password.error.worker_timeout": (
        "Se agotó el tiempo de procesamiento. No se creó ningún archivo."
    ),
    "password.error.network_isolation_unavailable": (
        "Falta el aislamiento local necesario. No se creó ningún archivo."
    ),
    "password.error.generic": (
        "La operación falló. Revise el documento y elija un destino accesible."
    ),
    "compress.repair": "Reparar índice",
    "repair.action": "Reparar una copia",
    "repair.progress": "Reconstruyendo y verificando el índice…",
    "repair.warning": (
        "Corrige ciertos errores de índice y de recuento de páginas. La copia puede ocupar más. "
        "Revise cada página antes de usarla."
    ),
    "repair.result": "Índice reconstruido y verificado · {before} → {after} · {duration} s",
    "repair.error.repair_unneeded": (
        "No se encontró ningún error de índice. No se creó ninguna copia."
    ),
    "repair.error.compression_integrity": (
        "No se pudo reconstruir el índice con fiabilidad. No se creó ninguna copia."
    ),
    "repair.error.compression_signed_pdf": "No se pueden reparar los PDF firmados.",
    "repair.error.encrypted_pdf": "No se pueden reparar los PDF cifrados.",
    "repair.error.invalid_pdf": "Estructura ilegible. No se creó ninguna copia.",
    "compress.lossless": "Sin pérdida de calidad",
    "compress.strong": "Mayor reducción",
    "compress.save": "Guardar perfil…",
    "compress.delete": "Eliminar perfil",
    "compress.name": (
        "Nombre local del perfil (hasta 32 caracteres). La opción web solo se aplica al PDF."
    ),
    "compress.name_error": "Use de 1 a 32 letras, números, espacios o signos + - _ ( ).",
    "compress.limit": "Elimine un perfil antes de añadir otro (máximo 20).",
    "compress.update": "¿Sustituir los ajustes del perfil «{name}»?",
    "compress.forget": "¿Eliminar el perfil «{name}» de este equipo?",
    "compress.store_error": "No se pueden guardar los perfiles en este equipo.",
    "repair.recover": "Recuperación avanzada de un PDF muy dañado",
    "repair.recover_warning": (
        "Intenta reparar la estructura y recuperar las páginas cuya posición se conoce. "
        "Pueden faltar datos. Conserve el original y revise cada página."
    ),
    "repair.recovered": (
        "Copia recuperada · {before} → {after} · {duration} s. Revise las páginas y los metadatos."
    ),
    "compress.preset": "Perfil",
    "compress.preset.custom": "Personalizado",
    "compress.preset.screen": "Pantalla",
    "compress.preset.share": "Compartir",
    "compress.preset.print": "Impresión",
    "compress.resolution": "Resolución objetivo",
    "compress.original": "Tamaño original",
    "compress.quality": "Calidad JPEG (40 a 95)",
    "compress.large_only": "Solo imágenes de al menos 1 megapíxel",
    "compress.web": "Optimizar para la web aunque aumente el tamaño del archivo",
    "compress.web_result": (
        "Optimización web verificada · {before} → {after} ({change}%) · {duration} s"
    ),
    "compress.warning": (
        "Una resolución o calidad más baja reduce los detalles en imágenes compatibles."
    ),
    "compress.action": "Comprimir",
    "compress.progress": "Comprimiendo…",
    "compress.no_gain": (
        "Este ajuste no redujo el tamaño.\nNo se creó ningún archivo. El original sigue intacto."
    ),
    "compress.result": (
        "Antes · {before}\nDespués · {after}\nReducción · {gain}% · Duración · {duration} s"
    ),
    "compress.error.encrypted_pdf": (
        "Este PDF está cifrado. No se admite la compresión de PDF cifrados."
    ),
    "compress.error.compression_signed_pdf": (
        "Este PDF contiene una firma digital. Se bloqueó la compresión para no invalidarla."
    ),
    "compress.error.compression_integrity": (
        "No se pudo verificar la integridad del PDF. No se creó ningún archivo."
    ),
    "compress.error.invalid_pdf": "El PDF no es válido o está dañado. No se creó ningún archivo.",
    "compress.error.dangerous_output": (
        "El destino ya existe o coincide con el original. Elija otro nombre."
    ),
    "compress.error.user_cancelled": "Compresión cancelada. No se creó ningún archivo.",
    "compress.error.worker_timeout": (
        "Se agotó el tiempo de procesamiento. No se creó ningún archivo."
    ),
    "compress.error.network_isolation_unavailable": (
        "Falta el aislamiento local necesario. No se creó ningún archivo."
    ),
    "compress.error.generic": (
        "La compresión falló. Revise el documento y elija un destino donde pueda escribir."
    ),
    "app.name": "PriveoPDF",
    "language.fr": "Français",
    "language.en": "English",
    "language.es": "Español",
    "mode.light.action": "MODO CLARO",
    "mode.dark.action": "MODO OSCURO",
    "theme.system": "Automático — según el sistema",
    "theme.dark_pro": "Oscuro — Sobrio",
    "theme.light_pro": "Claro — Sobrio",
    "theme.dark_contrast": "Alto contraste",
    "theme.dark_pixel": "Oscuro — Píxel",
    "theme.light_pixel": "Claro — Píxel",
    "theme.visual_style.pro": "Sobrio",
    "theme.visual_style.pixel": "Píxel",
    "no": "NO",
    "options": "Ajustes",
    "options.title": "AJUSTES",
    "options.general": "GENERAL",
    "options.language": "IDIOMA",
    "options.theme": "TEMA",
    "options.reduce_motion": "REDUCIR MOVIMIENTO",
    "options.update_checks": "BUSCAR ACTUALIZACIONES AUTOMÁTICAMENTE",
    "options.check_updates_now": "BUSCAR AHORA",
    "options.default_output_dir": "CARPETA DE SALIDA PREDETERMINADA",
    "options.default_output_dir.empty": "Sin carpeta predeterminada",
    "options.output_behavior": "TRAS EL PROCESO",
    "options.after_job.none": "No abrir nada",
    "options.after_job.open_output_folder": "Abrir carpeta de salida",
    "options.pdf_reading": "LECTURA DE PDF",
    "options.pdf_opening_mode": "MODO DE APERTURA DE PDF",
    "options.pdf_opening_mode.fit_page": "Ajustar página",
    "options.pdf_opening_mode.fit_width": "Ajustar al ancho",
    "options.open_last_pdf_on_startup": "Abrir el último PDF al iniciar",
    "beta.integration.window_title": "PriveoPDF Beta — Prueba local ({count} PR)",
    "beta.integration.heading": "LISTA DE COMPROBACIÓN BETA",
    "beta.integration.identity": "Esta beta incluye {count} PR.",
    "beta.integration.help": (
        "Las observaciones se refieren a esta compilación local. La validación individual y la de "
        "GitHub son independientes. Marque solo lo que haya verificado."
    ),
    "beta.individual.identity": "Prueba local de una PR en su SHA exacto.",
    "beta.individual.help": (
        "Lista individual, separada de las validaciones del conjunto y de GitHub."
    ),
    "options.beta.current_local": "Prueba local actual · PR n.º {pr} · {sha}",
    "options.beta.current_integration": "Compilación local actual · {sha}",
    "options.beta.integration_item": "Anterior · Compilación {sha} · {date}",
    "options.beta.confirm.integration": "¿Cerrar esta beta y reiniciar la compilación local {sha}?",
    "beta.integration.sha": "Versión · {sha}",
    "beta.integration.progress": "{completed}/{total} elementos revisados",
    "beta.integration.complete": "Lista completa · {completed}/{total}",
    "options.beta_versions": "VERSIONES BETA",
    "options.beta.current": "Versión actual · PR n.º {pr} · {sha}",
    "options.beta.current_unavailable": "Versión actual · Origen desconocido",
    "options.beta.help": (
        "Reinicie una de las diez versiones beta anteriores guardadas en este dispositivo. "
        "PriveoPDF estable y sus preferencias se mantienen intactos."
    ),
    "options.beta.previous": "VERSIÓN ANTERIOR",
    "options.beta.none": "No hay versiones anteriores",
    "options.beta.item": "Anterior · PR n.º {pr} · {sha} · {date}",
    "options.beta.relaunch": "REINICIAR ESTA VERSIÓN",
    "options.beta.confirm.title": "Cambiar versión beta",
    "options.beta.confirm.message": "¿Cerrar esta beta y reiniciar la PR n.º {pr} en el SHA {sha}?",
    "options.beta.error.title": "Versión beta no disponible",
    "options.beta.error.message": (
        "Esta versión local está incompleta o ya no se puede verificar su origen. Prepare otra "
        "prueba local de esta PR."
    ),
    "options.beta.diagnostic": "DIAGNÓSTICO DE LA BETA",
    "options.beta.diagnostic.help": (
        "Reinicie una sesión privada para reproducir un fallo y exporte un ZIP local. Revíselo "
        "antes de compartirlo. No incluye ningún PDF."
    ),
    "options.beta.diagnostic.status.none": "No hay sesiones de diagnóstico disponibles.",
    "options.beta.diagnostic.status.active": (
        "Sesión de diagnóstico activa. Reproduzca el fallo y exporte el informe."
    ),
    "options.beta.diagnostic.status.available": (
        "El informe de la última sesión está listo para exportar."
    ),
    "options.beta.diagnostic.status.abnormal": (
        "La última sesión se cerró de forma inesperada. Su informe está disponible."
    ),
    "options.beta.diagnostic.start": "REINICIAR EN MODO DIAGNÓSTICO",
    "options.beta.diagnostic.export": "EXPORTAR ÚLTIMO INFORME",
    "options.beta.diagnostic.zip_filter": "Archivo ZIP (*.zip)",
    "options.beta.diagnostic.confirm.title": "Iniciar diagnóstico de la beta",
    "options.beta.diagnostic.confirm.message": (
        "¿Cerrar esta ventana y reiniciar la misma PR y el mismo SHA con un registro local "
        "privado y limitado?"
    ),
    "options.beta.diagnostic.exported.title": "Informe de diagnóstico exportado",
    "options.beta.diagnostic.exported.message": (
        "Se creó el informe {name}. Revíselo antes de adjuntarlo."
    ),
    "options.beta.diagnostic.error.title": "Diagnóstico no disponible",
    "options.beta.diagnostic.error.message": (
        "No se pudo iniciar ni exportar la sesión de diagnóstico. Compruebe que la beta sigue "
        "completa y elija otro nombre de archivo."
    ),
    "diagnostic.previous_crash.title": "Hay un diagnóstico de la beta",
    "diagnostic.previous_crash.message": (
        "La última sesión de diagnóstico se cerró de forma inesperada. Su informe sigue "
        "disponible en Ajustes > Diagnóstico de la beta."
    ),
    "options.privacy": "PRIVACIDAD LOCAL",
    "options.remember_open_documents": "RECORDAR DOCUMENTOS ABIERTOS",
    "options.remember_open_documents.help": (
        "Desactivado por defecto. Al activarlo se guardan las rutas locales, los nombres de las "
        "sesiones y la selección. El contenido de los PDF queda fuera. La reapertura al iniciar "
        "se configura aparte."
    ),
    "options.history.recent": "Recordar las rutas de los últimos 10 PDF abiertos",
    "options.history.operations": "Recordar las últimas 10 operaciones completadas",
    "options.history.help": (
        "Los PDF recientes proceden del lector. Las operaciones indican la herramienta, la fecha "
        "y la hora, sin nombres de archivo. Las listas son locales y aparecen en Inicio. "
        "Desmarque una opción y aplique el cambio para vaciar su lista."
    ),
    "options.neutral_names": "Proponer nombres de salida neutros",
    "options.neutral_names.help": (
        "Las copias se llaman, por ejemplo, document.pdf o document_page-1.jpg. Puede cambiar el "
        "nombre. Al reemplazar un PDF se conserva su nombre original. Esta opción no oculta el "
        "contenido ni los metadatos."
    ),
    "options.clear_local_data": "BORRAR DATOS LOCALES",
    "options.clear_local_data.confirm.title": "Borrar datos locales",
    "options.clear_local_data.confirm.message": (
        "¿Borrar las rutas guardadas, la carpeta de salida predeterminada, la última carpeta "
        "abierta, el historial del selector, la posición y el tamaño de la ventana y la caché de "
        "actualizaciones? Se vaciarán y desactivarán las listas de PDF recientes y operaciones. "
        "Los PDF seguirán intactos."
    ),
    "options.close": "CERRAR",
    "options.apply": "APLICAR",
    "options.restart_required.title": "Es necesario reiniciar",
    "options.restart_required.message": (
        "Se guardó el idioma. Reinicie PriveoPDF para aplicarlo en toda la aplicación."
    ),
    "about.title": "ACERCA DE",
    "about.tooltip": "Acerca de PriveoPDF",
    "about.product_promise": "Procesamiento local de PDF, sin subir archivos.",
    "about.no_account": "Sin cuentas ni nube.",
    "about.documents_stay": "Los documentos permanecen en este dispositivo.",
    "about.license": (
        "El código y el ejecutable oficial se distribuyen con la licencia Apache 2.0. Puede "
        "usarlos, modificarlos y redistribuirlos según sus términos."
    ),
    "about.third_party": "Los componentes de terceros conservan sus propias licencias.",
    "about.copyright": "Copyright © 2026 godlittleboi",
    "first_run.title": "CONFIGURACIÓN INICIAL",
    "first_run.subtitle": (
        "PriveoPDF procesa los PDF en este dispositivo. Las funciones locales no necesitan la nube."
    ),
    "first_run.language": "IDIOMA",
    "first_run.start": "EMPEZAR",
    "sidebar.collapse": "Contraer panel lateral",
    "sidebar.expand": "Expandir panel lateral",
    "sidebar.workspace": "DOCUMENTOS ABIERTOS",
    "sidebar.workspace.empty": "No hay PDF abiertos",
    "sidebar.workspace.tooltip": "Documentos abiertos",
    "workspace.use_with": "Usar con…",
    "workspace.use_with.placeholder": "Elegir una herramienta",
    "workspace.prefix": "Sesión",
    "workspace.new": "Nueva sesión local",
    "workspace.new.compact": "+",
    "workspace.limit_reached": "Límite alcanzado. Máximo de {max_count} sesiones locales.",
    "workspace.rename": "Cambiar nombre",
    "workspace.card.tooltip": (
        "Grupo de documentos abiertos. Haga doble clic para cambiar el nombre."
    ),
    "workspace.delete": "Eliminar sesión",
    "workspace.deleted": "Sesión eliminada. Los PDF siguen intactos.",
    "workspace.delete.last.title": "Sesión local",
    "workspace.delete.last.message": "No se puede eliminar la última sesión local.",
    "workspace.delete.confirm.title": "Eliminar sesión",
    "workspace.delete.confirm.message": (
        "¿Eliminar la sesión «{name}»? Los PDF permanecerán en el disco."
    ),
    "workspace.remove": "Quitar de documentos abiertos",
    "workspace.removed": "Se quitó de documentos abiertos. El archivo original sigue intacto.",
    "workspace.remove.busy.title": "Documentos abiertos",
    "workspace.remove.busy.message": (
        "Una operación local está usando este PDF. Espere a que termine para quitarlo de los "
        "documentos abiertos."
    ),
    "workspace.restore.missing": "Archivos recientes no encontrados que se han omitido · {count}",
    "sidebar.workspace.compact": "Docs",
    "sidebar.workspace.compact_single": "Doc",
    "sidebar.workspace.show_tooltip": "Mostrar documentos abiertos",
    "sidebar.options.compact": "Ajustes",
    "sidebar.community": "AYUDA",
    "sidebar.community.compact": "Ayuda",
    "sidebar.community.tooltip": "Abrir la ayuda instalada sin conexión.",
    "community.title": "Ayuda",
    "community.description": (
        "Consulte la ayuda incluida en esta versión. Estas páginas funcionan sin conexión y no "
        "envían datos."
    ),
    "community.page_label": "PÁGINA",
    "community.offline_copy": "COPIA INSTALADA — SIN CONEXIÓN",
    "community.portal_note": (
        "Una futura web de la comunidad podría ofrecer una copia actualizada, comentarios y un "
        "catálogo de complementos. Abrirla requerirá una acción explícita para conectarse."
    ),
    "community.unavailable": "# Página no disponible\n\nFalta esta página en la instalación.",
    "community.link.external_blocked": (
        "Enlace externo bloqueado. La ayuda sin conexión no abre direcciones de red."
    ),
    "community.link.invalid": (
        "Enlace rechazado. La ruta sale de la ayuda instalada o no corresponde a un archivo "
        "Markdown válido."
    ),
    "community.link.unavailable": "No se encontró la página en la ayuda instalada.",
    "sidebar.local.tooltip": (
        "PRIVACY BY DESIGN\nSin cuentas ni nube. Los documentos permanecen en este dispositivo."
    ),
    "nav.dashboard.compact": "Inicio",
    "nav.dashboard.tooltip": "Inicio",
    "pending.badge": "PRÓXIMAMENTE",
    "pending.local_message": "Esta herramienta no está disponible en esta versión.",
    "local.badge": "PRIVACY BY DESIGN",
    "local.note": "Sin cuentas ni nube. Los documentos permanecen en este dispositivo.",
    "local.badge_unisolated": "SIN AISLAMIENTO",
    "local.note_unisolated": (
        "Modo de desarrollo. El proceso no está aislado del sistema. No lo use con documentos "
        "reales."
    ),
    "dashboard.tools.available": "HERRAMIENTAS DISPONIBLES",
    "dashboard.open_files": "ABRIR PDF",
    "dashboard.open_files.tooltip": "Elija uno o varios PDF de este dispositivo.",
    "dashboard.recent": "PDF recientes",
    "dashboard.operations": "Operaciones",
    "dashboard.history.empty": "Lista vacía",
    "dashboard.history.clear": "Vaciar lista",
    "dashboard.recent.missing": "No se encontró el PDF. Compruebe su ubicación.",
    "dashboard.search.placeholder": "Buscar herramientas disponibles",
    "dashboard.search.accessible": "Buscar una herramienta disponible",
    "dashboard.planned.show": "VER FUNCIONES PREVISTAS",
    "dashboard.planned.show.tooltip": (
        "Mostrar las funciones previstas que aún no están disponibles."
    ),
    "dashboard.planned.hide": "OCULTAR FUNCIONES PREVISTAS",
    "dashboard.planned.hide.tooltip": "Ocultar las funciones previstas.",
    "dashboard.planned.intro": (
        "Estas mejoras están previstas. Algunas funciones básicas ya están disponibles en las "
        "herramientas siguientes."
    ),
    "dashboard.planned.stage.planned": "previsto",
    "dashboard.planned.stage.later": "más adelante",
    "dashboard.planned.item": "{title} — {stage}. {description}",
    "dashboard.ready.single_title": "PDF LISTO",
    "dashboard.ready.multi_title": "{count} PDF LISTOS",
    "dashboard.ready.recommended_action": "ACCIÓN RECOMENDADA",
    "dashboard.ready.selected_file": "seleccionado",
    "dashboard.ready.page_count_one": "1 página",
    "dashboard.ready.page_count_many": "{count} páginas",
    "dashboard.ready.add_files": "AÑADIR PDF",
    "dashboard.ready.add_files.tooltip": "Añadir un PDF local a los documentos abiertos.",
    "dashboard.group.organize_pdf": "ORGANIZAR PDF",
    "dashboard.group.optimize_pdf": "OPTIMIZAR PDF",
    "dashboard.group.convert_to_pdf": "CONVERTIR A PDF",
    "dashboard.group.convert_from_pdf": "CONVERTIR DESDE PDF",
    "dashboard.group.edit_pdf": "EDITAR PDF",
    "dashboard.group.security_pdf": "SEGURIDAD DEL PDF",
    "dashboard.group.intelligence_pdf": "ANÁLISIS DE PDF",
    "dashboard.home.heading": "Herramientas PDF",
    "dashboard.home.select": "Seleccionar PDF",
    "dashboard.home.drop": "o arrástralos aquí",
    "dashboard.home.all": "Todas",
    "dashboard.home.organize": "Organizar",
    "dashboard.home.edit": "Editar",
    "dashboard.home.convert": "Convertir",
    "dashboard.home.optimize": "Optimizar",
    "dashboard.home.security": "Proteger",
    "dashboard.home.search": "Buscar una herramienta",
    "dashboard.home.none": "No se encontraron herramientas",
    "dashboard.home.clear": "Ver todas las herramientas",
    "dashboard.home.word_to_pdf": "Word a PDF",
    "dashboard.home.excel_to_pdf": "Excel a PDF",
    "dashboard.home.powerpoint_to_pdf": "PowerPoint a PDF",
    "dashboard.caption.view": "Leer, ampliar y buscar una palabra",
    "dashboard.caption.merge": "Unir varios PDF en un solo archivo",
    "dashboard.caption.split": "Dividir el PDF en varios archivos",
    "dashboard.caption.remove": "Quitar las páginas que sobran",
    "dashboard.caption.extract": "Guardar solo las páginas elegidas",
    "dashboard.caption.reorder": "Arrastrar las páginas para ordenarlas",
    "dashboard.caption.insert": "Añadir páginas de otro PDF",
    "dashboard.caption.blank_page": "Elegir el tamaño y la posición",
    "dashboard.caption.rotate": "Girar o recortar las páginas",
    "dashboard.caption.scan_to_pdf": "Escanear documentos de papel",
    "dashboard.caption.create_from_pages": "Combinar varias acciones en un paso",
    "dashboard.caption.compress": "Reducir o reparar un archivo",
    "dashboard.caption.ocr_pdf": "Buscar texto en páginas escaneadas",
    "dashboard.caption.create_pdf": "Crear un PDF con fotos o texto",
    "dashboard.caption.word_to_pdf": "Guardar un documento de Word",
    "dashboard.caption.powerpoint_to_pdf": "Exportar diapositivas de PowerPoint",
    "dashboard.caption.excel_to_pdf": "Elegir qué hojas de Excel exportar",
    "dashboard.caption.html_to_pdf": "Convertir una página web guardada",
    "dashboard.caption.convert_pdf": "Exportar a Word, Excel o imágenes",
    "dashboard.caption.edit_pdf": "Escribir, anotar y añadir imágenes",
    "dashboard.caption.pdf_forms": "Rellenar o añadir campos al PDF",
    "dashboard.caption.unlock_pdf": "Quitar una contraseña conocida",
    "dashboard.caption.protect": "Proteger el PDF con contraseña",
    "dashboard.caption.sign_pdf": "Firmar a mano o con un certificado",
    "dashboard.caption.redact_pdf": "Borrar los datos confidenciales",
    "dashboard.caption.watermark": "Añadir texto o números de página",
    "dashboard.caption.compare_pdf": "Ver diferencias entre dos PDF",
    "dashboard.caption.share_check": "Detectar información oculta",
    "dropzone.title": "SUELTE AQUÍ SUS PDF",
    "dropzone.single_title": "SUELTE AQUÍ UN PDF",
    "dropzone.subtitle": "o",
    "dropzone.single_subtitle": "o elija un archivo local",
    "dropzone.browse": "EXAMINAR",
    "dropzone.accepted": "PDF añadidos localmente · {count}",
    "dropzone.rejected": "Solo se admiten archivos PDF.",
    "pdf_input.empty_single": "Suelte aquí un PDF o búsquelo en este dispositivo",
    "pdf_input.empty_multi": "Suelte aquí sus PDF o búsquelos en este dispositivo",
    "pdf_input.dialog_single": "Elegir un PDF",
    "pdf_input.dialog_multi": "Elegir archivos PDF",
    "pdf_input.change_pdf": "CAMBIAR PDF",
    "pdf_input.add_pdf": "AÑADIR PDF",
    "source.protected": "Este PDF está protegido con contraseña.",
    "source.protected_named": "«{name}» está protegido con contraseña.",
    "source.unsupported": (
        "Este PDF está cifrado con un certificado u otro sistema, sin contraseña. "
        "Si tiene la clave P12 o PFX, descifre una copia: Más → Cifrado con certificado."
    ),
    "source.unsupported_named": (
        "«{name}» está cifrado con un certificado u otro sistema, sin contraseña. "
        "Si tiene la clave P12 o PFX, descifre una copia: Más → Cifrado con certificado."
    ),
    "source.invalid": "El PDF es ilegible o está dañado.",
    "source.invalid_named": "«{name}» es ilegible o está dañado.",
    "source.not_protected": "Este PDF no está protegido. No hace falta desbloquearlo.",
    "source.unlock": "DESBLOQUEAR PDF",
    "source.checking": "Comprobando el PDF…",
    "source.signed": (
        "El PDF lleva una firma digital. La operación la invalidaría. Solo se puede crear una "
        "copia sin firma. El original se conserva intacto."
    ),
    "source.signed_choice": "Crear una copia sin firma",
    "source.signed_help": (
        "La copia perderá la firma digital del original. Las firmas visibles quedarán como "
        "imágenes."
    ),
    "source.reopen": (
        "El PDF ha cambiado. Vuelva a abrirlo para comprobar su firma antes de continuar."
    ),
    "source.signed_blocker": "Marque «Crear una copia sin firma» para continuar.",
    "workspace.document_not_added": "No se pudo añadir este PDF a los documentos abiertos.",
    "workspace.full": (
        "Sesión llena ({limit} documentos). PDF no añadidos a los documentos abiertos: {count}."
    ),
    "nav.dashboard": "INICIO",
    "tool.view.title": "VER PDF",
    "tool.view.description": "Abra y lea un PDF local sin modificarlo.",
    "tool.merge.title": "UNIR PDF",
    "tool.merge.description": "Combine varios PDF en un archivo.",
    "tool.split.title": "DIVIDIR PDF",
    "tool.split.description": (
        "Cree varios PDF por grupos, intervalos, cada N páginas o con una página por archivo."
    ),
    "tool.extract.title": "EXTRAER PÁGINAS",
    "tool.extract.description": "Cree un PDF con las páginas seleccionadas en el orden elegido.",
    "tool.reorder.title": "REORDENAR PÁGINAS",
    "tool.reorder.description": "Cambie el orden de las páginas de un PDF.",
    "tool.insert_pages.title": "INSERTAR PÁGINAS",
    "tool.insert_pages.description": "Inserte las páginas elegidas de otro PDF.",
    "tool.blank_page.title": "AÑADIR PÁGINA EN BLANCO",
    "tool.blank_page.description": "Añada una página en blanco configurable a una copia del PDF.",
    "tool.blank_page.subtitle": "Elija el tamaño, la orientación y la posición de la página nueva.",
    "tool.insert_pages.subtitle": (
        "Elija dos PDF, las páginas que desea importar y su posición en el documento."
    ),
    "tool.rotate.title": "GIRAR PÁGINAS",
    "tool.rotate.description": "Gire las páginas o recorte los márgenes del PDF.",
    "tool.remove.title": "ELIMINAR PÁGINAS",
    "tool.remove.description": "Cree un PDF sin las páginas seleccionadas.",
    "tool.compose_pdf.title": "COMPONER PDF",
    "tool.compose_pdf.description": (
        "Combine unión, selección de páginas, giro, numeración y compresión."
    ),
    "tool.scan_to_pdf.title": "ESCANEAR A PDF",
    "tool.scan_to_pdf.description": (
        "Escanee páginas con un escáner USB local y guárdelas en un PDF."
    ),
    "tool.compress.title": "COMPRIMIR PDF",
    "tool.compress.description": "Reduzca el tamaño de un PDF o intente reparar su índice.",
    "tool.ocr_pdf.title": "RECONOCER TEXTO (OCR)",
    "tool.ocr_pdf.description": "Busque y seleccione texto en un PDF escaneado.",
    "tool.create_pdf.title": "CREAR PDF",
    "tool.create_pdf.description": (
        "Combine imágenes JPG o PNG o importe un documento de texto, hoja de cálculo o "
        "presentación."
    ),
    "create.drop": "Suelte aquí sus archivos",
    "create.formats": (
        "Imágenes JPG o PNG, o un solo archivo TXT, DOCX, ODT, HTML, XLSX, ODS, PPTX u ODP."
    ),
    "create.choose": "Elija los archivos que desea convertir",
    "create.filter": (
        "Imágenes o documentos (*.jpg *.jpeg *.png *.txt *.docx *.odt *.html *.htm *.xlsx *.ods "
        "*.pptx *.odp *.JPG *.JPEG *.PNG *.TXT *.DOCX *.ODT *.HTML *.HTM *.XLSX *.ODS *.PPTX *.ODP)"
    ),
    "create.add": "AÑADIR IMÁGENES",
    "create.clear": "QUITAR TODO",
    "create.order": "Archivos en orden de página",
    "create.margin": "Márgenes",
    "create.mm": " mm",
    "create.auto": "Automática",
    "create.text": (
        "El texto UTF-8 se reparte entre las páginas. La orientación automática usa páginas "
        "verticales para el texto."
    ),
    "create.slides": (
        "Una página por diapositiva visible. Se reorganizan el texto y las imágenes JPG o PNG, "
        "sin notas ni animaciones. Pueden aparecer elementos ocultos. Revise el PDF."
    ),
    "create.sheet": (
        "Cuadrícula con los valores guardados, sin recalcular. Las fechas e importes pueden "
        "aparecer como números sin formato. Revise los datos antes de compartirlos."
    ),
    "create.word": (
        "Texto, títulos, tablas sencillas e imágenes JPG o PNG en línea, sin encabezados, notas ni "
        "números de lista. Cambia el diseño y puede aparecer contenido oculto. Revise el PDF "
        "antes de compartirlo."
    ),
    "create.document": (
        "HTML local con estilos, tablas e imágenes PNG o JPEG incrustadas en Base64. "
        "Los enlaces se convierten en texto. Se rechazan scripts e imágenes externas."
    ),
    "html.drop": "Elegir un archivo HTML",
    "html.formats": "Un archivo .html o .htm en UTF-8",
    "html.filter": "HTML (*.html *.htm *.HTML *.HTM)",
    "cert.visual": "Dibujar o importar una firma sin certificado",
    "create.error.create_invalid_document": (
        "Documento vacío o no admitido. Revise el formato y los valores guardados."
    ),
    "create.error.create_unread_text": (
        "Una parte del texto (cuadro de texto, SmartArt, gráfico u objeto insertado, campo de "
        "formulario, tabla anidada, ecuación o símbolo) no se puede incluir aquí. "
        "Use Word a PDF o PowerPoint a PDF."
    ),
    "create.action": "CREAR PDF",
    "create.progress": "Creando el PDF…",
    "create.invalid": "Elija hasta {count} imágenes JPG o PNG o un solo documento.",
    "create.error.create_invalid_image": (
        "Compruebe que cada imagen sea un JPG o PNG legible, sin animación y con la extensión "
        "correcta."
    ),
    "create.error.create_invalid_text": (
        "Use caracteres de Europa occidental y guarde el texto plano en UTF-8. Para un documento "
        "de Word o PowerPoint, use Word a PDF o PowerPoint a PDF."
    ),
    "create.error.create_limit": (
        "Se superó el límite de tamaño. Pruebe con un documento más pequeño o menos imágenes."
    ),
    "create.error.generic": "No se pudo crear el PDF. Revise los archivos y la carpeta de salida.",
    "output.suffix.create_pdf": "_creado",
    "tool.word_to_pdf.title": "DOC/DOCX/ODT A PDF",
    "tool.word_to_pdf.description": "Convierta un documento con sus estilos, tablas e imágenes.",
    "tool.powerpoint_to_pdf.title": "PPT/PPTX/ODP A PDF",
    "tool.powerpoint_to_pdf.description": (
        "Conserve la disposición del texto y de las imágenes de las diapositivas visibles."
    ),
    "tool.excel_to_pdf.title": "XLS/XLSX/ODS A PDF",
    "tool.excel_to_pdf.description": (
        "Elija las hojas que desea exportar con su diseño de impresión."
    ),
    "tool.html_to_pdf.title": "HTML A PDF",
    "tool.html_to_pdf.description": (
        "Convierta un archivo HTML local con títulos, listas, estilos y tablas."
    ),
    "tool.watermark.title": "MARCA DE AGUA",
    "tool.watermark.description": (
        "Añada una marca de agua o números de página y verifique el resultado en cada página."
    ),
    "tool.edit_pdf.title": "EDITAR PDF",
    "edit.image": "Imagen o firma",
    "edit.logo": "Marca de agua con imagen",
    "edit.logo_limit": "Las marcas de agua con imagen admiten hasta 500 páginas.",
    "edit.choose": "Elegir una imagen…",
    "edit.filter": "Imágenes (*.jpg *.jpeg *.png *.JPG *.JPEG *.PNG)",
    "edit.image_help": (
        "Trace un marco en la página. Las firmas importadas son imágenes sin certificado."
    ),
    "edit.logo_help": (
        "Trace un marco. Se añadirá a cada página una marca de agua translúcida que se puede "
        "quitar."
    ),
    "edit.invalid_image": "Elija una imagen JPG o PNG legible y sin animación.",
    "edit.loading": "Cargando imagen…",
    "edit.action": "Guardar una copia",
    "edit.text": "Texto",
    "edit.note": "Nota",
    "edit.stamp": "Sello",
    "edit.pen": "Dibujo a mano alzada",
    "edit.signature": "Firma dibujada",
    "edit.box": "Rectángulo",
    "edit.oval": "Elipse",
    "edit.arrow": "Flecha",
    "edit.highlight": "Resaltador",
    "edit.cover": "Máscara blanca",
    "edit.select": "Seleccionar y mover",
    "edit.undo": "Deshacer",
    "edit.redo": "Rehacer",
    "edit.remove": "Quitar",
    "edit.mode": "Herramienta de edición",
    "edit.ink": "Color",
    "edit.size": "Tamaño en puntos",
    "edit.label": "Texto que se añadirá a la página",
    "edit.marks": "Anotaciones en el PDF",
    "edit.units": " pt",
    "edit.list": "Anotaciones ({count})",
    "edit.item": "{n} · {kind} · página {page}",
    "edit.black": "Negro",
    "edit.blue": "Azul",
    "edit.green": "Verde",
    "edit.red": "Rojo",
    "edit.yellow": "Amarillo",
    "edit.white": "Blanco",
    "edit.auto": "Borradores automáticos…",
    "edit.auto.choose": "Elija una carpeta para los dos últimos borradores PDF de este documento",
    "edit.auto.ready": (
        "Las dos últimas copias con sus anotaciones se guardan en {folder}. Permanecen en el disco."
    ),
    "edit.auto.wait": "Guardando borrador…",
    "edit.auto.done": "Borrador guardado en {folder}. Se conservan las dos últimas copias.",
    "edit.auto.error": "No se guardó el borrador. Revise la carpeta y las anotaciones.",
    "edit.auto.kept": "Copia guardada en {folder}. Queda un borrador anterior en el disco.",
    "edit.flatten": "Aplanar mis anotaciones",
    "edit.ready": "Ctrl + rueda para ampliar. El original se conserva intacto.",
    "edit.replace_text": "Editar texto original",
    "edit.find_text": "Texto exacto que se reemplazará",
    "edit.new_text": "Texto nuevo",
    "edit.preview_text": "Comprobar el cambio",
    "edit.original_help": (
        "Un fragmento por copia. Seleccione y copie el texto de la izquierda o escríbalo "
        "exactamente. Revise el diseño antes de guardar."
    ),
    "edit.replace_required": (
        "Escriba el fragmento exacto y un texto distinto (hasta 160 caracteres occidentales en "
        "cada campo)."
    ),
    "edit.replace_check": "Compruebe el cambio antes de guardar la copia.",
    "edit.replace_ready": "Vista previa de la copia. Revise la línea y el espaciado.",
    "edit.error.text_missing": (
        "El texto no se encontró o está fragmentado. Revise la página, los espacios y las "
        "mayúsculas."
    ),
    "edit.error.text_ambiguous": (
        "Hay varias coincidencias en esta página. Elija un fragmento más preciso."
    ),
    "edit.error.text_unsupported": (
        "Fuente, codificación o diseño incompatibles. Pruebe con otro fragmento."
    ),
    "edit.error.text_unverified": (
        "No se pudo verificar el texto o su aspecto. Pruebe con un fragmento más corto."
    ),
    "edit.empty": "Añada una anotación en la página para crear una copia.",
    "edit.too_small": ("El texto no cabe: amplíe su cuadro, acórtelo, reduzca su tamaño o súbalo."),
    "edit.click": "Escriba el texto y pulse en la página o trace un marco.",
    "edit.place": "Centrar",
    "edit.select_help": (
        "Mueva con las flechas o arrastrando. Cambie el tamaño con Mayús + flechas o arrastre la "
        "esquina inferior derecha."
    ),
    "edit.drag": "Pulse y arrastre sobre la página para dibujar.",
    "edit.cover_help": (
        "La máscara blanca oculta contenido que se puede recuperar. Para eliminar información, "
        "use Censurar PDF."
    ),
    "edit.signature_help": (
        "Dibuje en la página. Es una marca visual sin certificado ni prueba de identidad."
    ),
    "edit.limit": "Se alcanzó el límite. Guarde una copia antes de continuar.",
    "edit.text_needed": "Haga clic en la página y escriba.",
    "edit.signed": "Este PDF firmado no admite anotaciones aquí.",
    "edit.error.generic": (
        "No se pudo guardar la copia. Revise el PDF y las anotaciones y vuelva a intentarlo."
    ),
    "search.edit": (
        "borrador autoguardado "
        "reemplazar corregir anotar anotación texto resaltar dibujo sello flecha firma manuscrita "
        "nota comentario logotipo imagen marca de agua"
    ),
    "output.suffix.edit_pdf": "_anotado",
    "tool.edit_pdf.description": "Corrija texto sencillo o añada anotaciones a una copia.",
    "tool.pdf_forms.title": "FORMULARIOS PDF",
    "tool.pdf_forms.description": "Rellene o añada campos y guarde una copia editable o aplanada.",
    "tool.unlock_pdf.title": "DESBLOQUEAR PDF",
    "tool.unlock_pdf.description": "Desbloquee un PDF con una contraseña conocida.",
    "tool.protect.title": "PROTEGER PDF",
    "tool.protect.description": (
        "Proteja con contraseña, firme con certificado o verifique una firma."
    ),
    "tool.sign_pdf.title": "FIRMAR PDF",
    "tool.sign_pdf.description": (
        "Firme con un certificado, compruebe una firma o dibuje una firma visible."
    ),
    "tool.redact_pdf.title": "CENSURAR PDF",
    "tool.redact_pdf.description": (
        "Cubra zonas de negro y elimine su contenido. Obtendrá una fotocopia verificada, sin "
        "texto ni objetos ocultos."
    ),
    "compare.structure": "Estructura",
    "compare.drop": "Suelte uno o dos PDF",
    "compare.item": "Elemento",
    "compare.count": "Número de páginas",
    "compare.scope": (
        "Diferencias en estos indicadores · {count}. Se excluyen los valores de las propiedades y "
        "el contenido de los adjuntos."
    ),
    "compare.incomplete": "Revisión incompleta. No se pueden comparar las estructuras.",
    "compare.reload": "El documento cambió. Vuelva a abrir ambos archivos.",
    "compare.earlier": "Cambio anterior",
    "compare.later": "Cambio siguiente",
    "compare.pixel_count": "{count} píxeles modificados",
    "compare.zone": " · Zona {current}/{total} · x {x}, y {y} · {width} x {height} px",
    "compare.change": "Cambio {current}/{total} · {kind}",
    "compare.lines": " · línea {a} a la izquierda, línea {b} a la derecha",
    "compare.added": "Añadido",
    "compare.removed": "Eliminado",
    "compare.replaced": "Sustituido",
    "compare.line": " (primer cambio en la línea {line})",
    "compare.diff": "Mostrar cambios",
    "compare.diff_help": "A la derecha solo se muestran los píxeles que han cambiado",
    "compare.a": "Original",
    "compare.b": "Otra versión",
    "compare.pages": "{count} págs.",
    "compare.page": "Página que se comparará",
    "compare.prev": "Anterior",
    "compare.next": "Siguiente",
    "compare.text": "Mostrar texto",
    "compare.failed": (
        "No se puede leer la página. Revise la protección del PDF y el tamaño de página."
    ),
    "compare.loading": "Leyendo…",
    "compare.missing": "Falta esta página en la versión.",
    "compare.intro": "Elija dos PDF para comparar su aspecto y texto página por página.",
    "compare.equal": "La vista previa y las dimensiones de esta página coinciden",
    "compare.different": "La vista previa o las dimensiones de esta página difieren",
    "compare.same_text": "Los textos extraídos coinciden",
    "compare.changed_text": "Los textos extraídos difieren",
    "compare.empty": "Sin texto seleccionable",
    "search.rotate": "recortar recorte márgenes",
    "search.numbers": "numerar numeración paginación",
    "search.language": "detectar idioma",
    "search.bookmarks": "marcadores lectura imprimir impresión impresora",
    "tool.compare_pdf.title": "COMPARAR PDF",
    "tool.compare_pdf.description": "Compare dos PDF locales para ver las diferencias.",
    "tool.summarize_pdf_ai.title": "RESUMIR PDF CON IA",
    "tool.summarize_pdf_ai.description": (
        "Esta función de IA se oculta en Inicio hasta validar su uso local."
    ),
    "tool.translate_pdf_ai.title": "TRADUCIR PDF",
    "tool.translate_pdf_ai.description": (
        "Esta función de IA se oculta en Inicio hasta validar su uso local."
    ),
    "tool.hidden.title": "HERRAMIENTA RETIRADA DEL CATÁLOGO",
    "tool.hidden.description": "Esta herramienta antigua ya no aparece en el catálogo principal.",
    "tool_switcher.label": "Cambiar de herramienta",
    "tool_switcher.button": "HERRAMIENTAS",
    "tool_switcher.all": "Todas las herramientas",
    "viewer.previous": "PÁGINA ANTERIOR",
    "viewer.previous_short": "ANT.",
    "viewer.next": "PÁGINA SIGUIENTE",
    "viewer.next_short": "SIG.",
    "viewer.zoom_out": "ZOOM -",
    "viewer.zoom_in": "ZOOM +",
    "viewer.zoom_value.accessible": "Nivel de zoom",
    "viewer.zoom_value.tooltip": "Zoom actual · {percent}%.",
    "viewer.fit_menu": "AJUSTAR",
    "viewer.fit_menu.tooltip": "Elegir cómo ajustar la página al visor",
    "viewer.fit_page": "AJUSTAR PÁGINA",
    "viewer.fit_width": "AJUSTAR ANCHO",
    "viewer.no_pdf": "No hay ningún PDF en los documentos abiertos.",
    "viewer.loaded": "PDF abierto localmente · {name}",
    "viewer.load_error": "El lector no puede abrir este PDF.",
    "viewer.page_status": "Página {page} / {total}",
    "viewer.page_number.accessible": "Ir a la página",
    "viewer.page_number.prefix": "Página ",
    "viewer.page_number.tooltip": "Introduzca un número de página entre 1 y {total}.",
    "viewer.page_number.unavailable": "Abra un PDF para elegir una página.",
    "viewer.page_number.empty": "—",
    "button.back": "VOLVER",
    "button.home": "INICIO",
    "button.remove": "QUITAR",
    "button.up": "SUBIR",
    "button.down": "BAJAR",
    "button.duplicate_pages": "DUPLICAR",
    "button.insert_pages": "INSERTAR PÁGINAS",
    "button.blank_page": "AÑADIR PÁGINA EN BLANCO",
    "blank.loading": "{name} — leyendo páginas…",
    "blank.ready": "{name} — {pages}",
    "blank.format.custom": "Personalizado",
    "blank.label.format": "Formato",
    "blank.label.width": "Ancho",
    "blank.label.height": "Alto",
    "blank.label.orientation": "Orientación",
    "blank.label.position": "Posición",
    "blank.label.after_page": "Número de página",
    "blank.orientation.portrait": "Vertical",
    "blank.orientation.landscape": "Horizontal",
    "blank.position.start": "Al principio",
    "blank.position.after": "Después de la página",
    "blank.position.end": "Al final",
    "blank.effective": "Tamaño final · {width} \u00d7 {height} mm",
    "blank.error.incomplete": "Elija un PDF válido y un archivo de salida disponible.",
    "blank.progress": "Añadiendo la página en blanco en este dispositivo…",
    "blank.unit_mm": " mm",
    "button.choose_output": "ELEGIR DESTINO",
    "button.merge": "UNIR PDF",
    "button.choose_folder": "ELEGIR CARPETA",
    "button.clear": "BORRAR",
    "button.cancel": "Cancelar",
    "update.action.check": "BUSCAR ACTUALIZACIONES",
    "update.action.checking": "COMPROBANDO…",
    "update.action.up_to_date": "SOFTWARE ACTUALIZADO",
    "update.action.available": "ACTUALIZACIÓN DISPONIBLE",
    "button.extract": "CREAR EL NUEVO PDF",
    "button.remove_pages": "CREAR PDF SIN ESTAS PÁGINAS",
    "button.rotate": "GIRAR PÁGINAS",
    "button.rotate_left": "GIRAR A LA IZQUIERDA",
    "button.rotate_right": "GIRAR A LA DERECHA",
    "rotation.accessible.left": "Girar un cuarto de vuelta a la izquierda",
    "rotation.accessible.right": "Girar un cuarto de vuelta a la derecha",
    "button.reorder": "REORDENAR PDF",
    "button.split": "DIVIDIR EN VARIOS PDF",
    "label.page_ranges": "INTERVALOS DE PÁGINAS",
    "label.page_order": "ORDEN DE PÁGINAS",
    "label.rotation_angle": "ÁNGULO DE GIRO",
    "label.rotation_angle_short": "ÁNGULO",
    "label.rotation_target_short": "APLICAR A",
    "button.crop": "RECORTAR PÁGINAS",
    "output.suffix.crop": "_recortado",
    "rotation.mode.label": "MODO",
    "rotation.mode.rotate": "Girar",
    "rotation.mode.crop": "Recortar",
    "rotation.margin.left": "Izquierdo",
    "rotation.margin.top": "Superior",
    "rotation.margin.right": "Derecho",
    "rotation.margin.bottom": "Inferior",
    "rotation.crop_warning": "El recorte oculta los márgenes. Su contenido se conserva.",
    "rotation.required.margin": "Ajuste al menos un margen entre el 1 y el 45 %.",
    "rotate.error.crop_signed": "Para recortar páginas, elija un PDF sin firma digital.",
    "rotate.error.input_path_error": "El PDF cambió o no está disponible. Vuelva a abrirlo.",
    "rotation.target.all": "Todas las páginas",
    "rotation.target.active": "Página actual",
    "rotation.target.selected": "Páginas seleccionadas",
    "rotation.preview_unavailable": "Vista previa no disponible",
    "rotation.preview_loading": "Cargando vista previa…",
    "rotation.error.no_pdf": "Elija un PDF válido antes de iniciar la operación.",
    "rotation.error.no_output": "Elija un archivo de salida.",
    "rotation.error.invalid_angle": "Ángulo no admitido. Use 0, 90, 180 o 270.",
    "rotation.error.no_pages": "Elija al menos una página.",
    "rotation.required.angle": (
        "Pulse GIRAR A LA IZQUIERDA o GIRAR A LA DERECHA. A 0° las páginas no cambiarían."
    ),
    "tool.action.shortcut": "Pulse Ctrl+Intro para iniciar. Esc para volver.",
    "split.mode.label": "DIVIDIR",
    "split.mode.groups": "Por grupos (arrastrar y soltar)",
    "split.mode.ranges": "Por intervalos",
    "split.required.ranges": "Introduzca los intervalos, uno por archivo, por ejemplo 1-3,4-6.",
    "split.mode.every_n": "Cada N páginas",
    "split.mode.single_pages": "Una página por archivo",
    "split.size.label": "Páginas por archivo",
    "split.announce.one": "Se creará el archivo {names}",
    "split.announce.many": "Se crearán {count} archivos · {names}",
    "split.required.pages": "Un documento de una sola página no se puede dividir.",
    "split.required.distinct": "El intervalo {label} está repetido. Deje solo uno.",
    "split.required.parts": "Esta división copiaría todo el documento en un solo archivo.",
    "split.required.fewer_files": (
        "Esta división crearía {count} archivos; el máximo es {limit} a la vez. Ponga más páginas "
        "en cada archivo o elija «Por intervalos» para hacerlo en varias veces."
    ),
    "split.required.free_names": "«{name}» ya existe en la carpeta. Elija otra.",
    "merge.required.files": "Añada al menos dos PDF para continuar.",
    "merge.required.output": "Elija el archivo de salida para continuar.",
    "guidance.next.choose_output": "Elija el destino",
    "guidance.next.view_result": "Consulte el resultado",
    "merge.status.running": "Uniendo en este dispositivo…",
    "merge.error.no_files": "Elija al menos dos PDF para unirlos.",
    "merge.error.no_output": "Elija un archivo de salida antes de unir los PDF.",
    "merge.error.title": "No se pueden unir los PDF",
    "visual.source_pdf": "PDF ORIGINAL",
    "merge.row.pages_unknown": "Páginas…",
    "merge.row.remove": "Quitar {name} de la unión sin borrar el archivo",
    "visual.advanced_mode": "MODO AVANZADO",
    "visual.add_output_pdf": "+ Añadir PDF de salida",
    "visual.output_limit": "Máximo de {max_count} PDF de salida.",
    "visual.output_pdf_n": "PDF de salida {index}",
    "visual.extracted_pdf": "Nuevo PDF",
    "visual.drop_split": "Arrastre aquí las páginas en el orden deseado para el PDF.",
    "visual.drop_extract": (
        "Pulse o arrastre las páginas para añadirlas. Después puede reordenarlas."
    ),
    "visual.remove_from_output": "Quitar de esta salida",
    "visual.error.no_pdf": "Elija un PDF válido antes de iniciar la operación.",
    "visual.error.no_output": "Elija un archivo de salida.",
    "visual.error.no_output_dir": "Elija una carpeta de salida.",
    "visual.error.invalid_plan": "Elija páginas válidas antes de iniciar la operación.",
    "visual.error.remove_all": "No se pueden eliminar todas las páginas.",
    "visual.required.split": "Arrastre al menos una página a un PDF de salida.",
    "visual.required.extract": "Añada al menos una página al nuevo PDF.",
    "visual.required.remove": "Pulse las páginas que desea eliminar.",
    "visual.required.ranges": "Corrija los intervalos de páginas.",
    "reorder.required.pages": "El documento solo tiene una página. No hay nada que reordenar.",
    "reorder.required.change": (
        "Cambie el orden de al menos una página para evitar crear una copia idéntica."
    ),
    "page.reorder.help": (
        "Ejemplo 3,1,1,2,4-6. Incluya cada página original al menos una vez. Repita un número "
        "para duplicar la página."
    ),
    "insert.primary.title": "1. PDF PRINCIPAL",
    "insert.primary.empty": "Elija el PDF que recibirá las páginas nuevas.",
    "insert.source.title": "2. PDF PARA INSERTAR",
    "insert.source.empty": "Elija otro PDF y seleccione sus páginas.",
    "insert.document.loading": "{name} — leyendo páginas…",
    "insert.document.ready": "{name} — {pages}",
    "insert.position.title": "3. POSICIÓN DE INSERCIÓN",
    "insert.position.start": "Antes de la primera página",
    "insert.summary.empty": "Seleccione al menos una página del segundo PDF.",
    "insert.summary.start": "al principio",
    "insert.summary.after": "después de la página {page}",
    "insert.summary.ready": (
        "Se insertará la selección del segundo PDF ({pages}) {position}. El resultado tendrá "
        "{total} páginas."
    ),
    "insert.progress": "Insertando en este dispositivo…",
    "insert.success.message": "Los PDF originales se conservan intactos.",
    "insert.error.primary": "Elija un PDF principal válido.",
    "insert.error.source": "Elija un segundo PDF válido.",
    "insert.error.same_file": "Elija dos archivos PDF diferentes.",
    "insert.error.selection": "Seleccione al menos una página del segundo PDF.",
    "insert.error.position": "Elija una posición de inserción válida.",
    "insert.error.output": "Elija un archivo de salida.",
    "job.success.file_created": "Archivo creado · {name}",
    "tool.required.source": "Añada un PDF para empezar.",
    "tool.required.output": "Elija un archivo de salida.",
    "tool.required.valid_source": "Elija otro PDF.",
    "job.success.files_created": "{count} archivos creados",
    "job.success.details_folder": "en {folder}",
    "job.error.generic": "El proceso falló. No se creó ningún archivo.",
    "job.error.detail": "Detalle técnico · {code}",
    "job.error.invalid_pdf": "El PDF no es válido o está dañado. Elija otro.",
    "job.error.unsupported_encryption": (
        "Este PDF está cifrado con un certificado u otro sistema, sin contraseña. "
        "Si tiene la clave P12 o PFX, descifre una copia: Más → Cifrado con certificado."
    ),
    "job.error.encrypted_pdf": "El PDF está protegido con contraseña. Use Desbloquear PDF primero.",
    "job.error.wrong_password": (
        "Contraseña incorrecta. Compruebe que corresponde a este documento y vuelva a intentarlo."
    ),
    "job.error.input_path_error": "El archivo no existe o es ilegible. Elija otro PDF.",
    "job.error.invalid_page_selection": "La selección de páginas no es válida. Corríjala.",
    "job.error.invalid_page_order": "El orden de páginas no es válido. Corríjalo.",
    "job.error.invalid_split_plan": "La división solicitada no es válida. Corríjala.",
    "job.error.unsupported_pdf_feature": (
        "Este PDF usa una función no admitida. No se creó ningún archivo."
    ),
    "job.error.pdf_structure_too_complex": (
        "La estructura del PDF es demasiado grande para esta herramienta. No se creó ningún "
        "archivo."
    ),
    "job.error.output_write_error": (
        "No se puede guardar el archivo de salida. Elija otra ubicación."
    ),
    "job.error.dangerous_output": (
        "El destino ya existe o coincide con el original. Elija otro nombre."
    ),
    "job.error.user_cancelled": "Operación cancelada. No se creó ningún archivo.",
    "job.error.worker_timeout": "Se agotó el tiempo de procesamiento. No se creó ningún archivo.",
    "job.error.network_isolation_unavailable": (
        "El aislamiento de seguridad no está disponible en este sistema. No se procesó ningún "
        "documento."
    ),
    "output.none_file": "Sin archivo de salida",
    "output.none_dir": "Sin carpeta de salida",
    "output.panel.destination": "Destino del archivo",
    "output.panel.destination_dir": "Carpeta de destino",
    "output.change": "CAMBIAR…",
    "output.replace_input": "Reemplazar este PDF",
    "output.copy_help": "Se crea una copia por defecto. El PDF actual se conserva intacto.",
    "output.replace_help": (
        "Se conserva el archivo con su nombre. La versión anterior se reemplaza tras la "
        "confirmación y si el proceso termina correctamente."
    ),
    "size.bytes": "{value}\u00a0bytes",
    "size.kib": "{value}\u00a0KB",
    "size.mib": "{value}\u00a0MB",
    "size.gib": "{value}\u00a0GB",
    "output.dialog.file": "Elegir archivo de salida",
    "output.dialog.directory": "Elegir carpeta de salida",
    "output.suffix.merge": "_unido",
    "output.suffix.remove": "_paginas-eliminadas",
    "output.suffix.extract": "_extraido",
    "output.suffix.reorder": "_reordenado",
    "output.suffix.insert": "_paginas-insertadas",
    "output.suffix.blank_page": "_pagina-en-blanco",
    "output.suffix.rotate": "_girado",
    "output.suffix.compress": "_comprimido",
    "output.suffix.repair": "_reparado",
    "output.suffix.unlock_pdf": "_desbloqueado",
    "output.suffix.protect": "_protegido",
    "output.suffix.share_check": "_sin-metadatos",
    "output.suffix.share_photo": "_fotocopia",
    "output.suffix.share_clean": "_limpio",
    "output.suffix.copy_pdf": "_copia",
    "output.suffix.share_edit": "_metadatos",
    "output.suffix.ocr_pdf": "_con-texto",
    "output.suffix.redact_pdf": "_censurado",
    "output.suffix.watermark": "_marca-de-agua",
    "ocr.languages": "Idioma del texto escaneado",
    "ocr.detecting": "Detectando el idioma en una página…",
    "ocr.detected": "Idioma sugerido · {name}. Puede cambiarlo o añadir idiomas (hasta tres).",
    "ocr.languages_help": (
        "Marque los idiomas del documento (máximo tres). Solo se ofrecen los modelos instalados "
        "en este equipo."
    ),
    "ocr.languages_add": "Cada idioma nuevo aparecerá aquí al instalarse su modelo.",
    "ocr.add.button": "Añadir un idioma…",
    "ocr.add.title": "Añadir un idioma",
    "ocr.add.intro": (
        "Elija un idioma, copie la orden y péguela en un terminal. El sistema le pedirá la "
        "contraseña e instalará el modelo. PriveoPDF no realiza descargas."
    ),
    "ocr.add.search": "Buscar un idioma",
    "ocr.add.item": "{name} ({code})",
    "ocr.add.item_installed": "{name} ({code}) — instalado",
    "ocr.add.copy": "Copiar la orden",
    "ocr.add.choose": "Seleccione un idioma de la lista.",
    "ocr.add.already": "El idioma {name} ya está instalado.",
    "ocr.add.manual": "Orden para copiar: {command}",
    "ocr.add.copied": (
        "Orden copiada: {command}\nPéguela en un terminal. Esta ventana se actualizará en "
        "cuanto se instale el modelo."
    ),
    "ocr.add.done": "El idioma {name} ya está instalado y marcado. Puede cerrar esta ventana.",
    "ocr.language_missing": (
        "Modelo sin instalar. Ejecute en un terminal sudo apt install tesseract-ocr-{code}"
    ),
    "ocr.language_limit": "Máximo de tres idiomas por operación.",
    "ocr.help": (
        "Solo se procesan las páginas escaneadas. Las páginas con texto se conservan. El texto "
        "reconocido se añade de forma invisible para mantener el aspecto de las páginas."
    ),
    "ocr.required.models": (
        "No hay modelos OCR instalados. Ejecute en un terminal sudo apt install tesseract-ocr "
        "tesseract-ocr-spa"
    ),
    "ocr.required.language": "Marque al menos un idioma.",
    "ocr.action": "Reconocer texto",
    "ocr.batch.choose": "Elegir un lote de 2 a 50 PDF…",
    "ocr.batch.single": "Un solo PDF",
    "ocr.batch.action": "Reconocer texto por lotes",
    "ocr.batch.help": (
        "Elija de uno a tres idiomas. Los PDF se procesan uno a uno con todas sus páginas "
        "escaneadas. Si cancela o hay un error, se conservan las copias terminadas."
    ),
    "ocr.batch.count": "Elija de 2 a 50 PDF a la vez para el lote.",
    "ocr.batch.duplicate": "Un PDF aparece más de una vez. Elija archivos distintos.",
    "ocr.batch.signed": "Quite los PDF firmados del lote y procéselos por separado.",
    "ocr.batch.source": "Un PDF ha cambiado o no está disponible. Vuelva a seleccionar el lote.",
    "ocr.batch.collision": (
        "Un destino ya existe o no está disponible. Elija otra carpeta o vuelva a seleccionar el "
        "lote."
    ),
    "ocr.batch.again": "Elija otro lote para volver a empezar.",
    "ocr.batch.progress": "Reconociendo texto en el PDF {index} de {total}…",
    "ocr.batch.cancelled": (
        "Lote cancelado. Se conservaron las copias terminadas ({count}/{total})."
    ),
    "ocr.batch.finished": "Lote completado. Copias creadas ({count}/{total}).",
    "ocr.batch.skipped": "PDF omitido por cancelación.",
    "redact.action": "Censurar el PDF",
    "redact.areas.title": "Zonas que se cubrirán de negro",
    "redact.areas.count": "Zonas · {count}",
    "redact.areas.help": (
        "Trace un rectángulo en la página con el ratón. Se eliminará todo lo que quede debajo."
    ),
    "redact.areas.remove_last": "Quitar la última zona",
    "redact.areas.clear": "Borrar todo",
    "redact.required.areas": "Trace al menos una zona para cubrirla de negro.",
    "redact.required.too_many": "Máximo de {maximum} zonas por documento.",
    "redact.required.fresh": (
        "El archivo ha cambiado desde que se mostraron las páginas. Vuelva a cargarlo con Cambiar "
        "PDF."
    ),
    "redact.status.ready": (
        "Cada página de la copia será una imagen y el texto dejará de ser seleccionable. Para "
        "volver a buscar en él, use Reconocer texto (OCR)."
    ),
    "redact.result": (
        "Zonas censuradas · {areas} en {pages}. Se verificó que cada página es una imagen y que "
        "no queda texto."
    ),
    "redact.error.redaction_integrity": (
        "No se pudo verificar la censura. No se creó ningún archivo."
    ),
    "redact.error.redaction_area_invalid": (
        "Una zona está fuera de la página. Quítela y vuelva a trazarla."
    ),
    "redact.error.photocopy_limit": (
        "El PDF supera los límites de censura (hasta 500 páginas, tamaño A2 y una copia de 256 MB "
        "como máximo). No se creó ningún archivo."
    ),
    "redact.signed_help": (
        "La copia perderá la firma digital del original. Solo queda como imagen una firma "
        "visible creada con PriveoPDF; cúbrala si es necesario."
    ),
    "redact.error.photocopy_unsupported": (
        "No se puede reproducir fielmente un formulario o un elemento interactivo. Para un "
        "formulario, cree primero una copia aplanada con Formularios PDF. Si lo rechaza, "
        "imprímalo como PDF desde su lector habitual. No se creó ningún archivo."
    ),
    "redact.error.photocopy_integrity": (
        "No se pudo verificar la censura. No se creó ningún archivo."
    ),
    "redact.error.photocopy_renderer_unavailable": (
        "No se pudo ejecutar la censura con la protección de memoria de este equipo. No se creó "
        "ningún archivo."
    ),
    "redact.error.render_memory_unavailable": (
        "No se pudo ejecutar la censura con la protección de memoria de este equipo. No se creó "
        "ningún archivo. El documento también podría exceder los límites de procesamiento. "
        "Consulte Solución de problemas en Ayuda."
    ),
    "redact.error.render_memory_or_worker_failed": (
        "No se pudo ejecutar la censura con la protección de memoria de este equipo. No se creó "
        "ningún archivo. El documento también podría exceder los límites de procesamiento. "
        "Consulte Solución de problemas en Ayuda."
    ),
    "redact.error.share_signed": (
        "Este PDF lleva una firma digital. Debe elegir crear una copia sin firma para continuar. "
        "No se creó ningún archivo."
    ),
    "redact.error.share_integrity": (
        "El archivo cambió durante el proceso. No se creó ningún archivo."
    ),
    "redact.error.generic": (
        "Falló la censura o su verificación. No se creó ningún archivo. Revise también el destino."
    ),
    "watermark.action": "Marcar el PDF",
    "watermark.settings.title": "Marca de agua",
    "watermark.text.label": "Texto",
    "watermark.text.placeholder": "Ej. Copia para … — confidencial",
    "watermark.text.help": (
        "Hasta 120 caracteres en cada página. La vista previa de la izquierda muestra el resultado."
    ),
    "watermark.layout.label": "Disposición",
    "watermark.layout.diagonal": "Diagonal centrada",
    "watermark.layout.tiled": "Repetida por la página",
    "watermark.layout.numbers": "Números de página",
    "watermark.position.label": "Posición",
    "watermark.position.bottom_center": "Abajo, centro",
    "watermark.position.bottom_left": "Abajo, izquierda",
    "watermark.position.bottom_right": "Abajo, derecha",
    "watermark.position.top_center": "Arriba, centro",
    "watermark.position.top_left": "Arriba, izquierda",
    "watermark.position.top_right": "Arriba, derecha",
    "watermark.number_format": "Formato",
    "watermark.number": "Solo el número",
    "watermark.number_total": "Número / último (1/3)",
    "watermark.start": "Empezar en",
    "watermark.numbers.help": (
        "La numeración comienza en la primera página. Compruebe que el texto siga siendo legible."
    ),
    "watermark.numbers.result": "Numeración verificada en {pages}.",
    "watermark.strength.label": "Intensidad",
    "watermark.strength.light": "Suave",
    "watermark.strength.medium": "Media",
    "watermark.strength.strong": "Fuerte",
    "watermark.required.text": "Introduzca el texto de la marca de agua.",
    "watermark.required.text_invalid": (
        "El texto contiene un carácter no admitido. Use letras latinas, cifras y signos de "
        "puntuación habituales."
    ),
    "watermark.required.fresh": (
        "El archivo ha cambiado desde que se mostraron las páginas. Vuelva a cargarlo con Cambiar "
        "PDF."
    ),
    "watermark.status.ready": (
        "El texto se integra en cada página y sigue visible y seleccionable. Quitar la marca "
        "requiere volver a editar el PDF."
    ),
    "watermark.result": (
        "Marca de agua verificada en {pages}. El texto está presente y visible en cada página."
    ),
    "watermark.error.watermark_integrity": (
        "No se pudo verificar la marca de agua. No se creó ningún archivo."
    ),
    "watermark.error.watermark_text_invalid": (
        "El texto de la marca está vacío, es demasiado largo o contiene algún carácter no admitido."
    ),
    "watermark.error.watermark_limit": (
        "El PDF supera el límite de 500 páginas para la marca de agua. No se creó ningún archivo."
    ),
    "watermark.error.watermark_unsupported": (
        "El tamaño o el giro de una página impide añadir la marca de agua. No se creó ningún "
        "archivo."
    ),
    "watermark.error.photocopy_limit": (
        "Una página es demasiado grande para verificar la marca de agua. No se creó ningún archivo."
    ),
    "watermark.error.photocopy_integrity": (
        "No se pudo verificar la marca de agua. No se creó ningún archivo."
    ),
    "watermark.error.photocopy_renderer_unavailable": (
        "No se pudo verificar la marca de agua con la protección de memoria de este equipo. No se "
        "creó ningún archivo."
    ),
    "watermark.error.render_memory_unavailable": (
        "No se pudo verificar la marca de agua con la protección de memoria de este equipo. No se "
        "creó ningún archivo. El documento también podría exceder los límites de procesamiento. "
        "Consulte Solución de problemas en Ayuda."
    ),
    "watermark.error.render_memory_or_worker_failed": (
        "No se pudo verificar la marca de agua con la protección de memoria de este equipo. No se "
        "creó ningún archivo. El documento también podría exceder los límites de procesamiento. "
        "Consulte Solución de problemas en Ayuda."
    ),
    "watermark.error.share_signed": (
        "Este PDF lleva una firma digital. Debe elegir crear una copia sin firma para continuar. "
        "No se creó ningún archivo."
    ),
    "watermark.error.share_integrity": (
        "El archivo cambió durante el proceso. No se creó ningún archivo."
    ),
    "watermark.error.generic": (
        "Falló la marca de agua o su verificación. No se creó ningún archivo. Revise también el "
        "destino."
    ),
    "ocr.progress": "Reconociendo texto…",
    "ocr.quality": "Confianza OCR media {score}/100 · páginas por debajo de 70 para revisar {weak}",
    "ocr.result": (
        "Páginas con texto reconocido · {recognized} · Con texto previo, intactas · {present} · "
        "Sin texto detectado · {empty}"
    ),
    "ocr.result.selected": (
        "Páginas con texto reconocido · {recognized} · Intactas por tener texto o no haberse "
        "elegido · {present} · Sin texto detectado · {empty}"
    ),
    "ocr.advanced": "OPCIONES AVANZADAS",
    "ocr.pages": "Páginas para el OCR",
    "ocr.pages_placeholder": "Todas las páginas escaneadas",
    "ocr.pages_help": (
        "Deje el campo vacío para procesar todas las páginas escaneadas. También puede indicar "
        "números o intervalos, por ejemplo 1-50, 52. Las demás páginas no cambiarán. Si hay más "
        "de 50 páginas escaneadas, repita el proceso sobre la copia obtenida."
    ),
    "ocr.required.pages": "Corrija las páginas para el OCR, por ejemplo 1-50, 52.",
    "ocr.required.pages_bounds": "Las páginas para el OCR deben estar entre 1 y {count}.",
    "ocr.required.pages_many": "Puede elegir hasta {count} páginas.",
    "ocr.error.ocr_already_searchable_selected": (
        "Las páginas elegidas ya contienen texto. No se creó ningún archivo."
    ),
    "ocr.error.ocr_already_searchable": (
        "Todas las páginas contienen texto. Ya puede buscar en el PDF. No se creó ningún archivo."
    ),
    "ocr.error.ocr_no_eligible_pages": (
        "No se reconoció texto en las páginas escaneadas. Compruebe el idioma elegido y la "
        "nitidez del escaneo. No se creó ningún archivo."
    ),
    "ocr.error.ocr_limit": (
        "El PDF supera el límite del OCR local de 500 páginas totales y hasta 50 escaneadas en A4 "
        "(25 en A3, tamaño máximo A2). Elija menos páginas en Opciones avanzadas o divida el "
        "archivo con Dividir PDF. No se creó ningún archivo."
    ),
    "ocr.error.ocr_unsupported": (
        "Una página escaneada contiene una anotación, formulario o recorte que el OCR aún no "
        "admite. No se creó ningún archivo."
    ),
    "ocr.error.ocr_signed": (
        "Este PDF lleva una firma digital. Debe elegir crear una copia sin firma para continuar. "
        "No se creó ningún archivo."
    ),
    "ocr.error.ocr_model_missing": (
        "Falta un modelo de idioma elegido. Ejecute en un terminal sudo apt install "
        "tesseract-ocr-<código>. No se creó ningún archivo."
    ),
    "ocr.error.ocr_library_missing": (
        "El motor OCR Tesseract no está instalado. Ejecute en un terminal sudo apt install "
        "tesseract-ocr. No se creó ningún archivo."
    ),
    "ocr.error.ocr_native_error": "Falló el reconocimiento de texto. No se creó ningún archivo.",
    "ocr.error.ocr_integrity": "No se pudo verificar la copia con OCR. No se creó ningún archivo.",
    "ocr.error.worker_timeout": (
        "El OCR tardó más de treinta minutos. Elija menos páginas en Opciones avanzadas o divida "
        "el documento con Dividir PDF y vuelva a intentarlo. No se creó ningún archivo."
    ),
    "ocr.error.ocr_renderer_unavailable": (
        "No se pudo ejecutar el OCR con la protección de memoria de este equipo. No se creó "
        "ningún archivo. El documento también podría exceder los límites de procesamiento. "
        "Consulte Solución de problemas en Ayuda."
    ),
    "ocr.error.render_memory_unavailable": (
        "No se pudo ejecutar el OCR con la protección de memoria de este equipo. No se creó "
        "ningún archivo. El documento también podría exceder los límites de procesamiento. "
        "Consulte Solución de problemas en Ayuda."
    ),
    "ocr.error.render_memory_or_worker_failed": (
        "No se pudo ejecutar el OCR con la protección de memoria de este equipo. No se creó "
        "ningún archivo. El documento también podría exceder los límites de procesamiento. "
        "Consulte Solución de problemas en Ayuda."
    ),
    "ocr.error.generic": (
        "Falló el reconocimiento o su verificación. No se creó ningún archivo. Revise también el "
        "destino."
    ),
    "result.open_pdf": "ABRIR PDF",
    "result.open_folder": "ABRIR CARPETA",
    "result.continue_with": "CONTINUAR CON…",
    "job.running": "Procesando en este dispositivo…",
    "input.none_pdf": "Sin PDF seleccionado",
    "page_count.empty": "Páginas · —",
    "page_count.loading": "Leyendo páginas…",
    "page_count.value": "Páginas · {count}",
    "document.title": "DOCUMENTO",
    "document.empty.title": "No hay documentos abiertos",
    "document.empty.meta": "Abra un PDF local para entrar en la vista de documento.",
    "document.meta": "{pages} · {size}",
    "document.badge.selectable_text": "Texto detectado",
    "document.badge.selectable_text.tooltip": (
        "Se detectó texto extraíble en una muestra local del PDF."
    ),
    "document.badge.probable_scan.compact": "Posible escaneo",
    "document.badge.probable_scan.tooltip": (
        "El análisis local indica que probablemente se trata de un PDF escaneado."
    ),
    "document.badge.protected_pdf": "PDF protegido",
    "document.badge.restricted_pdf": "Restricciones de uso",
    "document.status.locked": "protegido",
    "document.badge.analysis_unavailable": "Análisis no disponible",
    "document.thumbnails": "PÁGINAS",
    "document.info.title": "DATOS DEL DOCUMENTO",
    "document.source_intact": "El original se conserva intacto. Las herramientas crean una copia.",
    "document.layout.hide_pages": "Ocultar páginas",
    "document.layout.show_pages": "Mostrar páginas",
    "document.layout.hide_info": "Ocultar datos del documento",
    "document.layout.show_info": "Mostrar datos del documento",
    "document.layout.reading_mode": "Modo de lectura",
    "document.layout.exit_reading": "Salir del modo de lectura",
    "document.layout.pages_compact": "PÁGINAS",
    "document.layout.info_compact": "INFO",
    "document.use_with.button": "USAR CON…",
    "document.use_with.tooltip": "Continuar con una herramienta disponible para este PDF",
    "document.more.button": "MÁS",
    "document.more.tooltip": "Modo de lectura, marcadores, exportación y ubicación del archivo",
    "print.title": "Imprimir",
    "print.help": (
        "Se preparará una copia en imágenes para el servicio de impresión local. Después, "
        "confirme la impresora. El servicio puede conservar el trabajo."
    ),
    "print.queue": "Impresora local",
    "print.empty": (
        "No se encontró una impresora USB o local compatible. Revise los ajustes del sistema y "
        "vuelva a abrir esta ventana."
    ),
    "print.first": "Desde la página",
    "print.last": "Hasta la página",
    "print.count": "Copias",
    "print.prepare": "Preparando páginas…",
    "print.wait": "Esperando confirmación…",
    "print.question": (
        "¿Imprimir las páginas {first} a {last} en {queue}? Copias solicitadas — {count}."
    ),
    "print.ok": "El servicio de impresión local aceptó el trabajo.",
    "print.cancel": "Impresión cancelada.",
    "print.unknown": "Estado desconocido. Revise la cola antes de volver a intentarlo.",
    "print.fail": "No se pudo imprimir. Revise el documento y la cola de impresión local.",
    "print.source": (
        "Revise el archivo. Use su lector habitual para imprimir formularios rellenados y archivos "
        "firmados, protegidos o demasiado grandes."
    ),
    "print.stale": "El archivo ha cambiado. Vuelva a abrir el documento.",
    "document.copy": "Exportar una copia",
    "document.copy_help": (
        "La copia local conserva todo el PDF, incluidos los metadatos, los adjuntos y la "
        "información oculta. Los marcadores de sesión se quedan en el lector. Para preparar el "
        "documento, use Revisar antes de compartir."
    ),
    "copy_pdf.error.input_path_error": (
        "El archivo ha cambiado o no está disponible. Vuelva a abrir el PDF antes de copiarlo."
    ),
    "document.bookmark.add": "Añadir marcador a esta página",
    "document.bookmark.remove": "Quitar el marcador de esta página",
    "document.bookmark.menu": "Marcadores de sesión ({count})",
    "document.bookmark.group": "Páginas {first} a {last}",
    "document.bookmark.clear": "Borrar los marcadores de este PDF",
    "document.bookmark.added": "Página {page} marcada para esta sesión.",
    "document.bookmark.removed": "Se quitó el marcador de la página {page}.",
    "document.bookmark.cleared": "Se borraron los marcadores de este PDF.",
    "document.open_folder": "ABRIR CARPETA",
    "document.open_folder.tooltip": "Abrir la carpeta que contiene el PDF original",
    "document.analysis.empty": "Análisis local pendiente.",
    "document.analysis.running": "Análisis local rápido en curso…",
    "document.analysis.unavailable": "Análisis no disponible para este archivo.",
    "document.scan_likelihood.unknown": "Tipo de documento desconocido.",
    "document.scan_likelihood.unknown.tooltip": (
        "El análisis local no pudo determinar si el PDF contiene texto extraíble."
    ),
    "document.scan_likelihood.low": "Se detectó texto en la muestra analizada.",
    "document.scan_likelihood.medium": "La muestra analizada podría ser un escaneo.",
    "document.scan_likelihood.high": "Probablemente es un documento escaneado.",
    "document.size.unknown": "Tamaño desconocido",
    "document.initial.invalid": "Archivo omitido. Abra un PDF local válido.",
    "document.initial.opened_first": (
        "Se recibieron varios PDF. Se abrió el primero y el resto quedó en Documentos abiertos."
    ),
    "thumbnails.load_more": "MOSTRAR MÁS MINIATURAS",
    "thumbnails.page_label": "Página {page}",
    "thumbnails.page_tooltip": "Página {page}",
    "thumbnails.loading": "cargando",
    "thumbnails.unavailable": "vista previa no disponible",
    "thumbnails.deleted": "ELIMINADA",
    "thumbnails.assigned": "ASIGNADA",
    "update.manual.tooltip": (
        "Conectarse una vez al servicio de versiones para buscar actualizaciones. No se envían "
        "documentos ni rutas locales."
    ),
    "update.manual.tooltip.checking": "Buscando una actualización.",
    "update.manual.tooltip.up_to_date": (
        "El programa está actualizado. Pulse para volver a comprobarlo."
    ),
    "update.manual.tooltip.update_available": (
        "Pulse para ver los cambios y la página oficial de descarga."
    ),
    "update.manual.tooltip.not_configured": (
        "Aún no hay ningún canal público de actualizaciones firmadas configurado."
    ),
    "update.consent.title": "Se necesita conexión a Internet",
    "update.consent.message": (
        "Buscar actualizaciones requiere conexión a Internet. ¿Desea continuar?"
    ),
    "update.consent.privacy": (
        "Solo se comprueba la versión de PriveoPDF. No se envían documentos ni rutas locales."
    ),
    "update.consent.accept": "SÍ, CONTINUAR",
    "update.consent.decline": "NO",
    "update.progress.title": "Buscando actualizaciones",
    "update.progress.message": "Comprobando la última versión de forma segura…",
    "update.result.up_to_date.title": "PriveoPDF está actualizado",
    "update.result.failed.title": "No se pudo comprobar",
    "update.result.open_page": "ABRIR LA PÁGINA DE DESCARGA",
    "update.state.checking": "Buscando actualizaciones.",
    "update.state.up_to_date": "No hay actualizaciones disponibles.",
    "update.state.update_available": "Hay una actualización disponible.",
    "update.state.not_verified": "No se han buscado actualizaciones.",
    "update.state.disabled": "Búsqueda de actualizaciones desactivada.",
    "update.state.not_configured": "Búsqueda de actualizaciones sin configurar.",
    "update.state.offline": "No se pueden buscar actualizaciones sin conexión.",
    "update.state.private_or_not_found": "El origen de la actualización no existe o es privado.",
    "update.state.no_release": "No se encontró una versión compatible.",
    "update.state.rate_limited": (
        "El servicio de actualización recibe demasiadas solicitudes desde su dirección de "
        "internet. Con una VPN, otras personas comparten esta dirección. Inténtelo más tarde."
    ),
    "update.state.rate_limited_minutes": (
        "El servicio de actualización recibe demasiadas solicitudes desde su dirección de "
        "internet. Con una VPN, otras personas comparten esta dirección. "
        "Inténtelo de nuevo en {minutes} min."
    ),
    "update.state.invalid_payload": "Respuesta de actualización no válida.",
    "update.state.https_required": "Origen de actualización rechazado. Se requiere HTTPS.",
    "update.state.host_not_allowed": "El servidor de actualización no está autorizado.",
    "update.state.private_address": "Dirección de red privada rechazada.",
    "update.state.credentials_not_allowed": "La URL no puede contener credenciales.",
    "update.state.port_not_allowed": "El puerto de red no está autorizado.",
    "update.state.redirect_not_allowed": "Redirección de actualización rechazada.",
    "update.state.response_too_large": "La respuesta de actualización es demasiado grande.",
    "update.state.invalid_content_type": "Tipo de respuesta de actualización no válido.",
    "update.state.invalid_signature": "Firma del manifiesto no válida.",
    "update.state.unknown_signing_key": "Clave de firma del manifiesto desconocida.",
    "update.state.signature_verifier_unavailable": "Verificación de firma no disponible.",
    "update.state.invalid_signing_key": "Clave de firma no válida.",
    "update.state.invalid_checksum": "Suma de comprobación del paquete no válida.",
    "update.state.checksum_mismatch": "La suma de comprobación del paquete no coincide.",
    "update.state.downgrade_refused": "Se rechazó una versión anterior.",
    "update.state.unsupported_manifest_schema": "Versión del manifiesto no admitida.",
    "update.state.source_updater_unavailable": (
        "Actualización integrada no disponible. No se encontró Git."
    ),
    "update.state.source_checkout_invalid": "No se reconoce la copia local de PriveoPDF.",
    "update.state.source_checkout_dirty": (
        "La copia local contiene cambios o archivos sin seguimiento."
    ),
    "update.state.source_checkout_wrong_branch": (
        "Las actualizaciones integradas requieren la rama main."
    ),
    "update.state.source_checkout_wrong_remote": (
        "El repositorio remoto no coincide con el autorizado para PriveoPDF."
    ),
    "update.state.source_checkout_diverged": (
        "La copia local y origin/main han divergido. Se rechazó la actualización."
    ),
    "update.state.source_fetch_failed": (
        "No se pudo acceder a origin/main con las credenciales de Git configuradas."
    ),
    "update.state.source_check_timeout": "La comprobación de Git superó el tiempo permitido.",
    "update.dialog.title": "Actualización disponible",
    "update.dialog.available": (
        "PriveoPDF {version} está disponible. ¿Desea abrir la página oficial de instalación?"
    ),
    "update.dialog.source.available": (
        "Hay una revisión nueva de PriveoPDF. ¿Desea instalarla? El programa se cerrará, "
        "ejecutará las pruebas automáticas de esta revisión y se reiniciará."
    ),
    "update.dialog.installed": "Versión instalada · {version}",
    "update.dialog.latest": "Última versión · {version}",
    "update.dialog.source.installed": "Revisión instalada · {version}",
    "update.dialog.source.latest": "Revisión disponible · {version}",
    "update.dialog.changes": "NOVEDADES",
    "update.dialog.no_notes": "No hay un resumen disponible.",
    "update.dialog.install": "SÍ, ABRIR INSTALACIÓN",
    "update.dialog.source.install": "SÍ, INSTALAR Y REINICIAR",
    "update.dialog.later": "MÁS TARDE",
    "update.install.title": "Actualizando PriveoPDF",
    "update.install.waiting": "Cerrando PriveoPDF de forma segura…",
    "update.install.waiting_other_instances": (
        "Cierre las demás ventanas de PriveoPDF para continuar con la actualización…"
    ),
    "update.install.progress": (
        "Comprobando e instalando la actualización. Puede tardar unos minutos."
    ),
    "update.install.phase.preflight": "Paso 1/8 — Comprobar la instalación local",
    "update.install.phase.fetch": "Paso 2/8 — Descargar la revisión aprobada",
    "update.install.phase.prepare": "Paso 3/8 — Preparar la copia de validación",
    "update.install.phase.dependencies": "Paso 4/8 — Comprobar las dependencias",
    "update.install.phase.bootstrap": "Paso 5/8 — Verificar el inicio de la aplicación",
    "update.install.phase.tests": "Paso 6/8 — Ejecutar las pruebas de la aplicación",
    "update.install.phase.install": "Paso 7/8 — Instalar la revisión validada",
    "update.install.phase.finalize": "Paso 8/8 — Sincronización final",
    "update.install.phase.complete": "Actualización validada",
    "update.install.elapsed": "Tiempo transcurrido · {duration}",
    "update.install.log.show": "MOSTRAR REGISTRO",
    "update.install.log.hide": "OCULTAR REGISTRO",
    "update.install.log.accessible": "Registro técnico de la actualización",
    "update.install.success": "Actualización instalada. Reiniciando PriveoPDF…",
    "update.install.failed": (
        "Falló la actualización. PriveoPDF no se reinició automáticamente. Revise los detalles "
        "antes de volver a abrirlo."
    ),
    "update.install.unsafe_failure": (
        "Falló la instalación y no se pudo comprobar el estado de la aplicación. No vuelva a "
        "abrir PriveoPDF. Repita la actualización desde un terminal."
    ),
    "update.install.recovery": (
        "Para recuperar la instalación, cierre esta ventana, abra un terminal en la carpeta de "
        "PriveoPDF y ejecute bash tools/update_from_github.sh {revision}"
    ),
    "update.install.launch_failed": "No se inició el proceso de actualización segura.",
    "update.open_release.failed.title": "No se abrió la página",
    "update.open_release.failed": (
        "El navegador no pudo abrir la página de descarga. Pegue esta dirección en su navegador."
    ),
    "update.open_release.copy": "Copiar dirección",
    "update.install.restart_failed": (
        "Terminó la actualización, pero PriveoPDF no pudo reiniciarse automáticamente."
    ),
    "update.install.reopen": "VOLVER A ABRIR PRIVEOPDF",
    "update.install.close": "CERRAR",
}
