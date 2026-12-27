# Primeros pasos

En el menú de aplicaciones, **PriveoPDF**, **PriveoPDF DEV** y la beta interna aparecen por separado. Algunas versiones pueden compartir preferencias como el tema y el estado de la barra lateral. Pulse el logotipo o el botón de tres líneas para desplegar la barra.

En el primer inicio puede elegir español, francés o inglés. Para cambiar el idioma más adelante, abra **Ajustes → Idioma**, elija **Español** y pulse **Aplicar**. Reinicie PriveoPDF para aplicar el cambio en toda la interfaz.

En la versión DEV de Linux, active el lector de pantalla del escritorio antes de iniciar la aplicación. Para leer los controles por AT-SPI se necesitan el servicio de accesibilidad local y `xdg-dbus-proxy`. Use **F6** para cambiar de zona y **Tab** para recorrer los controles.

## Instalación en Linux

Consulte las [versiones oficiales](https://github.com/godlittleboi/PriveoPDF-public/releases) desde su navegador para obtener un paquete compatible con su sistema y las instrucciones de verificación. El código fuente público y el paquete instalable se distribuyen por separado.

Si utiliza una copia del código fuente público, siga la guía que incluye en `docs/INSTALL_DEV.md`. Una vez instaladas las dependencias, ejecute `bash tools/launch_priveopdf.sh` desde la raíz del proyecto. Los accesos directos privados de desarrollo y la beta interna se distribuyen por separado.

En una instalación con paquete `.deb`, **Buscar actualizaciones** consulta las versiones públicas tras su confirmación. Cuando hay una versión nueva, puede leer las novedades y abrir la página correspondiente. Use el gestor de paquetes del sistema para instalar el nuevo `.deb` sobre el anterior. Si llegan demasiadas solicitudes desde su dirección de internet, por ejemplo con una VPN, la versión puede anunciarse sin sus novedades, o el mensaje indica cuándo volver a intentarlo y propone abrir la página de descarga. El paquete público prescinde del sistema privado de actualización de desarrollo.

Al desinstalar se conservan los documentos y preferencias. La aplicación no se inicia si falta el aislamiento de red obligatorio.

## Abrir un PDF

En Inicio, suelte sus archivos o pulse **Seleccionar PDF**. Aparecerán en **Documentos abiertos**. También puede elegir una herramienta antes de seleccionar los archivos.

Una sesión conserva 100 documentos abiertos como máximo. Un mensaje cuenta los PDF que no han podido añadirse. La herramienta trabaja igualmente con los que usted le entregue.

Para filtrar las herramientas, elija una categoría encima de las tarjetas. **Convertir** reúne las conversiones a PDF y desde PDF a otros formatos. En pantallas grandes, un ejemplo debajo de cada título explica qué hace la herramienta.

Pulse **Ctrl + F** para ir al buscador. Al escribir se buscará en todas las categorías. Pulse **Intro** para abrir el primer resultado. Pulse la cruz del buscador o **Todas** para volver a ver todas las herramientas.

En una herramienta, puede soltar el PDF en la ventana para usarlo como origen. **Cambiar PDF** y **Añadir PDF** abren el selector en la última carpeta utilizada.

## Modificar un PDF

1. [Elija una herramienta](features/README.md).
2. Seleccione uno o varios archivos locales.
3. Indique las páginas y opciones necesarias.
4. Revise el destino propuesto. De forma predeterminada se creará otro archivo.
5. Inicie la operación. En la misma pantalla aparecerán el archivo creado, su tamaño, la carpeta y el número de páginas cuando se conozca.
6. Pulse **Abrir PDF**, **Abrir carpeta** o **Continuar con…**. Esta última opción permite usar otra herramienta sobre la copia. Si no abre la copia ni continúa con ella, la siguiente herramienta seguirá usando el archivo de origen.

### Acciones y vista previa

El menú **Acciones** permanece visible al desplazarse por la página. También puede abrirlo con un clic derecho en el fondo o con **Alt+M**. En el visor, estos mismos gestos abren el menú **Más**.

- **Ctrl+O** abre el selector de archivos cuando está disponible. **Ctrl+Mayús+S** permite cambiar el destino.
- **Ctrl+Intro** inicia la operación disponible. **Esc** cierra la vista previa o vuelve atrás.
- **Ctrl+Mayús+P** abre **Vista previa** para leer el original. Una vez creados los PDF o las imágenes, **Antes / Después** muestra ambas versiones. Use las flechas junto al número de archivo para cambiar de archivo. **Ctrl+Re Pág** y **Ctrl+Av Pág** recorren los resultados o los originales si solo la columna izquierda contiene varios archivos.
- Al dividir, extraer o reordenar páginas, o al convertir a imágenes o PDF/A, la columna izquierda muestra la página de origen correspondiente. Por ejemplo, la página 1 del segundo archivo puede proceder de la página 3 del original. Desmarque **Vincular páginas** para recorrer las dos páginas por separado.

La vista previa lee las páginas localmente sin añadir la copia a los documentos abiertos. Solo muestra archivos PDF legibles. Si crea un PDF desde otro formato o sustituye el original, solo verá el PDF resultante. En el editor, **Ctrl+K** inserta un enlace. En las demás herramientas abre la lista de herramientas.

Si hay un solo PDF legible abierto, Inicio propone **Ver PDF**. Si hay entre dos y cuatro, propone **Unir PDF**. Cuando el visor o una herramienta detecta una contraseña, se indica la protección en **Documentos abiertos**. Seleccione ese archivo para ver **Desbloquear PDF**.

Si tiene algún problema, consulte [Solución de problemas](troubleshooting.md).

## Menú Más

El menú **Más** de la barra superior ofrece estos comandos.

- **Procesamiento por lotes**. Prepare una acción en una herramienta compatible y elija **Añadir acción preparada** o **Misma acción en otros archivos…**. Compruebe las páginas y los destinos antes de pulsar **Ejecutar cola**. La cola guarda hasta 50 acciones en memoria. Al repetir una tarea se puede reutilizar la contraseña previa confirmación. Las tareas con contraseña se eliminan al cerrar la ventana. Si cancela, se conservan las copias terminadas.
  - Para [aplicar un escenario guardado](features/create_from_pages.md) a varios PDF, elíjalo en la lista. Tras un error o una cancelación, **Volver a poner en cola** recupera únicamente las tareas pendientes reutilizables sin contraseña.
  - Para añadir el mismo anexo a varios documentos, prepare una combinación o inserción. Cada archivo elegido sustituye al primer PDF. Confirme y revise los demás PDF en la cola. La inserción conserva las páginas elegidas y la posición indicada.
  - El giro de todas las páginas, la adición de una página en blanco al final y la división cada N páginas se adaptan a cada documento. Los números introducidos quedan fijos. La división conserva el último grupo incompleto y omite los documentos demasiado cortos para generar dos archivos.
  - Para obtener un archivo por página, elija **Dividir en PDF de una página**, PNG o JPG en la lista. Revise el prefijo de los archivos en la cola antes de empezar.
  - **Archivos de Office → PDF** acepta documentos, libros y presentaciones a la vez. Confirme la exportación de todas las hojas visibles. Para elegir solo algunas hojas, prepare el primer libro en la herramienta de Excel y repita la acción.
  - Para convertir varios PDF, seleccione DOCX, XLSX, PPTX, ODT, ODS u ODP directamente en la lista. Se incluyen todas las páginas. Las diapositivas son imágenes. Revise los demás formatos por si reaparece texto oculto.
- **Privacidad y adjuntos**. Analice el texto potencialmente invisible y los adjuntos antes de limpiar una copia. Quitar XMP puede invalidar un archivo. Puede adjuntar un TXT, PDF, JPG o PNG de hasta 2 MiB o extraer un adjunto de hasta 16 MiB como `.bin` sin abrirlo. Su contenido puede ser peligroso. El informe distingue el texto invisible de los indicios por página, como texto blanco, diminuto o fuera de página, capas, anotaciones ocultas, miniaturas y censuras pendientes. También señala datos de formularios, acciones, posibles revisiones anteriores y archivos incrustados que pueden no figurar en la lista. El texto OCR puede ser útil. El contenido tapado, las imágenes o la información sensible visible pueden pasar inadvertidos. Solo se quita lo seleccionado. Revise el informe de la copia.
- **Cifrado con certificado**. Verifique las huellas con los destinatarios. Incluya su propio certificado entre los ocho certificados RSA posibles para volver a abrir la copia con su clave P12 o PFX. El descifrado crea un archivo sin cifrar.
- **Resumen y traducción sin conexión**. Esta opción aparece solo si llama.cpp y el modelo Qwen están instalados. El paquete `.deb` no los incluye. Elija un intervalo en un PDF de hasta 2000 páginas y uno de los seis idiomas. El texto extraído admite hasta 1 000 000 de bytes UTF-8, incluido el texto oculto. Aplique primero el OCR si es necesario. Qwen y llama.cpp procesan hasta 1500 secciones en este equipo. Las secciones idénticas reutilizan el mismo resultado durante la solicitud. Un documento largo puede tardar horas. Si cancela, se descarta el resultado parcial.

  Para traducir, pruebe a escribir `quarterly report=informe trimestral, Qwen` en el glosario. Un término suelto pide conservar ese nombre. Separe las entradas con comas, hasta 16 términos distintos y 384 bytes UTF-8 en total. El glosario se borra al cambiar de documento. La segunda revisión gramatical opcional requiere más tiempo.

  Elija una sección para comparar ambos textos. **Siguiente aviso** lleva a las secciones marcadas con una exclamación. Revise las cifras, las divisas, los códigos de referencia, los términos que falten y las traducciones muy breves o sin cambios. Revise también las secciones sin avisos. El archivo TXT guarda todo el resultado aunque solo vea una sección. El límite de salida es de 4 000 000 de bytes.

El [visor](features/view.md) dispone de su propio menú **Más** para la vista doble, la rotación temporal y las copias con marcadores. Tras **Ctrl+F**, pulse la flecha abajo para leer los fragmentos. Abrir un enlace HTTPS o preparar un borrador con el PDF guardado requiere una confirmación independiente. El correo puede sincronizar el adjunto incluso sin enviar el mensaje.

## Lector predeterminado de Linux en la versión DEV local

Abra **Ajustes → Lectura de PDF → Elegir PriveoPDF DEV**. Compruebe el
lector actual en la ventana independiente y confirme. El cambio se aplica
de inmediato a su cuenta Linux. Puede abrir varios PDF a la vez desde el
gestor de archivos.

Antes de desinstalar DEV, elija **Restablecer el lector anterior** en el
mismo lugar y confirme. Esta opción está disponible si DEV guardó la
elección anterior y la asociación no ha cambiado desde entonces. Si el
acceso directo no coincide o el escritorio rechaza el cambio, compruebe
las aplicaciones predeterminadas de Linux.
