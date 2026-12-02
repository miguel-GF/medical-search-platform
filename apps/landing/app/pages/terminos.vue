<script setup lang="ts">
useSeoMeta({ title: 'Términos de uso · Pruevia', description: 'Condiciones de uso de Pruevia: origen y vigencia de la información, relación con laboratorios y corrección de datos.' });
const config = useRuntimeConfig();
const publication = config.public.publication;
const contactEmail = publication.privacyEmail || publication.supportEmail || 'contacto@pruevia.com.mx';
if (publication.siteUrl) useHead({ link: [{ rel: 'canonical', href: `${publication.siteUrl}/terminos` }] });
</script>
<template>
  <main class="container privacy-page">
    <NuxtLink to="/" class="brand"><BrandMark /><span>Pruevia.</span></NuxtLink>
    <span class="eyebrow">TÉRMINOS DE USO</span>
    <h1>Información clara,<br>con sus límites.</h1>
    <p><strong>Versión vigente desde el 2 de diciembre de 2026.</strong> Al usar Pruevia aceptas estos términos. Si no estás de acuerdo, no utilices el servicio.</p>

    <h2>Qué es Pruevia</h2>
    <p>Pruevia es una herramienta informativa que ayuda a identificar los estudios de una orden médica y a comparar opciones de laboratorios y centros de diagnóstico. Pruevia no presta servicios médicos, no realiza estudios, no interpreta resultados y no sustituye la orientación de un profesional de la salud.</p>

    <h2>De dónde viene la información</h2>
    <p>Los nombres de estudios, sucursales, direcciones y precios provienen de fuentes públicas, como los sitios web de los propios laboratorios y registros oficiales (por ejemplo, el directorio DENUE del INEGI y el catálogo CLUES de la Secretaría de Salud), y de proveedores que comparten su información. Pruevia conserva la fuente y la fecha en que observó cada dato.</p>

    <h2>Vigencia de precios y disponibilidad</h2>
    <p>La información puede cambiar sin aviso y <strong>puede no estar actualizada</strong>. Los precios mostrados son de referencia: pueden no incluir promociones, cargos adicionales o condiciones particulares de cada sucursal. Que un estudio aparezca no garantiza que esté disponible en una sede o fecha determinada. Cuando no existe un precio vigente se indica que debe solicitarse cotización; nunca se considera gratuito. <strong>Confirma precio, disponibilidad, preparación y horario directamente con el proveedor antes de acudir.</strong></p>

    <h2>Identificación de estudios y lectura de fotografías</h2>
    <p>La identificación de estudios es automatizada y puede pedir aclaraciones, no reconocer un estudio o equivocarse. La lectura automática de fotografías (OCR) puede contener errores. Revisa siempre el resultado contra tu orden y, si tienes dudas, consulta a tu médico o al laboratorio.</p>

    <h2>Relación con laboratorios y proveedores</h2>
    <p>Salvo que se indique expresamente, Pruevia no está afiliada a los laboratorios que aparecen ni los representa. Mostrar un proveedor no implica recomendación, convenio ni patrocinio. Los nombres y marcas pertenecen a sus titulares y se usan únicamente para identificarlos. Las citas, pagos y la atención se contratan directamente con cada proveedor, bajo sus propias condiciones.</p>

    <h2>Corrección y retiro de información</h2>
    <p>Si representas a un laboratorio o centro de diagnóstico y algún dato es incorrecto, está desactualizado o deseas que se retire, escribe a <a :href="`mailto:${contactEmail}`">{{ contactEmail }}</a> indicando el proveedor, la sucursal y el dato. Procuramos responder en un máximo de 10 días hábiles y, mientras revisamos la solicitud, podemos ocultar la información señalada. Esta vía también está disponible para cualquier persona que detecte un error.</p>

    <h2>Uso permitido</h2>
    <p>Puedes usar Pruevia para fines personales. No está permitido extraer de forma masiva o automatizada su información, interferir con su funcionamiento, intentar acceder a áreas restringidas ni usarlo para fines ilícitos.</p>

    <h2>Responsabilidad</h2>
    <p>En la medida permitida por la ley aplicable, Pruevia no es responsable de decisiones tomadas únicamente con base en la información mostrada, ni de diferencias de precio, disponibilidad o servicio atribuibles a los proveedores. Las decisiones sobre tu salud deben tomarse con un profesional.</p>

    <h2>Privacidad</h2>
    <p>El tratamiento de datos personales se describe en el <NuxtLink to="/privacidad">aviso de privacidad</NuxtLink>.</p>

    <h2>Cambios y ley aplicable</h2>
    <p>Podemos actualizar estos términos; la versión vigente y su fecha se publican en esta página. Estos términos se rigen por las leyes de los Estados Unidos Mexicanos. Para cualquier controversia, las partes se someten a los tribunales competentes de la ciudad de Puebla, Puebla.</p>

    <h2>Contacto</h2>
    <p><template v-if="publication.privacyReady"><strong>{{ publication.privacyController }}</strong>, con domicilio en {{ publication.privacyAddress }}. </template>Escríbenos a <a :href="`mailto:${contactEmail}`">{{ contactEmail }}</a>.</p>
  </main>
</template>
