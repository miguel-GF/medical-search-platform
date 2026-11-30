# Revisión para publicar el portal de proveedores — 20-nov-2026

## Petición y alcance

El usuario pidió probar el portal en producción en un dominio separado y
autoriza reutilizar el responsable y domicilio ya configurados para el landing.
El landing de pacientes y la PWA de pacientes no deben mostrar el acceso. La
revisión conserva cerrado el envío de solicitudes y la carga de documentos hasta
que sus controles legales y de correo estén completos; esto no equivale a la
experiencia operativa completa solicitada.

## Evidencia productiva actual

Lectura HTTP del 20-nov-2026 al Worker/API de producción:

| Comprobación | Resultado |
| --- | --- |
| `GET /api/v1/provider-intake`, sin `Origin` | HTTP 200; `enabled=false`, `documents_enabled=false`, `mail_ready=false`; responsable, domicilio, correo y versión de aviso vacíos |
| La misma ruta con origen `https://app.pruevia.com.mx` | HTTP 200 |
| La misma ruta con origen `https://proveedores.pruevia.com.mx` | HTTP 403 `cors_origin_not_allowed` |
| DNS de `proveedores.pruevia.com.mx` | Sin resolución |
| Landing local ignorado | Tiene responsable, domicilio y correo completos; valores omitidos de este informe y no incorporados a Git |
| Configuración versionada | `PROVIDER_PORTAL_ENABLED` y acceso desde landing desactivados por defecto; Worker dedicado inexistente |

No se hicieron escrituras remotas, cambios de DNS, builds, ni despliegues.

## Contratos y restricciones

- El portal es una variante Flutter de `apps/patient`; requiere compilarlo con
  `PROVIDER_PORTAL_ENABLED=true` y desplegarlo en un Worker/origen propio.
- Añadir el origen HTTPS exacto del portal a `ALLOWED_ORIGINS` de producción es
  necesario. No implica habilitar una ruta desde el landing o la PWA paciente.
- `enabled=true` en `identity.provider_intake_settings` está condicionado por
  `privacy_reviewed=true` y `mail_processor` no vacío. La API informa actualmente
  `mail_ready=false`.
- El aviso que renderiza el portal advierte que aún faltan plazos de conservación
  y encargados en el aviso integral. No es correcto marcar la revisión legal
  como hecha ni configurar un procesador ficticio para satisfacer la restricción.
- La carga de documentos permanece protegida por `PROVIDER_DOCUMENTS_ENABLED=false`
  y por `documents_enabled=false`; ambos deben seguir cerrados en el piloto.
- Los datos del responsable y domicilio del landing pueden copiarse a los campos
  públicos del portal conforme pidió el usuario, sin incluirlos en configuración
  pública versionada, logs o builds. El correo de privacidad debe confirmarse
  antes de copiarlo; no se infiere de esta autorización.

## Propuesta preparada para aprobación

### Opción 1 — portal visible, registro cerrado

Publicar un Worker aislado en `proveedores.pruevia.com.mx`, habilitar su cliente
Flutter y su origen HTTPS en CORS, y copiar responsable/domicilio desde la
configuración privada del landing a la configuración del portal. Confirmar por
separado el correo de privacidad antes de publicarlo. Mantener
`enabled=false` y documentos cerrados. No agregar enlaces al landing o PWA.

Esto permite revisar la pantalla de acceso y el aviso en producción, pero no
permite crear una cuenta ni probar el expediente si el usuario no tiene ya una
cuenta y membresía de proveedor autorizadas.

### Opción 2 — abrir solicitudes reales

Además de lo anterior, requiere un aviso integral de proveedores con conservación
y encargados confirmados, revisión de ese aviso, un servicio de correo operativo
y probado para confirmación y seguimiento, contacto de privacidad, y un piloto
acotado con prueba integral y recuperación. Sólo entonces se pueden marcar las
puertas correspondientes y habilitar `enabled=true`. No se habilitan documentos.

El estado actual no acredita estos requisitos; por tanto no hay un cambio honesto
de configuración que permita abrir el alta ahora sin saltar controles.

## Impacto, verificación y recuperación

El portal mostraría públicamente el contacto legal que el usuario autorizó
reutilizar. El origen separado reduce el acoplamiento, pero publicar el portal y
añadir CORS amplía la superficie pública del Worker. La verificación posterior
debe confirmar DNS/HTTPS, HTTP 200 del portal, CORS sólo para orígenes permitidos,
API de intake con gates esperados, Auth/TOTP y que landing/PWA no tengan enlaces
ni cambios. Para recuperar, retirar la ruta/custom domain del Worker, eliminar
el origen proveedor de CORS y restaurar la configuración de intake anterior; no
borrar expedientes o cuentas creados.

