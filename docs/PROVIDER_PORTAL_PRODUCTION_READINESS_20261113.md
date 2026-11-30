# Portal de proveedores: preparación de publicación, 13-nov-2026

## Resultado de la comprobación productiva

El usuario pidió publicar únicamente el portal en un dominio separado, sin
añadir enlaces a landing o PWA de pacientes.

- `proveedores.pruevia.com.mx` no tiene resolución DNS al 13-nov.
- Los dominios versionados de Workers publican raíz, `app`, `api` y `admin`; no
  existe un Worker/subdominio dedicado a proveedores.
- La respuesta productiva de `GET /api/v1/provider-intake` desde el origen de la
  app fue HTTP 200, pero informó `enabled=false`, `documents_enabled=false`,
  datos de responsable/domicilio/contacto legal ausentes y `mail_ready=false`.
- La misma petición con `Origin: https://proveedores.pruevia.com.mx` fue HTTP
  403 (`cors_origin_not_allowed`).
- El HTML actual del landing no contiene un enlace a proveedores. La PWA actual
  se sirve desde `app.pruevia.com.mx`; el portal en el cliente usa el flag
  `PROVIDER_PORTAL_ENABLED`, cuyo valor predeterminado es falso. El Admin en
  `admin.pruevia.com.mx` sigue protegido por Cloudflare Access y no es el portal.

No se hizo cambio de DNS, Worker, CORS, Auth, base de datos, landing ni PWA.
Se omitieron valores personales y secretos; la verificación del endpoint sólo
registró estados y presencia/ausencia de los campos.

## Alcance técnico preparado

La publicación aislada necesitaría un build Flutter distinto con
`PROVIDER_PORTAL_ENABLED=true`, servido por un Worker propio en
`proveedores.pruevia.com.mx`; desplegar la PWA existente en ese host no debe
habilitar el portal para `app.pruevia.com.mx`. También necesita añadir el origen
exacto de proveedores al CORS productivo del API. Landing y PWA de pacientes no
requieren publicar cambios ni mostrar el nuevo acceso.

Esto sólo publicaría el portal cerrado. El alta real se mantendría denegada por
el flag y las restricciones actuales de backend hasta completar la preparación
legal y de correo; por eso no se desplegó una pantalla de registro que no puede
completarse.

## Requisitos antes de habilitar solicitudes

La guía de [reclamación de perfiles](PROVIDER_CLAIM_WORKFLOW.md) y las
migraciones requieren responsable legal, domicilio, correo de privacidad,
aviso integral revisado/versionado y procesador de correo operativo. Las cuentas
requieren confirmación por correo y MFA. Los documentos de proveedores deben
seguir desactivados hasta tener sus controles legales y operativos propios.

La verificación observada no permite inventar los datos faltantes ni afirmar
que el aviso existente para pacientes cubra a representantes de proveedores.
Para terminar la apertura hacen falta los datos legales confirmados y el
procesador de correo aprobado/configurado. Luego se puede publicar el Worker
aislado, ampliar CORS y validar el flujo con cuentas sintéticas sin habilitar
documentos ni tocar la experiencia paciente.
