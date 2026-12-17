# Reconocer texto (OCR)

## Para qué sirve

Añada una capa invisible de texto a un PDF escaneado. El reconocimiento se realiza en este dispositivo. Podrá buscar, seleccionar y copiar el texto en un lector de PDF.

## Cómo usarlo

Abra **Reconocer texto (OCR)** en **Inicio → Optimizar** o en las herramientas del documento. Suelte un PDF en la zona de entrada.

El programa busca una página sin texto entre las tres primeras y analiza solo una. Si están instalados los modelos correspondientes, puede sugerir español, inglés, francés, alemán, italiano, portugués, neerlandés, polaco, rumano, ruso, ucraniano, árabe, japonés y chino simplificado. Compruebe la selección si la página tiene poco texto o está en varios idiomas. La detección dura como máximo ocho segundos. Si hay dudas, se conserva la selección. Puede cancelar la detección o marcar directamente sus idiomas.

Elija hasta tres idiomas. El de la interfaz se marca si está instalado. Inglés, francés y español siempre figuran en la lista, junto con todos los modelos instalados. Un idioma en gris necesita su modelo. Si no hay modelos disponibles, el botón queda inactivo con una explicación.

En **Añadir un idioma…**, busque por nombre y pulse **Instalar**. El instalador del sistema solicitará su contraseña. PriveoPDF no descarga los modelos. Cuando aparezca el modelo, se marcará su idioma. Si no dispone de instalador gráfico, **Copiar la orden** permite ejecutar la instalación en un terminal. Para el español use `sudo apt install tesseract-ocr tesseract-ocr-spa`. Otros códigos habituales son `eng` para inglés, `fra` para francés, `deu` para alemán, `ita` para italiano, `por` para portugués, `cat` para catalán y `eus` para euskera. Puede consultar los paquetes con `apt search tesseract-ocr-`. Los modelos desconocidos se muestran por su código.

Para elegir páginas, abra **Opciones avanzadas** y escriba, por ejemplo, `1-50, 52`. Si deja el campo vacío se procesarán todas las páginas escaneadas. Para un documento largo, repita la operación sobre la copia con las páginas siguientes.

Revise el destino o pulse **Cambiar…**. Pulse **Reconocer texto**. Puede seguir el progreso por página y cancelar la operación.

### Procesar varios PDF

Pulse **Elegir un lote de 2 a 50 PDF…** y seleccione los archivos juntos. Compruebe los nombres sugeridos y la carpeta común. Cuando un nombre existe, la aplicación propone otro numerado. Soltar un nuevo lote reemplaza la lista. Los nombres se fijan al iniciar el lote. Los cambios en los nombres neutros se aplican a la siguiente selección.

Elija hasta tres idiomas y pulse **Reconocer texto por lotes**. Se procesan los PDF de uno en uno y en el orden indicado, incluyendo todas las páginas escaneadas. Los límites se aplican a cada PDF. Quite los archivos firmados, protegidos o dañados del lote. Use **Un solo PDF** para elegir páginas, detectar idiomas o procesar un archivo firmado.

Si falla un archivo, el proceso continúa con el siguiente. **Cancelar** detiene el trabajo actual y omite los pendientes. Las copias ya terminadas se conservan. El resumen numerado identifica los archivos guardados, fallidos y omitidos.

## Resultado

Cada copia indica la confianza media de las páginas reconocidas sobre 100 y el número de páginas por debajo de 70. Este indicador ayuda a planificar la revisión. Incluso una puntuación alta no garantiza que el texto sea correcto. Una segunda lectura puede mejorar el resultado si el documento está oscuro, tiene poco contraste o presenta sombras. PriveoPDF aumenta el contraste de una imagen temporal teniendo en cuenta la iluminación alrededor del texto. El PDF conserva su aspecto original.

El resultado indica cuántas páginas se reconocieron, cuántas se conservaron sin cambios y en cuántas no se encontró texto. Puede abrir el PDF o su carpeta. Las páginas conservan su aspecto. Las que ya contienen texto, incluso si incluyen una imagen escaneada, permanecen intactas.

PriveoPDF puede detectar un escaneo de lado o invertido incluso con una sola línea de texto en alfabeto latino y buen contraste. Si las líneas están inclinadas entre 2 y 15° aproximadamente, puede enderezar una imagen temporal para sugerir un idioma y reconocer las palabras. La selección sigue la inclinación del texto original.

La copia conserva la orientación de la página. En las páginas invertidas o inclinadas, algunos lectores pueden invertir el orden de las palabras o separar las letras al copiar y pegar. Compruebe las referencias importantes. Use [Girar páginas](rotate.md) antes del OCR para corregir un giro de 90° o 180°.

Se conserva el original y no se reemplazan archivos existentes. Si todas las páginas elegidas ya tienen texto o no se reconoce nada, no se crea ninguna copia. Compruebe el idioma y la nitidez del escaneo.

## Límites

Revise el texto importante. Son posibles errores, sobre todo con imágenes borrosas, escritura a mano, tablas complejas o letras pequeñas. Se admiten hasta 500 páginas por documento y 50 escaneadas en A4 o 25 en A3 por operación, con un tamaño máximo de A2 y un límite de 30 minutos. Si hace falta, use varias pasadas o [Dividir PDF](split.md).

Se rechazan los PDF cifrados o dañados y las páginas escaneadas con anotaciones, campos o recortes. El OCR no convierte a PDF/A. Los modelos Tesseract proceden de los paquetes del sistema.

El reconocimiento invalidaría una firma digital. Marque **Crear una copia sin firma** para continuar con un PDF firmado. La copia pierde la firma digital. Cualquier firma visible se conserva como imagen. Esta opción se desmarca al cambiar de archivo. Una página escaneada con una anotación de firma sigue excluida. La versión DEV para Linux también admite modelos privados verificados de solo lectura, sin sustituir los del sistema.
