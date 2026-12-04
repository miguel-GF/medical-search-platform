-- Admin switch to suspend or reactivate a provider brand (4-dic-2026).
--
-- core.provider_brands.status already gates every public read path
-- (api_search_scoped_v1, package resolution, provider/service detail and the
-- provider portal price scopes filter b.status = 'active'). This migration adds
-- the audited admin mutation that flips it, and widens the admin list so every
-- brand is reachable. Offers, prices and evidence are kept untouched, so
-- reactivating restores the provider exactly as it was.
begin;

create or replace function public.api_admin_set_provider_status(
  p_provider_brand_id uuid,
  p_status text,
  p_reason text default null,
  p_reviewer_user_id uuid default null,
  p_request_id text default null
)
returns jsonb
language plpgsql
security definer
set search_path = public, core, audit, ingest
as $$
declare
  v_before text;
  v_reason text := nullif(trim(coalesce(p_reason, '')), '');
  v_request_id text := nullif(trim(p_request_id), '');
  v_replay jsonb;
begin
  if p_reviewer_user_id is null or not exists (select 1 from auth.users where id = p_reviewer_user_id) then raise exception 'Reviewer is required'; end if;
  if p_status not in ('active', 'suspended') then raise exception 'Invalid provider status'; end if;
  if length(coalesce(p_reason, '')) > 1000 then raise exception 'Reason is too long'; end if;
  select status into v_before from core.provider_brands where id = p_provider_brand_id for update;
  if not found then raise exception 'Provider brand does not exist'; end if;

  v_replay := ingest.admin_request_replay(v_request_id, 'provider_brand.status_changed', 'core', 'provider_brands', p_provider_brand_id, jsonb_build_object('status', p_status));
  if v_replay is not null then return jsonb_build_object('provider_id', p_provider_brand_id, 'status', v_replay->>'status'); end if;
  if v_before not in ('active', 'suspended') then raise exception 'Provider status cannot be changed from the panel'; end if;
  if v_before = p_status then return jsonb_build_object('provider_id', p_provider_brand_id, 'status', v_before); end if;

  update core.provider_brands set status = p_status where id = p_provider_brand_id;

  insert into audit.events(actor_user_id, actor_type, action, entity_schema, entity_table, entity_id, before_data, after_data, request_id, metadata)
  values (p_reviewer_user_id, 'admin', 'provider_brand.status_changed', 'core', 'provider_brands', p_provider_brand_id,
    jsonb_build_object('status', v_before), jsonb_build_object('status', p_status), v_request_id,
    jsonb_build_object('reason', v_reason, 'request_id', v_request_id, 'status', p_status));
  return jsonb_build_object('provider_id', p_provider_brand_id, 'status', p_status);
end;
$$;

create or replace function public.api_admin_providers(p_limit integer default 100)
returns table(provider_id uuid, provider_name text, status text, verification_status text, locations_count bigint, active_offers_count bigint)
language sql
stable
security definer
set search_path = public, core, supply
as $$
select b.id, b.name, b.status, b.verification_status,
  (select count(*) from core.provider_locations l where l.provider_brand_id=b.id and l.status='active'),
  (select count(*) from supply.offers o where o.provider_brand_id=b.id and o.status='active')
from core.provider_brands b
order by b.name
limit greatest(1, least(coalesce(p_limit,100),1000));
$$;

revoke all on function public.api_admin_set_provider_status(uuid, text, text, uuid, text) from public, anon, authenticated;
grant execute on function public.api_admin_set_provider_status(uuid, text, text, uuid, text) to service_role;
revoke all on function public.api_admin_providers(integer) from public, anon, authenticated;
grant execute on function public.api_admin_providers(integer) to service_role;

commit;