## Actualización: 20-nov-2026 — portal de prueba solicitado

El usuario precisó que quiere un acceso separado para operar con un proveedor
de prueba, sin abrir el registro público ni documentos, y autorizó reutilizar el
correo público del landing para que el reenvío existente lo entregue a su Gmail.

- Corrección de sesión: Wrangler 4.131.1 sí está autenticado en esta terminal y
  el perfil tiene permisos de Workers. El paquete API usa ese Wrangler. Se
  comprobaron los ajustes de Email Routing sin mostrar el destino personal: el
  alias público del landing aparece en una regla activa y el destino está
  verificado. El reenvío entrante está listo; el envío saliente de Cloudflare
  no está habilitado, y el estado SMTP de Supabase no se pudo confirmar.
- Se preparó localmente un Worker independiente para
  `proveedores.pruevia.com.mx`, se añadió sólo ese origen a CORS, y se compiló la
  web con el portal habilitado únicamente en ese host. El responsable, domicilio
  y alias de privacidad vienen del archivo privado local de landing y sólo se
  incorporan al artefacto de ese dominio; no se guardan en Git. API y documentos
  siguen con sus gates cerrados. No se cambió landing ni PWA paciente.
- `dart analyze lib/src/provider_portal.dart` y el test aislado del selector por
  host pasaron. La prueba general filtrada por “provider” también alcanzó una
  expectativa preexistente del texto de sucursales que falló; no es un fallo de
  portal. Los `wrangler deploy --dry-run` de API y Worker terminaron sin publicar.
- El API público de prueba Android respondió `registered_count=1`,
  `active_count=0`, `phase=recruiting`; el registro no cayó a cero.
- El servicio Auth responde usando la clave local, pero PostgREST no expone el
  esquema `identity` y no hay token de administración de Supabase disponible.
  La conexión al pooler PostgreSQL local de `.temp` agotó el tiempo. Sin una vía
  administrativa de base no se puede crear de forma auditable la organización,
  marca y membresía de prueba que permitirían operar dentro del portal. No se
  creó usuario ni membresía, no se envió correo y no hubo escrituras remotas.

### Publicación acotada: 21-nov-2026

El usuario reiteró que quería poder revisar el portal de proveedores separado,
con una cuenta de prueba propia y sin abrir solicitudes generales. Wrangler sí
tenía una sesión activa. Se desplegó:

- API `pruevia-api`: `fa2964ac-6dca-41c8-bbae-7db3c1c5d4ac`, añadiendo únicamente
  `https://proveedores.pruevia.com.mx` a la lista CORS.
- Portal `pruevia-providers`: `dcbd5f9d-e04d-464b-8ba3-1ed8fec1a608`, en el
  subdominio aislado `https://proveedores.pruevia.com.mx`.

El build Flutter habilita el portal sólo en ese host, muestra el responsable,
domicilio y alias de privacidad configurados en privado para el landing, y
mantiene el registro público y los documentos desactivados. No se añadieron
enlaces en landing/PWA paciente.

Verificación posterior por HTTP: portal, landing, PWA paciente y salud API
respondieron 200; `GET /api/v1/provider-intake` desde el portal respondió 200
con CORS del origen exacto, `enabled=false`, `documents_enabled=false` y
`mail_ready=false`; un origen ajeno recibió 403. Android sigue con 1 registrada,
0 activas y `recruiting`. `dart analyze` y el test aislado del selector por host
pasaron. En la prueba filtrada más amplia también falló una expectativa
preexistente del texto de sucursales, ajena al cambio del portal.

El usuario todavía no puede iniciar sesión como proveedor de prueba: no se creó
cuenta ni membresía. La clave local valida Auth, pero REST no expone el esquema
`identity`; el host y puerto del pooler aceptan TCP, pero no hay contraseña de
PostgreSQL en los archivos locales y `psql` responde `fe_sendauth: no password
supplied`. Tampoco hay token administrativo de Supabase en esta sesión. El
reenvío entrante del alias está
activo y su destino verificado; el envío saliente de Cloudflare está apagado y
el SMTP de Supabase aún no se ha comprobado. Siguiente paso: recuperar la vía
administrativa de Supabase para crear con auditoría un tenant de prueba no
publicable y una membresía limitada; probar el flujo de correo y el acceso MFA.
No habilitar registro general ni documentos. No pegar claves en el chat.

