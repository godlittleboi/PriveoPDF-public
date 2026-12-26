# Editar PDF

## Para qué sirve

Corrija un fragmento de texto sencillo o añada anotaciones visibles a una copia del PDF.

## Cómo usarlo

Pulse **Anotar PDF** en la parte superior del inicio o del lector.
Se conserva la página actual y al empezar se activa **Integrar los cambios
en el PDF**. Desmarque esta opción para conservar los elementos editables.
**Editar PDF** abre el mismo editor desde el catálogo.

Pulse **Texto** y luego la página para escribir. **Imagen** importa PNG o
JPEG. **Enlace** apunta a una página o a una dirección HTTPS. **Eliminar**
permite quitar la selección, un objeto compatible o una anotación anterior.
La eliminación no garantiza la censura de datos confidenciales. Para firmar,
elija **Firmar** y **Firma electrónica visible con certificado**. Guarde los
cambios en la copia propuesta y verifique la página y la posición antes de
confirmar. Una imagen o un dibujo solo deja una marca visual.

### Corregir el texto original

Con **Texto** activo, haga doble clic en una palabra. La línea se abre
en la página con esa palabra seleccionada. Escriba el cambio y pulse
**Ctrl+Intro** para comprobar el resultado. **Esc** cancela la edición
en la página. Use **Ver original** y **Ver cambios** para comparar con el
mismo nivel de zoom. Guarde una copia o añada el cambio a la lista.

**Cambiar el estilo de una palabra.** Haga doble clic en el mes de un
presupuesto, por ejemplo, elija un color y active la negrita. Amplíe la
selección para cambiar varias palabras. Use **Ctrl+B**, **Ctrl+I** y
**Ctrl+U** para negrita, cursiva y subrayado. Puede cambiar la fuente y el
tamaño de la selección o volver al ajuste original. Sin selección, los
cambios se aplican al pasaje.

Revise las palabras cercanas en la vista previa. Los borradores activados
conservan hasta 2048 tramos de estilo entre todas las correcciones. Puede
editar varias palabras de una misma línea después de volver a abrir una
copia, incluso si la fuente cambia en mitad de una palabra.

En «Tarifa **octubre** 100 EUR», pruebe a sustituir «Tarifa octubre» por
«Viaje enero». El importe conserva su posición. Revise el estilo del
texto nuevo en la vista previa. El editor puede rechazar el cambio si la
línea es ambigua, si la selección abarca varias columnas o si el texto
nuevo es demasiado ancho.

**Eliminar una línea de texto.** Haga doble clic en la línea o mantenga
pulsada **Mayús** al hacer doble clic para seleccionar un párrafo. Elija
**Eliminar esta línea** o **Eliminar este párrafo** para ver el resultado.
**Deshacer eliminación** recupera el texto. También puede pulsar
**Ctrl+A** y **Retroceso** en el cuadro de texto. **Ctrl+Z** recupera el
texto durante la edición. Pulse **Ctrl+Intro**, compruebe que solo haya
desaparecido el fragmento elegido en la vista previa y guarde la copia.
Las líneas siguientes no se mueven. Una línea puede combinar varias fuentes.
Para datos confidenciales, utilice la herramienta de censura.

**Corregir un párrafo entero.** Mantenga pulsada **Mayús** y haga doble
clic en una línea. Compruebe la selección, escriba el nuevo texto y pulse
**Ctrl+Intro** para ajustarlo al ancho del párrafo y ver el resultado. Si
falta espacio antes del texto siguiente o del borde de la página, el editor
conserva lo escrito. Acorte el texto o seleccione un fragmento mayor.
Compruebe que el texto no tape imágenes ni otras columnas.

Si dos líneas completas son idénticas, haga doble clic en la que desea
cambiar. Si el lector y el editor no coinciden en las apariciones, se detiene
la operación. Si activa los borradores, al reanudar se conservan la línea
elegida y el ancho del párrafo. Vuelva a comprobar el cambio.

Para seleccionar el fragmento manualmente, pulse **Ctrl+Mayús+E**.

1. Abra **Editar → Editar texto original**. Seleccione un fragmento en la
   página para rellenar el primer campo. Si lo escribe a mano, respete los
   espacios, las mayúsculas y los saltos de línea. Si aparece varias veces,
   incluya algunas palabras de alrededor.
2. Escriba el texto nuevo en el segundo campo. Puede añadir o quitar líneas,
   elegir una fuente local y ajustar el tamaño (de 5 a 72 pt) y el color.
   Para cambiar solo el estilo, escriba el mismo texto en ambos campos.
3. Pulse **Comprobar el cambio**. Revise las palabras cercanas, los márgenes
   y las posibles superposiciones. Pulse **Guardar una copia** o **Seguir anotando**.

