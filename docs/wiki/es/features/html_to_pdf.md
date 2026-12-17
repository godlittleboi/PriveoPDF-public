# HTML a PDF

## Para qué sirve

Imprima un archivo HTML local con títulos, listas, tablas e imágenes incrustadas. El texto se puede seleccionar.

## Cómo usarlo

Elija un archivo HTML o HTM en UTF-8. Ajuste el papel, los márgenes y la orientación y cree el PDF. Para incluir una imagen, incruste los datos PNG o JPEG en Base64 en la etiqueta de imagen.

Para imprimir un catálogo con varias columnas, pruebe la orientación horizontal. Una cuadrícula adaptable ajusta el número de columnas al tamaño del papel y los márgenes. Revise la vista previa del PDF antes de enviarlo.

Los contenedores sencillos como `div`, `section` y `main` pueden distribuir los elementos en una cuadrícula CSS o en una fila Flexbox. El conversor admite anchos fijos y proporcionales, espacios, fondos, bordes e imágenes incrustadas. También admite reglas sencillas de `@media print` y saltos de página con `break-before: page` o `break-after: page`.

### Adaptar un catálogo al papel

Con márgenes de 10 mm en una hoja A4 horizontal, estas tres fichas caben en una sola fila. En vertical, la tercera pasa a la fila siguiente y queda centrada. Añada una imagen incrustada en cada ficha para ilustrar el catálogo.

```html
<style>
  main { display: flex; flex-wrap: wrap; justify-content: center; gap: 12pt 16pt }
  article { flex: 0 0 216pt; padding: 8px; background-color: #e5f2f3 }
  article img { width: 100% }
</style>
<main>
  <article>Aster</article>
  <article>Cobalt</article>
  <article>Delta</article>
</main>
```

El primer valor de `gap` separa las filas y el segundo las columnas. También puede usar `row-gap` y `column-gap`. Para repartir el espacio libre entre las fichas de cada fila, cambie `flex: 0 0 216pt` por `flex: 1 1 216pt`.

## Resultado

Los enlaces se convierten en texto. Las imágenes conservan sus proporciones y se reducen si es necesario. Se descartan sus metadatos y las zonas transparentes quedan en blanco.

## Límites

Las cuadrículas y filas admiten hasta 12 columnas. No se pueden anidar entre sí ni con tablas. El salto automático funciona en filas horizontales. Indique `width` o `flex-basis` para controlar los saltos. El conversor conserva el orden original de los elementos. No reproduce la reducción automática de las fichas ni las posiciones fijas del navegador. Revise los saltos de página de las fichas grandes, que pueden ocupar dos páginas.

Hasta 1 MiB en total, 500 páginas y 32 imágenes fijas con un máximo conjunto de 10 millones de píxeles. Sin scripts, descargas, archivos de imagen externos ni SVG. Se admiten colores RGB, bordes, márgenes, alineación y saltos de página. Los estilos integrados pueden seleccionar un elemento, una clase, un identificador y un padre o antecesor. Las hojas de estilo se limitan a 32 KiB y 128 selectores. Revise las tablas y el contenido oculto antes de compartir.
