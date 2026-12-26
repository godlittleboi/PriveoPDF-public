# Solución de problemas

## El PDF no se abre

Compruebe que el archivo exista, termine en `.pdf` y pueda leerse en otra aplicación. Al cargar un PDF inutilizable, la herramienta muestra un aviso bajo el origen y desactiva el botón de acción. Al unir o insertar páginas, el aviso identifica el archivo afectado.

- Si se solicita contraseña, pulse [Desbloquear PDF](features/unlock_pdf.md). Si el PDF se abre sin contraseña pero restringe el uso, la copia puede perder esas restricciones.
- Si el PDF está cifrado con un certificado u otro sistema y tiene la clave P12 o PFX, descifre una copia con **Más → Cifrado con certificado**.
- Si el documento es ilegible o está dañado, seleccione otro con **Cambiar PDF**. Para algunos defectos del índice puede intentar [reparar una copia](features/compress.md).

## Una operación no empieza

Revise las páginas seleccionadas, los campos destacados y el destino. Elija un nombre libre y distinto del original para la copia. Debajo del botón se indica el motivo del bloqueo.

Use cifras del 0 al 9, guiones y comas para indicar los intervalos, por ejemplo `1-3,5`. Separe dos páginas con una coma: `1 2` se rechaza y no se lee como la página 12. Tanto los números de página como el total de una selección se limitan a 100 000.

Si otro programa vuelve a guardar el PDF con la herramienta abierta, la acción se rechaza: las páginas elegidas ya no corresponden al archivo. Vuelva a cargarlo con **CAMBIAR PDF**.

## La estructura del PDF es demasiado grande

Al unir, dividir, extraer, eliminar, reordenar o insertar páginas y al añadir una página en blanco, se leen los recursos para conservar el estado de las capas. Si una operación requiere cientos de miles de objetos, puede rechazarse sin guardar el archivo. Extraiga menos páginas o divida el documento en partes más pequeñas antes de repetir la operación.

## El resultado es inesperado

Conserve el original, anote los pasos y pruebe con una copia sin datos sensibles. Consulte los límites en la [ficha de la herramienta](features/README.md).

## El reconocimiento de texto no encuentra nada o está desactivado

Instale un modelo de idioma si no hay ninguno. Para español, use `sudo apt install tesseract-ocr tesseract-ocr-spa` y vuelva a abrir la herramienta. Para inglés o francés, sustituya `-spa` por `-eng` o `-fra`. Si no se reconoce texto, revise el idioma y la nitidez del escaneo. Consulte [Reconocer texto (OCR)](features/ocr_pdf.md).

## El OCR o la fotocopia no se pueden ejecutar con protección de memoria

Copie el detalle técnico del aviso. Estas operaciones necesitan una sesión de usuario de systemd, cgroups v2 y bubblewrap. Si ya están disponibles, el documento puede haber superado el límite de procesamiento. Pruebe con un archivo más corto. En caso de error no se crea el archivo.

## La pantalla es difícil de leer

Elija otro tema en **Ajustes → Tema**. Consulte [Apariencia](features/appearance.md).

## La versión del código fuente público no arranca

Instale las dependencias en sus versiones indicadas y use `bash tools/launch_priveopdf.sh` desde la raíz del proyecto. Ejecutar Python directamente omite la preparación del aislamiento. El código `network_isolation_unavailable` indica que falta el aislamiento requerido en Linux. Conserve el diagnóstico, revise los requisitos de la guía de instalación y mantenga activo el aislamiento para procesar documentos.

En las versiones públicas están desactivadas las actualizaciones privadas mediante Git y el historial de la beta interna. No se envían informes ni documentos automáticamente.
