# Comprimir PDF

## Para qué sirve

Reduzca el tamaño de un PDF, prepárelo para una lectura progresiva por internet o intente reparar su índice interno.

## Cómo usarlo

Abra el PDF y elija el modo que necesite.

- **Sin pérdida de calidad**, seleccionado inicialmente, mantiene la resolución y calidad de las imágenes.
- **Mayor reducción** ofrece una calidad JPEG de 40 a 95, inicialmente 85. Los valores bajos pueden perder detalle. Para conservar las imágenes pequeñas, elija **Solo imágenes de al menos 1 megapíxel**. El perfil **Personalizado** mantiene las dimensiones originales por defecto.
- **Pantalla** (96 ppp, calidad 65), **Compartir** (150 ppp, calidad 78) e **Impresión** (300 ppp, calidad 92) ajustan la resolución y la calidad. Modifique un valor para volver al perfil personalizado. **Tamaño original** desactiva el redimensionamiento.
- Se reducen imágenes sencillas en RGB o escala de grises colocadas directamente en la página. Se tiene en cuenta el mayor tamaño de cada imagen por página, sin ampliarla. Se omiten imágenes con máscaras, las de más de 20 millones de píxeles y las reducciones sin ahorro.

Use **Guardar perfil** para conservar hasta 20 perfiles en este equipo. Solo se guardan el nombre, la calidad, la resolución y el filtro de imágenes grandes. Seleccione un perfil para reutilizarlo o eliminarlo. Si usa el mismo nombre, se pedirá confirmación para sustituir sus ajustes.

Con ambos modos puede activar **Optimizar para la web**. Los lectores y servidores compatibles podrán mostrar la primera página durante la descarga. La copia puede aumentar de tamaño y la opción se desactiva al cambiar de documento. Nada se publica en internet.

Revise el destino, pulse **Cambiar…** si procede y luego **Comprimir**. Puede cancelar durante el proceso.

### Reparar el índice de una copia

Si el lector no consigue abrir el documento, elija **Reparar índice** y **Reparar una copia**. Esta opción sigue disponible tras un error de lectura y solo se ejecuta si la selecciona. La reparación admite ciertos índices ausentes, direcciones de objetos erróneas y recuentos incorrectos de objetos. Puede corregir el número de páginas si su lista es sencilla e inequívoca. Se vuelve a abrir la copia sin recuperación automática y se verifican su estructura, las dimensiones de las páginas y los datos de los flujos. La copia puede ser mayor. Revise todas las páginas y conserve el original. El contenido perdido no se puede reconstruir.

Si hay daños importantes, marque **Recuperación avanzada** (hasta 128 MiB). También intenta reconstruir el final del archivo, las longitudes de datos y los recuentos de páginas de grupos anidados. Los datos restantes deben ser legibles. Es posible que ya falten metadatos. Contraste el resultado con una copia de referencia si la tiene.

También se puede recuperar una página o un grupo de páginas si el archivo conserva su posición exacta. Por ejemplo, si el lector se salta la página 2, PriveoPDF puede volver a colocarla entre las páginas 1 y 3 cuando su contenido está intacto, solo queda un hueco en su grupo y todos los recuentos coinciden. Si hay dos posiciones posibles, la recuperación se detiene.

Si no se detecta un defecto reparable o el resultado es incierto, no se crea ninguna copia. La reparación excluye documentos firmados, cifrados incluso sin contraseña de apertura, con formularios o con otros errores. Los ajustes de imagen y de optimización web quedan desactivados en este modo.

## Resultado

Debajo del botón aparecen el archivo, los tamaños inicial y final, la variación y la duración. Compruebe las páginas, el texto y las imágenes. El original se conserva. Si el nombre existe, se añade un número.

Normalmente solo se guarda una copia más pequeña. Con la optimización web también se admite una copia mayor tras verificar su estructura progresiva. Una variación positiva indica un aumento.

Un error de integridad bloquea la exportación aunque el PDF se abra en otro lector. Solo se tolera un defecto menor conocido del índice tras verificar la copia.

## Límites

La compresión rechaza los PDF que requieren contraseña de apertura o tienen una firma digital. Se admiten campos de firma vacíos. Si solo se restringen los permisos, la copia pierde el cifrado. El ahorro depende del PDF. Esta operación no limpia metadatos, no añade OCR ni certifica la conformidad con PDF/A o PDF/UA. Trabaje con un archivo cada vez.
