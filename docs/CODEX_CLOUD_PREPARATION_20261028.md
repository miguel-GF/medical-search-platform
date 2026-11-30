# Preparación de Codex Cloud desde la terminal — 28-oct-2026

## Entorno comprobado y acción ejecutada

El usuario utiliza Codex en terminal. La indicación anterior «Work in → Cloud»
corresponde a otra interfaz. La instalación local comprobada es `codex-cli0.164.0`.
En PowerShell, `codex` seleccionaba el wrapper `.ps1`, bloqueado por la política
existente. Se usó `codex.cmd`, sin modificar esa política.

Comandos disponibles en esa instalación:

```powershell
codex.cmd cloud
codex.cmd cloud list --json --limit 20
codex.cmd cloud status task_e_6ae1f5e1cb44832087fe874fa6a3631a
```

El selector remoto se abrió realmente con `codex.cmd cloud`. Tecla `o`: selector
de entorno; elegir `miguel-GF/medical-search-platform`. Tecla `n`: composición de
una tarea nueva. Se verificó el entorno por su etiqueta visible; no se inventó un
ID a partir del identificador truncado en pantalla.

Se envió una sola tarea de diagnóstico de preparación:

- ID: `task_e_6ae1f5e1cb44832087fe874fa6a3631a`.
- [Abrir tarea remota](https://chatgpt.com/codex/tasks/task_e_6ae1f5e1cb44832087fe874fa6a3631a).
- Título: «Diagnosticar entorno de preparación en Codex Cloud».
- Último estado consultado: **pending**, recibido del servicio; todavía no
  acredita que se ejecutara el diagnóstico o que el proyecto esté listo.
- Una sola tentativa, proyecto correcto confirmado por `environment_label`.

Se cerró el selector local tras la confirmación. No se envió otra vez la tarea.
El CLI `cloud status` devolvió salida1 y etiquetaPENDING: no se interpretó el
código de salida como fallo terminal. La lectura JSON independiente confirmó la
misma tarea pendiente y su URL. Recibo local:
`collectors/artifacts/codex-cloud-preparation-20261028/task-receipt.json`.

## Alcance del diagnóstico remoto

Se pidió informar rama, commit, versiones de Python/Node, dependencias y presencia
de accesos, sin mostrar secretos. Debe comprobar si existe el commit local
`1988fbf`, que en la inspección estaba23 commits por delante de su referencia
remota guardada. Esa comparación no sustituye un fetch fresco de GitHub.

La tarea tiene instrucciones de diagnóstico: no ejecutar SQL, collectors,
pruebas, migraciones, publicaciones, cambios Git ni alteraciones de producción.
No se suministraron credenciales nuevas. No se afirma haber sincronizado GitHub,
trasladado evidencias ignoradas, adaptado todo el proyecto a Linux o configurado
accesos productivos. El catálogo no se trasladó a esta tarea.

El usuario pidió aparte un agente en background para los casos del catálogo.
Se creó `/root/catalog_resume_20261028`, en el host local, con alcance y archivos
propios; inventario remoto inicial4,045 pendientes. Su continuidad depende de
este equipo. Consultar su estado y `docs/CATALOG_RESUME_20261028.md`, si existe,
antes de iniciar otro escritor o transferir la operación a la nube.

## Continuación

1. Consultar el mismo ID remoto; no iniciar otro por una espera o salida1PENDING.
2. Revisar la respuesta de preparación y el commit disponible.
3. Preparar la sincronización del código y evidencia pública necesaria, revisando
   workflows antes de publicar para evitar despliegues ajenos al alcance.
4. Configurar sólo los accesos necesarios mediante secretos del entorno; nunca
   copiar claves a Git o al chat.
5. Comprobar la operación remota real y coordinar al escritor local antes de
   afirmar que el catálogo puede continuar con la computadora apagada.

No confundir una tarea remota aceptada con una operación de catálogo24/7.
El estado de cola y las autorizaciones de cada superficie siguen independientes.

Fuentes oficiales consultadas:
[comandos del CLI](https://learn.chatgpt.com/docs/developer-commands),
[entornos de nube](https://learn.chatgpt.com/docs/environments/cloud-environments).