**Corregir y anotar en una sola copia.** Tras comprobar el cambio, pulse
**Seguir anotando** o elija una herramienta de la barra. Las correcciones
siguen visibles al escribir una nota, pegar una imagen o añadir un enlace.
También puede añadir las anotaciones antes de corregir el texto original.
Haga doble clic en una línea corregida para revisarla. **Esc** conserva el
cambio anterior. Al seleccionar un nuevo fragmento con **Ctrl+Mayús+E**,
utilice las palabras del original.

Para corregir varios fragmentos, pulse **Añadir a la lista** tras comprobar
cada cambio. Seleccione el siguiente fragmento en el original, incluso en otra
página. Puede revisar o quitar cualquier cambio. Cada vista previa comprueba
todas las páginas modificadas. Se admiten hasta 512 cambios y 160 000
caracteres en total. La aplicación pide confirmación si sale de este modo
sin guardar los cambios.

Un PDF puede guardar una palabra en varios fragmentos. PriveoPDF une los
fragmentos consecutivos con la misma fuente y el mismo tamaño, incluso
con ciertos ajustes entre letras en fuentes PDF estándar o WinAnsi de
anchura conocida. Si corrige una palabra en medio de una línea de este
tipo sin cambiar su estilo, las palabras vecinas conservan su posición.
La aplicación puede rechazar un texto demasiado ancho.

También puede seleccionar varias líneas. Si las une, el texto final no
seleccionado pasa a continuación del nuevo texto cuando coinciden el estilo y la
alineación. Las líneas siguientes conservan su posición. Se pueden rechazar
escaneos sin texto, fuentes complejas, columnas incompatibles, fragmentos
ambiguos y cambios que no se puedan verificar. La edición de texto no sirve
para censurar información.

También puede corregir líneas de algunos PDF creados con Qt o LibreOffice,
incluidas palabras con tildes o en cirílico. La fuente incrustada debe
permitir identificar los caracteres y sus anchuras. No se puede modificar
solo una parte de una ligadura.

Un PDF suele incluir solo las letras que utiliza. Si su corrección necesita
otra, la palabra se vuelve a dibujar con una fuente parecida de su equipo. Si no
es posible, la corrección se rechaza.

### Añadir texto, imágenes y anotaciones

- Haga clic en la página para escribir. Un doble clic permite volver a editar
  el texto añadido. Seleccione palabras para cambiar fuente, tamaño, color,
  negrita, cursiva o subrayado. Sin selección, el estilo se aplica al bloque.
  Use **Formato** para alinear, justificar, ajustar el interlineado o añadir
  viñetas. Las fuentes y caracteres disponibles dependen del equipo. El cursor
  pasa a la página siguiente al escribir. Las hojas adicionales tienen el
  formato de la última página del original. Revise si el texto se superpone
  al contenido de las páginas existentes.
- Pulse **Ctrl+G**, escriba un número de página y pulse **Intro**. Haga doble
  clic en una palabra de otra página para seguir editando el mismo bloque.
  Puede pegar imágenes en las páginas nuevas o enlazarlas. Al acortar el
  texto desaparecen las hojas finales que ya no se necesitan. Las hojas con
  otros elementos añadidos o con enlaces que apuntan a ellas se conservan.
- Elija **Tabla**, entre **Imagen** y **Enlace**, para insertar una cuadrícula
  vacía. Indique el número de filas y columnas en la misma ventana.
- Para reutilizar una tabla, copie un rango de celdas de la hoja de cálculo.
  Elija **Texto**, haga clic en el PDF y pulse **Ctrl+V**. Para una sola
  columna, elija **Tabla → Pegar celdas**. Los valores siguen siendo editables.
  PriveoPDF lee texto separado por tabulaciones, hasta 100 filas y 100 columnas
  por pegado. No importa los estilos de la hoja ni calcula fórmulas.
- Haga clic en una celda para escribir. **Tab** selecciona el contenido de la
  celda siguiente y **Mayús+Tab** el de la anterior. Elija **Tabla** o haga
  clic con el botón derecho en una celda para añadir o quitar filas y columnas.
- Al pegar un rango se sustituyen los valores a partir de la celda actual
  y se amplía la tabla si hace falta. **Ctrl+Z** deshace todo el pegado.
- Para un presupuesto, haga clic en la columna de importes, elija **Tabla →
  Seleccionar columna** y después **Formato → Alinear a la derecha**.
  Para resaltar los encabezados, haga clic en la primera fila, elija
  **Tabla → Seleccionar fila** y active la negrita.
- Las columnas se adaptan al contenido. Si falta espacio, elija **Tabla →
  Ajustar el bloque al ancho de la página**. Todo el bloque, incluido el texto,
  se centra entre los márgenes. Compruebe que no tape nada. Si la tabla aún
  no cabe, reduzca el tamaño de letra o quite columnas antes de guardar.
