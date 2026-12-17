# Firmar PDF

## Para qué sirve

Firme una copia con su certificado o compruebe una firma existente sin conexión.

## Cómo usarlo

1. Revise el PDF definitivo. Para añadir un dibujo, use antes [Editar PDF](edit_pdf.md). Un dibujo solo no firma los datos.
2. Elija **Firmar con certificado**. Mantenga **PAdES-B-B** para vincular el certificado a la firma o elija **CMS** si el destinatario lo requiere.
3. Para añadir una marca visible, active **Mostrar la firma del certificado en una página**. Elija la página y una de las seis posiciones. La vista previa indica dónde aparecerá el recuadro blanco. Compruebe que no tape información importante.
4. Seleccione su archivo PKCS#12 (.p12 o .pfx), introduzca la contraseña y revise el destino. Marque la casilla de consentimiento y pulse **Firmar copia**.

Para comprobar la copia, ábrala y elija **Verificar una firma**. Si obtuvo la huella SHA-256 del certificado por un canal independiente, escriba los 64 dígitos hexadecimales antes de iniciar la verificación. Se admiten espacios y dos puntos. No hace falta contraseña.

## Resultado

La firma es invisible por defecto. El recuadro opcional forma parte de los datos firmados. Incluye el nombre común del certificado, el formato, los primeros 16 caracteres de la huella SHA-256 y la fecha y hora UTC del equipo. Compruebe siempre la firma y la huella completa en la herramienta.

El PDF incluye el certificado público, que puede revelar su identidad. La clave privada permanece en el equipo. El original queda intacto. PriveoPDF comprueba la integridad de la copia y el certificado antes de guardar.

La verificación muestra la huella, el tipo de clave pública y las fechas del certificado en UTC. Si la huella difiere, consulte al firmante antes de confiar en el documento. La comparación comprueba el certificado exacto, incluso por lotes.

### Verificar con pruebas locales

En **Verificar una firma**, elija **Verificar con pruebas locales…**. La verificación básica y por lotes cubre la integridad, la vigencia del certificado y la comparación de la huella.

1. Elija una raíz pública autofirmada y vigente, verificada por otro canal. La aplicación no confía automáticamente en las raíces del sistema ni en los certificados del PDF.
2. Para identificar el certificado del firmante, aporte el certificado público esperado o su huella SHA-256. La coincidencia identifica ese certificado concreto. No acredita la identidad civil del titular.
3. Añada la raíz de la autoridad de sellado de tiempo (TSA) si es distinta. Seleccione juntos los certificados intermedios y las pruebas de revocación de ambas cadenas. Límite de ocho archivos de 2 MiB cada uno, incluidas las raíces. Use un certificado X.509 público por archivo PEM o DER. Mantenga las claves privadas aparte.
4. Elija una lista de revocación vigente por autoridad (CRL, archivo .crl en PEM o DER) o una respuesta OCSP vigente por certificado (.ocsp u .ors en DER). No mezcle los métodos. OCSP requiere un certificado que indique ese servicio. Las pruebas deben indicar la próxima actualización.
5. Pulse **Verificar pruebas**. Revise por separado la coincidencia del certificado, la ruta hasta la raíz, la revocación y el sello de tiempo de la firma. Una ruta establecida puede contener un certificado revocado. Consulte los resultados indeterminados con la autoridad.

La comprobación sin conexión utiliza la hora actual del equipo. Exige certificados vigentes y no reconstruye la validación histórica. Puede verificar un sello RFC 3161 integrado en la firma con la prueba de revocación de la TSA. No solicita un nuevo sello ni descarga pruebas.

## Límites

Solo se admite una firma que cubra todo el archivo. Los indicadores PAdES detectados no acreditan la conformidad jurídica. La hora procede del equipo. En el control básico no se comprueban la identidad, la cadena de confianza, la revocación ni el sello de tiempo. Un certificado autofirmado puede superar el control de integridad. Consulte los [límites de tamaño y clave](protect.md).

El nombre puede abreviarse o sustituirse por X.509 si falta o es incompatible con la fuente. Las páginas muy pequeñas o atípicas pueden impedir la colocación del recuadro. Los lectores que ocultan campos de formulario pueden ocultarlo. En modo por lotes, la página elegida y su consentimiento solo se aplican al PDF seleccionado.
