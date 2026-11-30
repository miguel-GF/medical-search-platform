# Proveedor ficticio para pruebas

**Fecha:** 26-nov-2026  
**Entorno:** SQL Editor de Supabase, proyecto `pruevia-dev` (base compartida con producción)  
**Estado:** preparado; no ejecutado desde esta sesión.

Este bloque crea una organización y proveedor de prueba, una sucursal ficticia y
una invitación limitada a esa sucursal. La marca queda `inactive`, la sucursal
`pending`, y no se crean ofertas ni precios. El usuario debe existir primero en
**Authentication → Users**. Al aceptar la invitación desde el portal, su
membresía pasa a activa.

No es una migración: es un fixture manual, específico para la cuenta de prueba.
No lo ejecutes más de una vez. Si el identificador de usuario no existe o el
proveedor ya fue creado, el bloque falla sin dejar cambios parciales.

## Pasos

1. En **Authentication → Users**, copia el ID del usuario de prueba.
2. Abre **SQL Editor** en `pruevia-dev`.
3. Pega el bloque completo de abajo y sustituye `PEGA_AQUI_EL_USER_ID` por ese ID.
4. Ejecútalo una sola vez.
5. Inicia sesión en el portal con ese usuario y acepta la invitación. El bloque
   no envía correo.

## SQL

```sql
do $$
declare
  v_user_id uuid := 'PEGA_AQUI_EL_USER_ID'::uuid;
  v_org_id uuid;
  v_brand_id uuid;
  v_location_id uuid;
  v_location_org_id uuid;
  v_membership_id uuid;
begin
  if not exists (select 1 from auth.users where id = v_user_id) then
    raise exception 'No existe ese usuario en Authentication → Users';
  end if;

  if exists (
    select 1 from core.provider_brands
    where slug = 'pruevia-proveedor-prueba-no-publicar'
  ) then
    raise exception 'El proveedor ficticio ya existe; no ejecutes el bloque otra vez';
  end if;

  insert into core.organizations (legal_name, trade_name, organization_type)
  values (
    'Pruevia - Proveedor ficticio de prueba - No publicar',
    'Proveedor de prueba',
    'company'
  )
  returning id into v_org_id;

  insert into core.provider_brands (
    name, normalized_name, slug, status, verification_status
  )
  values (
    'PRUEVIA - PROVEEDOR DE PRUEBA - NO PUBLICAR',
    'pruevia proveedor de prueba no publicar',
    'pruevia-proveedor-prueba-no-publicar',
    'inactive',
    'unverified'
  )
  returning id into v_brand_id;

  insert into core.provider_brand_organizations (
    provider_brand_id, organization_id, relationship_type
  )
  values (v_brand_id, v_org_id, 'operator');

  insert into core.provider_locations (
    provider_brand_id, operating_organization_id,
    name, normalized_name, location_type, status
  )
  values (
    v_brand_id, v_org_id,
    'Sucursal ficticia - no publicar',
    'sucursal ficticia no publicar',
    'lab',
    'pending'
  )
  returning id into v_location_id;

  insert into core.provider_location_organizations (
    provider_location_id, organization_id, relationship_type
  )
  values (v_location_id, v_org_id, 'operator')
  returning id into v_location_org_id;

  insert into identity.provider_memberships (
    user_id, organization_id, scope_type, provider_brand_id,
    provider_location_id, role, status
  )
  values (
    v_user_id, v_org_id, 'location', v_brand_id,
    v_location_id, 'location_manager', 'invited'
  )
  returning id into v_membership_id;

  insert into audit.events (
    actor_type, action, entity_schema, entity_table, entity_id, after_data, metadata
  )
  values
    ('system', 'provider.test_fixture_created', 'core', 'organizations', v_org_id,
     jsonb_build_object('legal_name', 'Pruevia - Proveedor ficticio de prueba - No publicar'),
     jsonb_build_object('source', 'supabase_sql_editor', 'non_public_test_fixture', true)),
    ('system', 'provider.test_fixture_created', 'core', 'provider_brands', v_brand_id,
     jsonb_build_object('slug', 'pruevia-proveedor-prueba-no-publicar', 'status', 'inactive'),
     jsonb_build_object('source', 'supabase_sql_editor', 'non_public_test_fixture', true)),
    ('system', 'provider.test_fixture_linked', 'core', 'provider_brand_organizations', v_brand_id,
     jsonb_build_object('organization_id', v_org_id, 'relationship_type', 'operator'),
     jsonb_build_object('source', 'supabase_sql_editor', 'non_public_test_fixture', true)),
    ('system', 'provider.test_fixture_created', 'core', 'provider_locations', v_location_id,
     jsonb_build_object('status', 'pending', 'provider_brand_id', v_brand_id),
     jsonb_build_object('source', 'supabase_sql_editor', 'non_public_test_fixture', true)),
    ('system', 'provider.test_fixture_linked', 'core', 'provider_location_organizations', v_location_org_id,
     jsonb_build_object('provider_location_id', v_location_id, 'organization_id', v_org_id, 'relationship_type', 'operator'),
     jsonb_build_object('source', 'supabase_sql_editor', 'non_public_test_fixture', true)),
    ('system', 'provider.test_membership_invited', 'identity', 'provider_memberships', v_membership_id,
     jsonb_build_object('user_id', v_user_id, 'role', 'location_manager', 'status', 'invited'),
     jsonb_build_object('source', 'supabase_sql_editor', 'non_public_test_fixture', true));

  raise notice 'Listo. ID de invitación: %', v_membership_id;
end
$$;
```

El bloque no se ha ejecutado ni comprobado contra el proyecto remoto. La
estructura se contrastó con las migraciones locales de identidad, proveedor y
auditoría. No pegues contraseñas, tokens ni claves en la documentación.
