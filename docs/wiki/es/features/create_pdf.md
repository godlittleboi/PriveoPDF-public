# Crear PDF

## Para qué sirve

Combine fotos e imágenes en un PDF, una por página, o convierta un documento de texto, una hoja de cálculo o una presentación en este dispositivo.

## Cómo usarlo

1. Abra **Crear PDF** desde Inicio o Herramientas. Suelte imágenes JPG, JPEG o PNG, o un único archivo TXT, DOCX, ODT, HTML, XLSX, ODS, PPTX u ODP.
2. Ordene las imágenes arrastrando las filas o pulsando **Subir** y **Bajar**. **Quitar** conserva el archivo del disco.
3. Elija A4, A5 o Carta y márgenes de 0 a 50 mm. La orientación automática se adapta a cada imagen y coloca el texto en vertical.
4. Compruebe el destino sugerido a partir del primer archivo y pulse **Crear PDF**. Puede cancelar durante el proceso.

## Resultado

Las imágenes conservan sus proporciones y las zonas transparentes se vuelven blancas. El texto se distribuye entre las páginas. Los originales se conservan. Puede abrir el PDF, abrir la carpeta o seguir con otra herramienta.

- **DOCX y ODT** mantienen el orden de lectura de los párrafos, títulos reconocidos y tablas sencillas. El texto se ajusta a las celdas. Se conservan los saltos explícitos en línea y los de las páginas exportadas por PriveoPDF. Las imágenes JPG y PNG en línea se centran bajo el párrafo, sin deformarse.
- **XLSX y ODS** generan una cuadrícula por hoja visible con datos. Se mantienen los números de fila y las letras de columna entre páginas. La orientación automática usa páginas horizontales a partir de cinco columnas.
- **PPTX y ODP** generan una página por diapositiva visible, inicialmente en horizontal. Se reorganizan los cuadros de texto sencillos y las imágenes JPG y PNG incrustadas. Se omiten notas, animaciones y diseños maestros.

**Revise el PDF antes de compartirlo.** La paginación puede cambiar y el contenido oculto por estilos u otros objetos puede quedar visible.

## Límites

Use hasta 100 imágenes estáticas de 64 MiB y 20 millones de píxeles cada una, con un total de 256 MiB de píxeles RGB descodificados. Para buscar texto dentro de las imágenes, use después [Reconocer texto (OCR)](ocr_pdf.md).

El TXT admite UTF-8, caracteres de Europa occidental, acentos y el símbolo del euro, hasta 1 MiB y 500 páginas. Los caracteres no admitidos detienen la conversión. [HTML](html_to_pdf.md) admite listas, estilos, tablas e imágenes PNG o JPEG incrustadas en Base64 en UTF-8, hasta 1 MiB.

Los archivos ofimáticos se limitan a 16 MiB y cada parte XML procesada a 2 MiB. Se admiten caracteres de Europa occidental. No se ejecutan macros ni se siguen enlaces o descargan recursos externos.

- En DOCX y ODT, hasta 12 celdas por fila, con columnas del mismo ancho, y 100 imágenes incrustadas con los mismos límites de píxeles. Los estilos originales, los encabezados, las notas, los números de lista y las imágenes flotantes o dentro de tablas se omiten. Un gráfico se omite en un DOCX e impide convertir un ODT. Un cuadro de texto, un objeto insertado, una lista o casilla de formulario, una tabla anidada, un SmartArt o una ecuación impide la conversión: use [Word a PDF](word_to_pdf.md). También pueden impedirla las imágenes enlazadas o recortadas.
- Las hojas de cálculo usan valores guardados sin recalcular fórmulas. Revise los resultados, sobre todo fechas, importes y números ocultos por el formato. Pueden estar desactualizados o perder el formato. Se omiten gráficos, estilos e imágenes. Una fórmula sin valor guardado puede detener la conversión. Se admiten hasta 52 columnas, 10 000 filas con datos por hoja y 100 000 celdas en total, unas 35 000 con datos en un XLSX o 12 000 en un ODS, menos con fórmulas.
- Se admiten hasta 100 diapositivas con cuatro imágenes cada una y los mismos límites de píxeles. Se incluye el texto de las tablas y los grupos. Un SmartArt, una ecuación o un objeto insertado impide la conversión. Un gráfico se omite en un PPTX e impide convertir un ODP. En un PPTX, los modelos 3D y los controles de formulario se omiten. El número de diapositiva solo se incluye si el archivo lo guarda. Una diapositiva demasiado densa, vacía o sin contenido compatible detiene la conversión.
