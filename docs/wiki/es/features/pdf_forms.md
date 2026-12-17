# Formularios PDF

## Para qué sirve

Rellene un formulario existente o añada campos a un PDF, incluso a un escaneo. El original se conserva.

## Cómo usarlo

1. Abra **Formularios PDF** desde Inicio o desde las herramientas del documento.
2. En **Rellenar campos**, pulse un campo o recorra la lista con las flechas. Escriba texto, marque una casilla o seleccione un valor. En un grupo de botones de opción, la nueva elección reemplaza la anterior.
3. Elija texto, un campo multilínea, una casilla, una lista desplegable o un grupo de opciones.
   Puede indicar un nombre único. Para una lista o grupo, escriba de 2 a 32 opciones distintas, una por línea.
   Trace un rectángulo para el grupo completo. Los botones se colocan en vertical.
   Elija un valor o deje el campo vacío. **Quitar el último añadido** elimina el grupo completo.
4. Para fijar las respuestas en las páginas, marque **Aplanar la copia**. Revise el destino y pulse **Guardar copia**.

Seleccione un campo para hacerlo obligatorio, bloquearlo en la copia o reducir
su límite de caracteres. Complete los campos obligatorios antes de bloquearlos
o aplanar el formulario. Una vez guardada la copia, estas restricciones no se
pueden reducir.

### Revisar las respuestas en varias páginas

En **Rellenar campos**, **Revisar** cuenta los campos obligatorios
vacíos y las respuestas que hay que corregir, como un nombre demasiado
largo. Cada grupo de opciones cuenta una vez. El número se actualiza cuando
cambian las condiciones.

Pulse **Revisar** o **F8** para pasar al siguiente campo en orden de página.
**Mayús+F8** vuelve al anterior. Se muestra la página y puede escribir su
respuesta. Pulse **Espacio** para marcar una casilla o seleccionar una opción.
Al desplazarse se conserva la respuesta. Después del último campo, el recorrido
vuelve al primero.

El botón desaparece cuando no quedan campos pendientes. Puede conservar campos
obligatorios vacíos en una copia interactiva si los deja editables.

### Pedir una dirección solo para entregas

1. Cree una casilla llamada «Entrega» y un campo de texto «Dirección».
   Seleccione «Dirección» al rellenar el formulario.
2. Marque **Campo obligatorio**, cambie **Siempre** por **Si Entrega** y
   elija **Casilla marcada**. También puede elegir **Casilla sin marcar**
   o una respuesta de una lista desplegable o de un grupo de botones de
   opción, incluso en otra página.
3. Marque y desmarque «Entrega». Un asterisco en la lista indica los campos
   obligatorios en ese momento. Si un campo vuelve a ser opcional, conserva
   la respuesta. Bórrela si no desea compartirla.

Puede guardar una plantilla interactiva en blanco. Antes de aplanar la copia,
rellene todos los campos con asterisco. Los campos condicionales siguen
siendo editables. Para quitar el vínculo antes de guardar, desmarque
**Campo obligatorio**.

Cada campo admite una condición. PriveoPDF la actualiza sin JavaScript.
Otros lectores ven el último estado guardado. Si otra aplicación cambia
una respuesta sin actualizar ese estado, es posible que PriveoPDF rechace
el formulario al volver a abrirlo.

### Calcular una factura de varias páginas

1. Cree campos de texto para las cantidades, los precios y el tipo de IVA.
2. Elija **Añadir un campo calculado** y **Multiplicación (×)**. Seleccione la
   cantidad y el precio, dé un nombre a la línea y dibuje el recuadro del importe.
   Repita el proceso con cada línea.
3. Para el subtotal, elija **Suma de varios campos**. Marque los importes de 2 a
   32 líneas, incluso en distintas páginas. Compruebe la vista previa y dibuje
   el recuadro del subtotal.
4. Para el IVA, elija **Porcentaje (%)**, luego el subtotal y la tasa, en ese
   orden. Introduzca 20 en el campo de la tasa para aplicar el 20 %. Para el
   total, elija **Suma (+)** y sume el subtotal y el IVA.

Cada número usado en un cálculo admite hasta 12 cifras antes del punto o de
la coma y 6 después, sin separador de miles. Los porcentajes se redondean al
céntimo y los demás resultados a 6 decimales. Una entrada vacía deja en blanco
los resultados que dependen de ella. Introduzca 0 para las líneas sin usar.
Un valor no numérico o una división por cero impide guardar la copia.

PriveoPDF recalcula estos campos al escribir, sin JavaScript. Otros lectores
muestran el último resultado guardado. Si cambia los datos en otra aplicación,
un resultado desactualizado puede impedir que la herramienta vuelva a abrir
el formulario.

## Resultado

La copia conserva los campos interactivos de forma predeterminada. En una copia aplanada desaparecen los campos, las respuestas siguen visibles y el texto se puede seleccionar. PriveoPDF vuelve a abrir la copia y comprueba los campos o su presencia en las páginas antes de guardarla.

Si otra aplicación modificó el formulario o falta un valor en el lector, compruébelo en **Formularios PDF**. Para lectores que no muestran los campos interactivos, elija una copia aplanada.

## Límites

Los campos tienen fondo blanco y borde negro. Compruebe que no tapen información impresa. Aplanar permite ediciones posteriores del PDF y mantiene los datos confidenciales. Si el original se abre sin contraseña, la copia pierde las restricciones de uso.

Se admiten hasta 500 páginas, 80 campos y 32 opciones por lista. El texto latino debe caber en el campo, hasta 120 caracteres contando los saltos de línea. Trace rectángulos de al menos 10 puntos de ancho y alto en páginas sin girar. Los campos de solo lectura siguen bloqueados.

Se rechazan los PDF firmados o con contraseña de apertura, los formularios XFA o con scripts o cálculos externos, los campos de contraseña y los campos compartidos entre varias ubicaciones.
