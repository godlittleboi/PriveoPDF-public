# Ver PDF

## Para qué sirve

Lea y revise el documento sin modificarlo.

## Cómo usarlo

Arrastre un PDF al lector o selecciónelo en el disco. La rueda, el panel táctil y las flechas arriba y abajo desplazan la vista. **Re Pág** y **Av Pág** avanzan por pantallas. Use las miniaturas o el selector de página para ir a un lugar concreto.

- **Ctrl + rueda** amplía el área bajo el puntero. Los botones **+** y **−** cambian el zoom en cinco puntos entre el 1 y el 400 %. El ajuste de página o de ancho puede superar ese intervalo. La primera vez se ajusta al ancho. Puede cambiarlo en **Ajustes**.
- **Más** o **Ctrl + Mayús + R** activa el modo de lectura al ancho de la ventana. Con **Esc** volverá al zoom anterior.
- **Ctrl + D** o **Más → Añadir marcador a esta página** marca la página actual. Vuelva a ella desde **Más → Marcadores de sesión**. Pulse **Ctrl + D** de nuevo para quitar la marca o elija **Borrar los marcadores de este PDF**. Desaparecen al quitar el PDF de los documentos abiertos o salir de la aplicación.
- Arrastre sobre el texto de una página y pulse **Ctrl + C** para copiar. Haga clic fuera para cancelar la selección. En una página inclinada con OCR, siga la inclinación de la palabra al
  arrastrar en cualquiera de los dos sentidos. Revise el texto copiado,
  sobre todo si las líneas están muy juntas.
- **Ctrl + F** abre la búsqueda en todo el documento. **Intro** y **Mayús + Intro** recorren los resultados resaltados. **Esc** cierra la búsqueda.
- **Más → Exportar una copia…** o **Ctrl + Mayús + S** crea una copia local. Revise el nombre y la carpeta con **Cambiar…**. Si el original cambió, vuelva a abrirlo antes de exportar. Si el nombre ya existe, se añade un número.

### Impresión local

Abra **Más → Imprimir** o pulse **Ctrl + P**. Elija las páginas, el número de copias y una cola local configurada en CUPS. Solo se admiten conexiones USB, de puerto paralelo o de puerto serie reconocidas. Confirme el destino en la segunda ventana. El trabajo se prepara como imágenes de 200 ppp, con un máximo de 256 MiB de píxeles. Se rechazan documentos firmados o protegidos y formularios rellenados. El servicio de impresión del sistema puede conservar copias. La aceptación del trabajo no garantiza que se hayan impreso las páginas. Tras una interrupción, revise la cola antes de repetir la operación.

## Resultado

El documento permanece en **Documentos abiertos**. La lectura por sí sola no crea archivos. La copia exportada se verifica byte a byte y conserva metadatos, texto invisible, adjuntos y protección. Los marcadores de sesión se quedan en el lector. Puede abrir la copia o seguir con otra herramienta. Para prepararla antes de enviarla, consulte [Revisar antes de compartir](share_check.md).

## Límites

Un PDF protegido o dañado puede no abrirse o verse solo en parte. Si el escaneo no tiene texto seleccionable, use [Reconocer texto (OCR)](ocr_pdf.md) en una copia.

La búsqueda distingue los acentos, pero ignora las mayúsculas. Se detiene en 1000 coincidencias y muestra «1000+». Puede fallar en documentos muy largos o dañados.

### Marcadores guardados

Marque páginas con **Ctrl+D** y elija **Más → Marcadores de sesión → Guardar
copia con marcadores**. Los marcadores nuevos llevan el número de página y se
añaden al final del índice. Vuelva a abrir la copia y elija **Más → Marcadores
guardados en el PDF**. La copia exacta se ofrece por separado. La copia con
marcadores conserva los datos privados y rechaza archivos firmados o cifrados e
índices de más de 1000 entradas o 32 niveles.

### Vista, búsqueda y teclado

En **Más**, elija **Dos páginas en paralelo** (**Ctrl+Mayús+2**) o **Girar la
vista a la derecha** (**Ctrl+Mayús+→**). Cada giro añade un cuarto de vuelta.
Los ajustes se restablecen al cambiar de PDF y no modifican el archivo.

Tras **Ctrl+F**, pulse la flecha abajo para ver los resultados con números de
página y fragmentos. Elija una fila y pulse **Intro**.

### Leer con el teclado o un lector de pantalla

Abra **Más → Texto de la página** (**Ctrl+Mayús+T**). Use las flechas
para leer. Mantenga pulsada **Mayús** al desplazarse para seleccionar texto.

- Pulse **Ctrl+Av Pág** o **Ctrl+Re Pág** para cambiar de página.
  Con **Ctrl+G**, escriba un número de página y pulse **Intro**.
- Use **Ctrl+F** para buscar en el PDF. Pulse **Intro** para ir al primer
  resultado a partir de la página actual. **F3** y **Mayús+F3** permiten
  avanzar o retroceder entre los resultados, hasta un máximo de 1 000.
- Pulse **Esc** para volver al PDF en la última página consultada.

El texto se carga página por página en el orden que proporciona el PDF.
Las páginas con más de 100 000 caracteres pueden no estar disponibles. Para
un escaneo sin texto, use [Reconocer texto (OCR)](ocr_pdf.md).

En toda la aplicación, **F6** y **Mayús+F6** cambian entre la barra lateral,
la barra de herramientas y la pantalla actual. **Tab** y **Mayús+Tab** mueven
el foco entre controles. Pulse **F2** en una sesión para cambiarle el nombre.

### Enlaces y correo

Haga clic en un enlace del PDF o elija **Más → Enlaces de la página**
(**Ctrl+Mayús+L**). Elija el destino con las flechas y pulse **Intro**.
Los enlaces internos llevan a la página correspondiente. El lector examina
hasta 256 enlaces por página e ignora scripts, archivos locales y direcciones
no admitidas.

En un enlace HTTPS, compruebe el dominio y la dirección completa, que puede
contener un identificador privado. **Solicitar confirmación** abre una ventana
independiente. Solo al confirmar allí autoriza que el escritorio reciba la
dirección. El navegador podrá contactar con el sitio.

Para adjuntar el PDF, seleccione **Más → Preparar un correo con este PDF…**.
Compruebe el nombre y confirme en la ventana independiente. PriveoPDF ofrece
a su aplicación de correo **document.pdf**, una copia exacta del archivo
guardado con sus datos privados, sin destinatario ni envío automático.
Thunderbird instalado como paquete .deb, como en Linux Mint, la adjunta al
borrador. Sus versiones snap y Flatpak y otras aplicaciones pueden ignorarla.
Si no aparece entre los adjuntos, añada el PDF manualmente. La aplicación de
correo puede sincronizar los borradores. Mantenga PriveoPDF abierto hasta
enviar el mensaje, porque elimina sus copias temporales al salir. Los límites
son 25 MiB por PDF y 100 MiB por sesión.

Ambas acciones requieren el lanzador de Linux, GTK 3, Python GI,
xdg-dbus-proxy y un portal de escritorio compatible. Pulse **Cancelar** antes
de confirmar para abandonar la solicitud. Una vez confirmada, gestione la
solicitud en el navegador o la aplicación de correo.
