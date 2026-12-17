# Privacidad

## Procesamiento local

Los PDF, páginas, miniaturas, contraseñas, nombres y rutas se quedan en el dispositivo. Las herramientas principales funcionan sin cuenta, servicios en la nube ni envío de documentos.

**Reconocer texto (OCR)** utiliza la biblioteca Tesseract del sistema. El texto reconocido se añade a la copia, sin enviarlo ni registrarlo. En la copia se puede seleccionar, copiar y encontrar con las herramientas de búsqueda del equipo.

## Antes de compartir una copia

- **Exportar una copia** en el [lector](features/view.md) mantiene todo el archivo, incluidos adjuntos y texto invisible. Los marcadores de sesión se quedan en el lector.
- [Crear PDF](features/create_pdf.md) lee documentos ofimáticos sin ejecutar macros, abrir enlaces ni recalcular fórmulas. Revise los valores guardados y el contenido que el diseño original pudiera ocultar.
- La máscara blanca de [Editar PDF](features/edit_pdf.md) mantiene accesible el contenido original. Una firma dibujada o importada se puede copiar y reutilizar. Para eliminar información en la copia, use [Censurar PDF](features/redact_pdf.md).
- Aplanar un [formulario](features/pdf_forms.md) conserva las respuestas visibles y el texto seleccionable. La [limpieza profunda](features/share_check.md) elimina campos interactivos y sus respuestas. Se conservan las respuestas ya integradas en la página. Quitar una anotación puede dejar a la vista lo que ocultaba.
- En [Proteger PDF](features/protect.md), mantenga en secreto la contraseña de propietario. Algunos lectores ignoran las restricciones de impresión, copia o edición.

## Acceso a la red

Leer y modificar un PDF no requiere conexión. Buscar actualizaciones requiere una acción o consentimiento aparte, sin autorizar el envío de documentos.

## Datos guardados

Si activa la restauración, PriveoPDF puede conservar localmente las rutas de los documentos abiertos, los nombres de sesión y la selección actual. El contenido binario de los PDF queda fuera de la sesión. El selector de archivos recuerda la última carpeta utilizada. **Borrar datos locales** la elimina de las preferencias.

En **Ajustes → Privacidad local** hay dos historiales independientes, desactivados inicialmente. Cada uno añade un menú en Inicio.

- **PDF recientes** recuerda las rutas de los diez últimos PDF abiertos en el lector. Pulse un nombre para volver a abrirlo. Si cambió de ubicación, ábralo desde su nueva carpeta.
- **Operaciones** muestra la herramienta, la fecha y la hora al minuto de las diez últimas operaciones correctas, sin nombres de archivo ni rutas.

**Vaciar lista** borra el historial elegido. Para dejar de guardar datos y borrar una lista, desmarque su opción y pulse **Aplicar**. **Borrar datos locales** vacía y desactiva ambas listas. Sus archivos permanecen intactos. La restauración de documentos abiertos se configura aparte.

## Nombres de salida neutros

En **Ajustes → Privacidad local**, marque **Proponer nombres de salida neutros** y pulse **Aplicar**. Esta opción está desactivada inicialmente. Los nombres sugeridos omiten el nombre del archivo original y de la herramienta. Puede obtener `document.pdf`, `document-2.pdf` si el primero existe o `document.docx`.

Las imágenes y los archivos divididos mantienen números de página o de parte. Si un nombre previsto ya existe, elija otra carpeta. Se respetan los nombres introducidos con **Cambiar…**. El reemplazo explícito conserva el nombre original y requiere confirmación. Esta opción no oculta la carpeta, el contenido ni los metadatos.

La [ayuda instalada](index.md) funciona sin conexión.

## Protección local

La lectura y la representación visual de los PDF se realizan en procesos separados sin acceso a la sesión gráfica. El aislamiento obligatorio de Linux se aplica aunque la aplicación ya esté desconectada. Reduce el impacto de posibles fallos del motor de PDF, sin garantizar la ausencia de vulnerabilidades. Fuera del lanzador, algunas herramientas conservan acceso a la carpeta de salida. La interfaz mantiene los permisos para abrir y guardar sus documentos.

Dentro del lanzador, los procesos usan Landlock (ABI 3 o posterior) y la biblioteca del sistema `libseccomp2`. Si la protección no es compatible, se interrumpe el proceso. Se preparan los resultados de forma privada. Para reemplazar un original, elija la opción y confirme. La interfaz conserva el acceso a la carpeta personal. Los metadatos de los archivos pueden permanecer visibles incluso si no se permite leer el contenido.