### Operación del proveedor — actualización 21-nov-2026

Se conectó al portal la lectura de membresías, la aceptación de invitaciones y la
solicitud de correcciones en sucursales autorizadas. Las correcciones permitidas
son nombre, dirección/localidad, código postal, teléfono, WhatsApp, correo
público y sitio web; quedan como solicitudes privadas y requieren revisión del
equipo antes de publicarse. También se muestran sus estados. No se permite editar
ofertas o precios directamente; esos cambios no cuentan con un flujo seguro de
propuesta desde este portal.

Se corrigió el formato de respuesta de `GET /api/v1/provider/memberships` y
`GET /api/v1/provider/claims` para que el cliente reciba `{items: [...]}` como
espera. `dart analyze` de los archivos afectados y `npm run typecheck` del API
pasaron. El Worker API quedó en `ae11d63f-7d98-4150-804b-9f26334f358c`; el
portal aislado quedó finalmente en `445a8f32-7790-4a50-9a59-d8ac0c812caa`.

Verificación posterior: portal, API health e intake respondieron 200; CORS
devolvió sólo el origen exacto del portal; un origen ajeno recibió 403 y una
consulta anónima de membresías recibió 401. `enabled=false`,
`documents_enabled=false` y `mail_ready=false` siguen intactos. No había una
sesión de proveedor para probar aceptación de una invitación o solicitud real de
corrección. No se creó usuario, organización, oferta o membresía y no se envió
correo.

Para considerar terminada la operación real aún se requiere un acceso de prueba
creado con la vía administrativa autorizada; validar correo saliente y recuperación
de cuenta; y definir y construir el flujo revisado de cambios de catálogo/precios.
No abrir solicitudes generales ni documentos en tanto sigan pendientes las
revisiones legal y operativa del flujo.

### Propuestas de precio preparadas localmente — 21-nov-2026

Se preparó una migración aditiva
`20261121100000_provider_price_proposals.sql`, rutas de API, una captura en el
portal y revisión en Admin. La propuesta sólo puede referirse a una oferta y
alcance ya existentes para una membresía activa con rol de edición; exige un
importe positivo, tipo/canal, condiciones, explicación y fuente HTTPS opcional.
No crea ofertas ni conceptos clínicos. Cada envío queda como observación
`candidate`; Admin puede aprobarlo o rechazarlo con motivo. Aprobar inserta una
nueva versión de tarifa, enlaza la observación y conserva la versión anterior.
Un rechazo conserva la evidencia como `rejected`.

`dart analyze` de los archivos del portal, `npm run typecheck` de API/Admin y
`npm run build` de Admin pasaron. La compilación web aislada de proveedores
terminó correctamente. **No se desplegó esta parte.** El control de orden de
migraciones no pudo consultar el ledger remoto porque esta sesión no tiene
`SUPABASE_ACCESS_TOKEN`; `npx supabase@2.116.0 migration list --linked` devolvió
`Access token not provided`. La contraseña PostgreSQL tampoco está disponible.
Por eso no es seguro publicar el nuevo cliente ni API: sus rutas dependen de las
funciones de esta migración.

Todavía falta aplicar/verificar esta migración con una sesión administrativa,
desplegar en orden API y portal, comprobar con una membresía real en staging o
una sesión de prueba y confirmar que Admin publique sólo después de aprobar.
También siguen pendientes la cuenta/membresía de prueba, comprobar el correo
saliente y el alta de ofertas nuevas. El registro general y los documentos siguen
cerrados.

Se añadió localmente recuperación de contraseña por correo, con confirmación de
la nueva contraseña y regreso al inicio de sesión/MFA. Requiere que Supabase Auth
envíe el correo y permita el redirect exacto del subdominio; ambos puntos siguen
sin verificar, por lo que la recuperación no está publicada ni se anuncia como
operativa.

## Actividad de Supabase

La documentación oficial indica que los proyectos Free pueden pausarse tras una
semana de actividad insuficiente. Las solicitudes reales frecuentes suelen
ayudar, pero no garantizan evitar la pausa. Pro, Team y Enterprise no se pausan
por inactividad. Fuente: [Project Pausing](https://supabase.com/docs/guides/platform/free-project-pausing)
y [FAQ oficial](https://supabase.com/kb/faqs/platform/free-project-pausing).

No se añade un cron sintético ni se cambia el plan. Si el proyecto debe estar
disponible sin depender del tráfico, la alternativa es un plan de pago; eso
requiere una decisión separada de costo.
