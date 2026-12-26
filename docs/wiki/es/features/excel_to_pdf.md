# Excel a PDF (XLS, XLSX, ODS)

## Para qué sirve

Exporte el documento con su diseño de impresión.

## Cómo usarlo

Elija el archivo o suéltelo en la tarjeta. Seleccione las hojas visibles que desea incluir. Revise las áreas de impresión del libro. Elija un destino e inicie la conversión. Marque **Ajustar columnas al ancho de una página** para reducir una tabla ancha dentro de su área de impresión. Las filas pueden continuar en otras páginas. Compruebe que el texto siga siendo legible.

Para repetir la acción, abra **Más**, entre en **Procesamiento por lotes** y
elija **Misma acción en otros archivos…**. Confirme la selección. Si selecciona
todas las hojas, se exportarán todas las hojas visibles de cada libro. Si solo
selecciona algunas, se buscarán hojas visibles con los mismos nombres exactos
aunque cambie su orden. Si falta una hoja, se omitirá ese libro. La cola conserva
el ajuste de ancho. Revise los detalles y la carpeta antes de iniciar la cola.

## Resultado

Un PDF local. Se conserva el original y se eliminan los enlaces y las anotaciones del PDF.

## Límites

Requiere LibreOffice, python3-uno, Bubblewrap y prlimit en Linux. Se desactivan las macros y la actualización de enlaces. Las fuentes y los saltos pueden variar. Una fecha o un importe sin formato preciso en el libro sigue el idioma de su sesión, como en LibreOffice: el 12 de marzo se escribe 12/03 en España y 3/12 en Estados Unidos. La moneda no indicada y los cálculos con fechas o números escritos como texto también lo siguen. Sin configuración de página guardada, el papel es el de esa región: A4 en España, Letter en Estados Unidos. Hasta 64 MiB de entrada.
