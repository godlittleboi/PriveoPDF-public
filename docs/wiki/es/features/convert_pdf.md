# Convertir PDF

## Para qué sirve

Exporte páginas a imágenes JPG o PNG, texto TXT, documentos DOCX u ODT, hojas de cálculo XLSX u ODS y presentaciones PPTX u ODP. Todo el proceso se realiza en el dispositivo.

## Cómo usarlo

Abra la herramienta desde Inicio o desde el PDF abierto. Suelte el documento y seleccione el **Formato de salida**.

- **JPG** o **PNG** genera una imagen por página. Elija una carpeta y una resolución de 72 a 300 ppp, inicialmente 150.
- **TXT** extrae el texto seleccionable en UTF-8.
- **ODT** y **DOCX** ofrecen texto editable con saltos de página. DOCX estima el tamaño y la orientación de la primera página, los tamaños del texto, las sangrías y el ancho de las columnas.
- **ODS** y **XLSX** crean una hoja por página. ODS separa las columnas por tabulaciones. XLSX también utiliza el espaciado y la alineación para reconstruir columnas y celdas vacías. Los valores siguen siendo texto incluso si empiezan por un signo igual. DOCX y XLSX también estiman las celdas vacías a partir de alineaciones repetidas, incluso si ninguna fila está completa.
- **ODP** y **PPTX** muestran una imagen por diapositiva. PPTX usa las proporciones de la primera página. Marque **Cuadros de texto editables sin imágenes** para colocar solo el texto seleccionable en diapositivas en blanco. Las líneas próximas con la misma sangría pueden formar un mismo bloque editable.

Si los bordes están bien definidos, **DOCX**, **XLSX** y **PPTX** en modo de texto editable pueden recuperar celdas combinadas en varias filas o columnas. Los saltos de línea se mantienen en la misma celda. Puede modificar cada tabla en su programa de ofimática.

Si dos tablas contiguas están alineadas por el borde superior, Word las coloca en celdas adyacentes y Excel deja una columna vacía entre ellas. Las notas al margen pueden pasar debajo de las tablas. Para mantenerlas en su posición, elija **PPTX** con texto editable.

**PDF/A-2b** crea un archivo de imágenes con perfil de color sRGB. La resolución determina la nitidez. Los enlaces quedan inactivos. La copia solo incluye imágenes por defecto. Marque **Conservar el texto seleccionable** para recuperar el texto existente. Al cambiar de PDF se desmarca la opción. El texto oculto podría volver a ser legible. Las páginas escaneadas sin texto seguirán siendo imágenes. Si ninguna página seleccionada tiene texto, aplique primero el reconocimiento de texto. Al volver a abrir el archivo se comparan las palabras y sus cantidades por página. Cualquier diferencia bloquea la copia. El orden de lectura y la posición de las selecciones pueden variar. Aplane primero los formularios. Tras comprobar cada página, veraPDF valida toda la copia sin conexión. Si falla la comprobación, no se guarda el archivo. Se verifica la conformidad con PDF/A-2b sin autenticar el contenido. El formato aparece en la lista solo si el validador está instalado. El paquete `.deb` no lo incluye. Con el código fuente, coloque OpenJDK 21 en `.venv/opt/archival/jre` y la aplicación de línea de órdenes veraPDF 1.30.4 en `.venv/opt/archival/vera/bin/cli.jar`.

Deje **Páginas que se convertirán** en blanco para incluirlas todas o escriba una selección como `1-3,5`. Se respeta el orden del documento. Pulse **Convertir el PDF**. Puede cancelar durante el proceso.

## Resultado

Para ver los archivos JPG y PNG, pulse **Ctrl+Mayús+P** y abra **Antes / Después**.
Si eligió `2,4`, la primera imagen aparece junto a la página 2 y la segunda junto
a la página 4. Las páginas omitidas no tienen una imagen correspondiente.
La vista previa reduce las imágenes grandes para mostrarlas. Si sustituye
o elimina una imagen, desaparece su vista previa.

Se conserva el PDF original. El resultado permite ver los archivos creados y abrir la carpeta. Los nombres de imagen incluyen el nombre del PDF y el número de página de origen. Con [nombres neutros](../privacy.md), por ejemplo, se crea `document_page-1.jpg`. Si algún nombre de imagen existe, elija otra carpeta. Para un archivo de texto se añade un número. Si cancela o se produce un error, no se guardan resultados parciales.

## Límites

Se admiten PDF de hasta 2000 páginas para TXT y 500 para los demás formatos. La salida total se limita a 256 MiB y a 20 millones de píxeles por página. Bajar la resolución reduce el tamaño y la nitidez. Las anotaciones visibles aparecen en las imágenes. Los enlaces, los formularios interactivos y las firmas pierden su funcionalidad.

Revise las celdas combinadas antes de reutilizar los datos. Si los bordes son tenues o discontinuos o hay tablas anidadas, el resultado puede reducirse a bloques de texto o columnas estimadas. La detección de bordes abarca tablas de hasta 64 columnas, 256 filas y 5000 celdas en páginas de hasta 1800 puntos por lado y 900 000 puntos cuadrados.

El texto exportado puede revelar contenido oculto. Revise columnas, tablas y orden de palabras. Se estima la disposición hasta 5000 palabras y 100 000 caracteres por página. Si no está disponible, DOCX y XLSX conservan las líneas originales. Para PPTX, use diapositivas con imágenes en ese caso. El XML de contenido se limita a 16 MiB. El TXT admite hasta 16 MiB en total y un millón de caracteres por página, sin imágenes ni formato. Si falta texto seleccionable, use primero [Reconocer texto (OCR)](ocr_pdf.md) y convierta la copia.

Desbloquee antes los PDF con contraseña de apertura. Se rechazan las firmas digitales detectadas y el contenido interactivo cuya apariencia no se pueda conservar. Para un formulario rellenado, cree primero una copia aplanada con [Formularios PDF](pdf_forms.md) o, si lo rechaza, imprímalo como PDF desde su lector habitual.