- **Ctrl+V** pega texto sin formato o una imagen. La imagen aparece junto al
  cursor o en la parte visible de la página. Puede moverla y cambiar su
  tamaño. Pegar HTML no descarga recursos.
- Elija **Imagen**, cargue un PNG o JPEG y trace un marco. También puede
  importar una firma. Las imágenes pegadas o importadas conservan sus
  proporciones y se reducen si algún lado supera los 2 048 píxeles.
  El conjunto de imágenes añadidas admite hasta 4 194 304 píxeles por
  documento. Si se rechaza una imagen, reduzca su resolución antes de volver
  a importarla. Reducir el marco no cambia el número de píxeles.
- La marca de agua con imagen repite un logotipo al 35 % de opacidad en cada
  página (hasta 500 páginas).
- Para dibujar, resaltar, añadir formas o señalar con una flecha, elija la
  herramienta y arrastre sobre la página. Amplíe con **Ctrl + rueda**.
- Seleccione una anotación en la lista o elija **Seleccionar y mover**. Arrastre la esquina inferior derecha para cambiar su tamaño. Puede cambiar el color, el texto o el tamaño cuando corresponda.
- **Quitar** elimina la selección. **Deshacer** y **Rehacer** permiten recorrer los cambios recientes.
- Para editar una anotación existente, abra su página y pulse **Leer anotaciones de la página**. Elija el número y el tipo. Cambie el texto, el color o la posición. **Restaurar** cancela el cambio. La copia conserva una sola anotación en ese lugar.

Se admiten textos libres sencillos, rectángulos, óvalos, resaltados rectangulares, trazos simples y flechas abiertas. El estilo se adapta a las fuentes y colores disponibles. Revise la vista previa. Las anotaciones bloqueadas, las conversaciones y los formatos incompatibles se conservan intactos. Las anotaciones modificadas siguen siendo editables aunque aplane las nuevas.

Para trabajar con el teclado, pulse **Centrar** para colocar una anotación, salvo los trazos a mano alzada. Mueva la selección con las flechas y cambie su tamaño con **Mayús + flechas**. Con el foco en la página, pulse **Supr** para quitarla.

### Enlace clicable

Elija **Enlace clicable**, después **Dirección web HTTPS** o **Página de este PDF**.
Escriba la dirección completa o el número de página de destino. Dibuje un
rectángulo sobre el texto o la imagen. También puede colocarlo en el centro
y moverlo. Seleccione el marco azul para cambiar el destino o el tamaño o
quitarlo. Evite que se superponga a otro enlace o campo de formulario.

El marco es una guía. El enlace es invisible y sigue activo en la copia aunque
aplane las otras anotaciones. Abra la copia en el lector para probarlo.
Un enlace interno lleva a la página elegida. El lector solicita confirmación
antes de enviar la dirección web al navegador.

Las direcciones HTTPS admiten hasta 512 caracteres ASCII, sin credenciales,
puerto ni dirección local. La copia y los borradores guardan la dirección.
No incluya secretos. El editor no visita el sitio web.

### Eliminar una anotación existente

Pulse **Leer anotaciones de la página**, elija un elemento y pulse
**Eliminar de la copia** o **Supr** con la página activa. Revise la vista
previa antes de guardar. **Ctrl+Z** deshace el último cambio. **Restaurar**
recupera el original aunque lo haya modificado antes de eliminarlo.

Un marco señala el enlace interno o HTTPS sencillo o el sello de imagen
seleccionado. Estos elementos solo se pueden eliminar. Eliminar un enlace
conserva el texto impreso. Los campos, las firmas digitales y las
conversaciones están protegidos. Si otro elemento depende de la anotación,
puede bloquearse la copia. Este cambio no sustituye la censura del contenido.

### Editar objetos del PDF

Abra **Editar → Editar objetos del PDF**. Indique la página y pulse un objeto o elija su número en la lista. El marco muestra la ubicación aproximada. Cada aparición se puede editar de forma independiente.

- Arrastre el objeto o indique el desplazamiento en puntos. X positivo mueve a la derecha e Y positivo hacia abajo.
- Arrastre de nuevo el marco para ajustar la posición. Con el foco en la página, las flechas mueven el objeto un punto y **Mayús + flecha** lo mueve diez puntos. Haga clic con el botón derecho o pulse **Mayús + F10** para abrir el menú del objeto. **Supr** selecciona la eliminación sin guardar el archivo.
- Para cambiar el tamaño de una imagen, una forma, un grupo o una línea de texto sencilla, arrastre el tirador inferior derecho o elija **Cambiar tamaño**. La esquina superior izquierda se mantiene fija. Desactive **Mantener proporciones** para ajustar por separado la anchura y la altura del 5 al 1 000 %.
- Para quitar esta aparición, elija **Eliminar este objeto**.
- Para cambiar una imagen, elija **Reemplazar esta imagen** y seleccione un PNG o JPEG de hasta 64 MB. La imagen se centra en el marco sin cambiar las proporciones. Las zonas transparentes se vuelven blancas.

