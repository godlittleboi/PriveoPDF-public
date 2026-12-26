# Censurar PDF

## Para qué sirve

Elimine de una copia nombres, direcciones, números o imágenes confidenciales. La aplicación reconstruye cada página como imagen con las zonas elegidas en negro y verifica el resultado. Un simple rectángulo de anotación dejaría accesible el contenido de debajo.

## Cómo usarlo

1. Abra **Censurar PDF** desde **Inicio → Proteger** o las herramientas del documento y suelte un PDF.
2. Trace un rectángulo con el ratón sobre cada zona. Compruebe las marcas de color y el contador. Amplíe con **Ctrl + rueda**. Puede **Quitar la última zona** o **Borrar todo**.
3. Revise el destino. Para elegir otro, pulse **Cambiar…**. Pulse **Censurar el PDF** y siga el progreso por página.

## Resultado

Se indican el archivo creado, las zonas cubiertas y las páginas afectadas. Se comprueba que las páginas sean imágenes y que no quede texto ni objetos ocultos del original. Los PDF existentes se conservan.

Cada página es una imagen a 200 ppp, sin texto seleccionable ni buscable. Si necesita buscar texto, ejecute [Reconocer texto (OCR)](ocr_pdf.md) en la copia. Las zonas negras ya no contienen texto. Se descartan los metadatos, enlaces, formularios, adjuntos y capas del original. Los sellos u otros datos visibles se reproducen como en una fotocopia. Cúbralos también si contienen información privada.

## Límites

La copia puede ocupar más que el PDF de texto. Use varios rectángulos para formas complejas. Se admiten hasta 500 zonas por documento, 500 páginas, unos 20 millones de píxeles por página y una copia de 256 MiB, tamaño que puede alcanzar un documento largo con fotos. Se rechazan documentos protegidos, dañados o con formularios rellenados. En ese último caso, cree primero una copia aplanada con [Formularios PDF](pdf_forms.md) o, si lo rechaza, imprímalo como PDF desde su lector habitual: las respuestas pasan a formar parte de la página.

La censura invalidaría una firma digital. Para continuar con un PDF firmado, marque **Crear una copia sin firma**. La copia pierde la firma digital. Una firma visible creada con PriveoPDF se conserva como imagen a menos que la cubra; la de otro programa no aparece ni en la vista previa ni en la copia. El original se mantiene y la opción se desmarca al cambiar de archivo.

**Revise la copia antes de compartirla.** La verificación confirma que las zonas marcadas están en negro y que no queda texto. Solo usted puede comprobar si se marcaron todas las zonas necesarias.
