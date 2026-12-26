# Proteger PDF

## Para qué sirve

Proteja el PDF con una contraseña, firme una copia con certificado o compruebe la integridad de un archivo firmado.

## Cómo usarlo

Elija un PDF en **Proteger PDF**. En **Proteger con contraseña**, escriba una contraseña larga y confírmela. **Mostrar** y **Ocultar** permiten revisarla. Guárdela en un lugar seguro. PriveoPDF no puede recuperarla.

Para limitar el uso, seleccione las restricciones que desee. Introduzca y confirme una **Contraseña de propietario** distinta. Manténgala en secreto y comparta con los destinatarios solo la de apertura. Si no impone restricciones, basta con la contraseña de apertura. La selección se restablece al cambiar de documento o salir de la herramienta.

Revise el destino o elija otro con **Cambiar…** y pulse **Proteger PDF**. Puede cancelar durante el proceso.

**Reemplazar este PDF** conserva el nombre del archivo y elimina la versión anterior tras finalizar correctamente. Requiere confirmación y se desmarca al cambiar de documento o salir. Un error o una cancelación antes de guardar deja intacto el archivo anterior.

Para firmar o verificar una copia, siga los pasos de [Firmar PDF](sign_pdf.md). Las opciones PAdES-B-B y CMS, el consentimiento antes de firmar y la comprobación opcional de la huella son los mismos. La verificación no crea ningún archivo.

## Resultado

La firma añade una revisión a una copia y conserva las páginas originales. Se comprueban la copia firmada y la huella del certificado antes de guardarla. Para mostrar el recuadro firmado, elija la página y la posición como en [Firmar PDF](sign_pdf.md). Para añadir una marca dibujada, use [Editar PDF](edit_pdf.md) antes de firmar.

La verificación indica si la firma cubre todo el archivo y los datos firmados siguen intactos. Compare la huella SHA-256 mostrada con la que le facilite el firmante por otro canal de confianza.

En el modo de contraseña, el PDF se cifra con AES-256. PriveoPDF vuelve a abrir la copia para comprobar los permisos y, si hay restricciones, ambas contraseñas. **Abrir PDF** muestra su estado protegido y ofrece [Desbloquear PDF](unlock_pdf.md). Para leerlo manteniendo la protección, use su lector habitual. El original se conserva salvo si confirma el reemplazo.

## Límites

Se admiten hasta 127 bytes en UTF-8, sin caracteres nulos ni saltos de línea. Las letras acentuadas pueden ocupar varios bytes. Se respetan los espacios. No se admite una contraseña que algunos lectores cambiarían o rechazarían: ², µ, ½, emoji, espacio de no separación, hebreo o árabe mezclado con otros caracteres. Los campos se vacían al iniciar el proceso o salir. La contraseña solo se usa en memoria y no se guarda en preferencias ni registros. No se garantiza el borrado físico inmediato de todas las copias en memoria.

Para proteger o firmar se rechazan los PDF cifrados, firmados digitalmente o cuya integridad no se pueda verificar. Para cambiar una contraseña, desbloquee antes una copia.

La firma admite PDF de hasta 32 MiB y archivos PKCS#12 protegidos con contraseña de hasta 2 MiB. El certificado debe estar vigente y permitir firmar con una clave RSA de al menos 2048 bits o EC de al menos 256 bits. Se añade a la copia una firma separada SHA-256 sin sello de tiempo externo ni cadena de certificados intermedios.

La verificación local admite un PDF sin cifrar de hasta 36 MiB con una única firma separada compatible (CMS o CAdES con SHA-256, SHA-384 o SHA-512). Si se añadieron datos después de firmar, no se confirma la integridad del archivo completo. La verificación básica no valida la identidad del firmante, la cadena de confianza, la revocación ni la fecha de firma. Una firma íntegra puede utilizar un certificado autofirmado.

Algunos lectores ignoran las restricciones. No se pueden impedir las capturas ni que alguien con la contraseña de apertura cree una copia desbloqueada. Las restricciones de edición se extienden a las anotaciones, los formularios y el montaje de páginas. Se permite el uso de herramientas de accesibilidad. El cifrado conserva los metadatos y no garantiza la conformidad con PDF/A.

Para la verificación opcional con una raíz local, consulte [Firmar PDF](sign_pdf.md).