Para un solo objeto, pulse **Comprobar y previsualizar**. Para modificar varios,
pulse **Añadir a la lista** antes de seleccionar otro objeto o de cambiar de
página. Puede guardar hasta 64 cambios en la lista, uno por objeto. Siga
seleccionando los objetos en el original.

- En **Cambios**, elija una entrada para volver al objeto. Ajuste las opciones y
  pulse **Actualizar el cambio**, o pulse **Quitar de la lista**. Para eliminar
  un grupo, quite primero sus cambios internos de la lista.
- Pulse **Comprobar y previsualizar**. La vista previa también incluye el cambio
  actual. Use la lista para revisar cada página modificada o pulse
  **Ver original** para ajustar las opciones.
- Pulse **Guardar una copia**. Si cancela la operación o falla la comprobación,
  no se publica ninguna copia parcial. Al cerrar la ventana o cambiar de PDF
  se borra la lista.

Los grupos se modifican en bloque de forma predeterminada. Active **Ver dentro de grupos** para seleccionar elementos de hasta cuatro niveles. Pulse un elemento o elija su nivel en la lista. También puede modificar líneas de texto sencillas e imágenes de plantilla, incluso en grupos inclinados o con transparencia básica. Cada elemento debe permanecer dentro de los grupos y recortes rectangulares que lo contienen. Las máscaras de transparencia y los recortes complejos pueden impedir la selección interna.

Se admiten hasta 500 páginas, 500 objetos reconocidos por página y 2 MiB de instrucciones de dibujo decodificadas en los grupos explorados de la página. Se rechazan los PDF firmados, cifrados, etiquetados o con capas y las modificaciones sin cambios visibles verificables. **Eliminar o reemplazar un objeto no censura el archivo.** Los recursos originales pueden permanecer en el PDF.

## Resultado

**Guardar una copia** crea un PDF con sus correcciones y anotaciones. Guarde los cambios antes de cambiar de documento o salir.

**Integrar los cambios en el PDF** integra en las páginas lo que acaba de añadir, excepto los enlaces. Se conservan los formularios y las demás anotaciones.

### Recuperar el trabajo tras una interrupción

Elija **Archivo → Borradores y recuperación automática…** y seleccione una
carpeta local para este documento. **Elija una ubicación privada que no se
sincronice.** PriveoPDF crea una subcarpeta para dos tipos de archivos.

- Tras una pausa, la aplicación conserva los dos últimos borradores PDF
  verificados. Las correcciones del texto original deben superar la
  comprobación de la vista previa antes de aparecer en estas copias.
- Un **archivo JSON sin cifrar** guarda periódicamente el trabajo en curso,
  incluida la ruta del original, el texto, las imágenes, los enlaces y las
  correcciones pendientes de verificar.

Tras una interrupción, inicie **PriveoPDF sin abrir ningún archivo**. Si el
original y los cambios guardados están intactos, el editor recupera la página,
los elementos editables y la posición del cursor. Los borradores siguen
activos. Si ya hay anotaciones, PriveoPDF vuelve a comprobar la lista de
correcciones. Use **Ctrl+Mayús+E** para verificar una entrada sin terminar.
Pueden faltar las últimas pulsaciones. No se recupera el historial de deshacer.

Si los cambios en curso no están disponibles, PriveoPDF abre el último borrador
PDF verificado disponible. Vuelva a activar los borradores en **Archivo** para
continuar. Si no se abre nada, busque las copias en la carpeta elegida. Tras
varias interrupciones, vuelve primero el trabajo más reciente y después otro
en cada inicio.

Al desactivar los borradores, guardar una copia o descartar los cambios, se
elimina el archivo JSON activo si permanece intacto. Los PDF se conservan
en el disco, incluso si deshace todos los elementos añadidos. Se mantienen
los archivos modificados por otras aplicaciones. Elimine las copias
confidenciales que ya no necesite. Active la opción para cada nuevo documento.

## Límites

La firma dibujada es una marca visual sin certificado. **La máscara blanca deja accesible el contenido original incluso si la aplana.** Para eliminar información, use [Censurar PDF](redact_pdf.md).

Se rechazan los PDF con firma digital. Si el PDF se abre sin contraseña pero tiene restricciones de uso, la copia pierde esas restricciones.
