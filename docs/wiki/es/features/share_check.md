# Revisar antes de compartir

## Para qué sirve

Consulte las propiedades Info y XMP, edite algunos campos, elimine metadatos globales, limpie una copia en profundidad o reconstruya las páginas como imágenes. Si los valores difieren entre Info y XMP, se muestran ambos.

## Cómo usarlo

Abra **Revisar antes de compartir** y seleccione un PDF. Si accede desde las herramientas de un documento abierto, la revisión comienza automáticamente. Al cambiar de documento se muestra el último seleccionado. **Cancelar** o salir interrumpe la revisión y cualquier reinicio pendiente. Al volver se inicia otra revisión.

Consulte el resumen y la tabla de metadatos, enlaces, comentarios, adjuntos y demás elementos, con las acciones recomendadas. **Detalles técnicos** muestra Info, XMP y los valores originales. Si la revisión es incompleta, los recuentos indican mínimos. Un cero no demuestra la ausencia de un elemento. Consulte el motivo en el aviso.

### Eliminar o editar metadatos

**Eliminar metadatos** es la opción inicial. Revise el destino y ejecute la acción. Si no hay metadatos globales, no se crea un archivo. La fotocopia sigue disponible.

**Editar metadatos** crea una copia aparte. Introduzca título, autor, asunto o palabras clave, con un máximo de 256 caracteres imprimibles por campo. Deje un campo vacío para conservarlo o marque **Quitar** para borrarlo. Si no hay cambios, no se crea una copia. Solo se modifican las propiedades estándar de Info. Como XMP se conserva, algunos lectores podrían mostrar valores anteriores. Para quitar ambos conjuntos, use **Eliminar metadatos**.

### Qué páginas revisar

El informe indica dónde detecta texto invisible, muy claro o diminuto, anotaciones ocultas o líneas que empiezan fuera de la página visible o de un recorte rectangular sencillo. Puede tratarse de texto útil, como una capa OCR. La limpieza conserva el texto de la página. Revise las páginas que siguen apareciendo en **Después**. Para quitar una capa de texto invisible, compruebe la vista previa de la fotocopia antes de exportarla.

**¿Texto bajo un rectángulo?** Esta fila señala las páginas donde un rectángulo relleno o una anotación sencilla parece tapar el inicio de una línea. Un nombre o número puede seguir apareciendo en las búsquedas aunque se haya integrado la máscara blanca en la página. El informe solo indica los números de página. Las imágenes, las formas complejas y las máscaras en mitad de una línea pueden pasar inadvertidas. Revise cada zona y use [Censurar PDF](redact_pdf.md) para eliminar los datos confidenciales de una copia. La limpieza puede quitar una anotación y dejar el texto a la vista.

**Fotos JPEG.** Solo la limpieza profunda elimina las etiquetas APP1 (EXIF, XMP), APP13 y los comentarios detectados en las cabeceras de imágenes JPEG independientes. También quita la segunda imagen o el vídeo que un teléfono guarda después de la foto mostrada; la imagen visible no cambia. Conserva el perfil de color ICC y comprueba los píxeles decodificados. Pueden quedar otros datos, por ejemplo en imágenes integradas directamente en las instrucciones de la página. Se revisan hasta 500 páginas y 64 MiB de imágenes JPEG con un solo filtro. Las fotos con etiquetas se limitan a 20 millones de píxeles por imagen y 50 millones en total. Si se combinan filtros JPEG o se supera un límite, el informe queda incompleto y se bloquea la limpieza profunda.

### Limpieza profunda

Revise la columna **Antes**. Confirme que desea eliminar en una copia los metadatos globales, anotaciones, enlaces, formularios y respuestas, acciones, marcadores y etiquetas de accesibilidad. Si hay adjuntos, se indica su cantidad y se pide una segunda confirmación para quitarlos. No se abren los adjuntos.

La columna **Después** muestra páginas, estado de Info y XMP y resultados de las categorías revisadas. Un guion indica un dato no disponible. Una revisión incompleta, cambios en el original, una contraseña de apertura, capas, censuras pendientes o elementos residuales detectados impiden crear la copia. La comprobación examina hasta 50 000 elementos y compara hasta 64 MiB de instrucciones de dibujo.

**Revise las páginas.** Quitar una anotación puede revelar lo que ocultaba. El texto invisible, incluido el OCR, las imágenes y sus datos incrustados pueden permanecer. La limpieza profunda no censura páginas ni garantiza el anonimato. Revise también el nombre del archivo.

### Fotocopiar PDF — solo imágenes

Lea la advertencia, prepare la vista previa y amplíe el texto pequeño para comprobarlo. La vista previa usa los mismos ajustes que la exportación. El botón se activa al terminar la vista previa. Revise el destino y pulse **Crear fotocopia**. Puede cancelar durante el procesamiento o la verificación. Si el archivo cambia, vuelva a preparar la vista previa. Se rechaza un formulario rellenado: cree primero una copia aplanada con [Formularios PDF](pdf_forms.md) o, si lo rechaza, imprímalo como PDF desde su lector habitual.

Solo la eliminación global de metadatos y la fotocopia permiten **Reemplazar este PDF** con confirmación. En ese caso se pierde la versión anterior.

## Resultado

El resultado muestra los tamaños anterior y final y una nueva revisión del archivo creado. Puede abrir el PDF o su carpeta. La eliminación global quita Info y XMP y conserva texto, anotaciones, enlaces, formularios y adjuntos. La fotocopia solo mantiene las imágenes de las páginas, sin texto seleccionable, OCR ni objetos ocultos del original. El nombre del archivo y la información visible siguen siendo identificables.

## Límites

La fotocopia en color a 200 ppp usa compresión sin pérdida. El archivo puede crecer y perder nitidez al ampliar. Se admiten hasta 500 páginas, 20 millones de píxeles por página, 256 MiB de píxeles totales, 1,5 GiB de memoria de grupo sin intercambio y 120 segundos por operación. Si falta la protección de memoria o se alcanza un límite, se cancela la salida sin reducir la calidad.

Se requieren Linux 6.5 o posterior, systemd de usuario 255 o posterior, libsystemd0, cgroups v2, bubblewrap y las protecciones Landlock y seccomp del lanzador. La validación en Linux Mint sigue pendiente. Windows no está validado.

Las firmas digitales impiden las transformaciones, pero permiten la revisión. Desbloquee antes los PDF protegidos con contraseña. No se certifican la seguridad, el anonimato ni la conformidad con PDF/A o PDF/UA. Se limpian los archivos temporales privados sin garantizar su borrado físico del disco o de las copias de seguridad.
