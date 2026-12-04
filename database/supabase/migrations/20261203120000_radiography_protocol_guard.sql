-- Radiography protocol guard (D-006 approved 2026-12-03).
-- Generated from collectors/artifacts/imaging-integration-20261108/candidate-v6
-- (sql_sha256 7237a11381be3dcbb6ed1ed370b0d935f514c8542d821258280246b02e62ffa4).
-- Aborts if any pinned function base, owner, ACL or config changed.
set local lock_timeout='250ms';
set local statement_timeout='10s';
set local idle_in_transaction_session_timeout='15s';
do $$ begin
 if md5(pg_get_functiondef('catalog.search_items(text,text,uuid,integer)'::regprocedure))<>'b3a7f87d485dc5a5a711e2b664c7a720'
 or not exists(select 1 from pg_proc p where p.oid='catalog.search_items(text,text,uuid,integer)'::regprocedure
  and pg_get_userbyid(p.proowner)='postgres'
  and p.proacl::text is not distinct from '{postgres=X/postgres}'
  and to_jsonb(p.proconfig)='["search_path=pg_catalog"]'::jsonb)
 then raise exception 'Reviewed function base or permissions changed'; end if;
end $$;
do $$ begin
 if md5(pg_get_functiondef('public.api_resolve_package_links_legacy(jsonb,text,double precision,double precision,uuid,integer)'::regprocedure))<>'a08145ff11e793982e335058c88060f1'
 or not exists(select 1 from pg_proc p where p.oid='public.api_resolve_package_links_legacy(jsonb,text,double precision,double precision,uuid,integer)'::regprocedure
  and pg_get_userbyid(p.proowner)='postgres'
  and p.proacl::text is not distinct from '{postgres=X/postgres,service_role=X/postgres}'
  and to_jsonb(p.proconfig)='["search_path=public, catalog, core, supply, geo, gis, extensions"]'::jsonb)
 then raise exception 'Reviewed function base or permissions changed'; end if;
end $$;
do $$ begin
 if md5(pg_get_functiondef('public.api_resolve_search_v4(text,text,double precision,double precision,uuid,integer)'::regprocedure))<>'eb2a8f5d7ea847ae74892fb8210eaf2c'
 or not exists(select 1 from pg_proc p where p.oid='public.api_resolve_search_v4(text,text,double precision,double precision,uuid,integer)'::regprocedure
  and pg_get_userbyid(p.proowner)='postgres'
  and p.proacl::text is not distinct from '{postgres=X/postgres,service_role=X/postgres}'
  and to_jsonb(p.proconfig)='["search_path=public, catalog, supply, core"]'::jsonb)
 then raise exception 'Reviewed function base or permissions changed'; end if;
end $$;
do $$ begin
 if md5(pg_get_functiondef('public.api_resolve_search_v4_links_legacy(text,text,double precision,double precision,uuid,integer)'::regprocedure))<>'d831c25cf7024a846af2955a7a3c3e1a'
 or not exists(select 1 from pg_proc p where p.oid='public.api_resolve_search_v4_links_legacy(text,text,double precision,double precision,uuid,integer)'::regprocedure
  and pg_get_userbyid(p.proowner)='postgres'
  and p.proacl::text is not distinct from '{postgres=X/postgres,service_role=X/postgres}'
  and to_jsonb(p.proconfig)='["search_path=public"]'::jsonb)
 then raise exception 'Reviewed function base or permissions changed'; end if;
end $$;
do $$ begin
 if md5(pg_get_functiondef('public.api_resolve_package(jsonb,text,double precision,double precision,uuid,integer)'::regprocedure))<>'930f9943ec8deeb2eb26d1b23377bf21'
 or not exists(select 1 from pg_proc p where p.oid='public.api_resolve_package(jsonb,text,double precision,double precision,uuid,integer)'::regprocedure
  and pg_get_userbyid(p.proowner)='postgres'
  and p.proacl::text is not distinct from '{postgres=X/postgres,service_role=X/postgres}'
  and to_jsonb(p.proconfig)='["search_path=public, catalog, core, supply, geo, gis, extensions"]'::jsonb)
 then raise exception 'Reviewed function base or permissions changed'; end if;
end $$;
do $$ begin
 if md5(pg_get_functiondef('public.api_resolve_ocr_package(jsonb,text,double precision,double precision,uuid,integer)'::regprocedure))<>'99f775a4411bfde5a71b23f7cb26f094'
 or not exists(select 1 from pg_proc p where p.oid='public.api_resolve_ocr_package(jsonb,text,double precision,double precision,uuid,integer)'::regprocedure
  and pg_get_userbyid(p.proowner)='postgres'
  and p.proacl::text is not distinct from '{postgres=X/postgres,service_role=X/postgres}'
  and to_jsonb(p.proconfig)='["search_path=public, catalog, core, supply, geo, gis, extensions"]'::jsonb)
 then raise exception 'Reviewed function base or permissions changed'; end if;
end $$;
do $$ begin
 if md5(pg_get_functiondef('catalog.resolve_items_v6(text,text,uuid,integer)'::regprocedure))<>'7c62bffb4201de36a7b37d194de562af'
 or not exists(select 1 from pg_proc p where p.oid='catalog.resolve_items_v6(text,text,uuid,integer)'::regprocedure
  and pg_get_userbyid(p.proowner)='postgres'
  and p.proacl::text is not distinct from '{postgres=X/postgres,service_role=X/postgres}'
  and to_jsonb(p.proconfig)='["search_path=pg_catalog"]'::jsonb)
 then raise exception 'Reviewed function base or permissions changed'; end if;
end $$;

-- ISOLATED PROPOSAL. NOT EXECUTED. No migration number or activation authorization.
-- No public table access. Source contract is immutable; recovery deactivates the
-- new catalogue identity rather than deleting clinical history.
create table health.imaging_protocols (
 service_id uuid primary key references health.services(catalog_item_id) on delete restrict,
 contract_version integer not null check(contract_version=1),
 acquisition_variant text not null check(acquisition_variant in ('radiography','teleradiography','unspecified')),
 projection_set_complete boolean not null,
 view_count integer check(view_count between 1 and 50),
 patient_posture text check(patient_posture in ('upright','decubitus_unspecified','supine','prone','lateral_decubitus')),
 comparative boolean,
 source_review_id text not null,
 source_contract_sha256 text not null check(source_contract_sha256 ~ '^[a-f0-9]{64}$'),
 source_normalized_title text not null check(length(source_normalized_title)>0),
 clinical_contract jsonb not null check(jsonb_typeof(clinical_contract)='object'),
 created_at timestamptz not null default now(),
 check(source_normalized_title=clinical_contract->>'normalized_alias'),
 check(service_id=(clinical_contract->>'item_id')::uuid),
 check(clinical_contract ?& array['item_id','normalized_alias','canonical_name','anatomy_code',
  'laterality','contrast_mode','acquisition_variant','projection_set_complete','view_count',
  'patient_posture','comparative','views'])
);
create table health.imaging_protocol_views (
 service_id uuid not null references health.imaging_protocols(service_id) on delete restrict,
 ordinal integer not null check(ordinal between 1 and 50),
 projection_code text not null check(projection_code in ('AP','PA','lateral','oblique','axial','tangential','unspecified')),
 projection_side text check(projection_side in ('left','right')),
 patient_posture text check(patient_posture in ('upright','decubitus_unspecified','supine','prone','lateral_decubitus')),
 angle_degrees numeric check(angle_degrees between 0 and 360),
 primary key(service_id,ordinal)
);
create function health.validate_radiography_protocol_service() returns trigger
language plpgsql set search_path=pg_catalog as $$
begin
 if not exists(select 1 from health.services s where s.catalog_item_id=new.service_id
  and s.service_type='imaging' and s.modality='radiography')
 then raise exception 'Explicit radiography service required'; end if;
 return new;
end $$;
create trigger imaging_protocol_service_guard before insert on health.imaging_protocols
for each row execute function health.validate_radiography_protocol_service();

create function health.preserve_reviewed_radiography_contract() returns trigger
language plpgsql set search_path=pg_catalog as $$
begin
 raise exception 'Reviewed radiography history is immutable; deactivate the identity or prepare a new reviewed version';
end $$;
create trigger imaging_protocol_history_guard before update or delete on health.imaging_protocols
for each row execute function health.preserve_reviewed_radiography_contract();
create trigger imaging_protocol_views_history_guard before update or delete on health.imaging_protocol_views
for each row execute function health.preserve_reviewed_radiography_contract();

alter table health.imaging_protocols enable row level security;
alter table health.imaging_protocol_views enable row level security;
revoke all on health.imaging_protocols,health.imaging_protocol_views from public,anon,authenticated,service_role;
grant select on health.imaging_protocols,health.imaging_protocol_views to service_role;
revoke all on function health.validate_radiography_protocol_service(),
 health.preserve_reviewed_radiography_contract() from public,anon,authenticated,service_role;

-- ISOLATED PROPOSAL. NOT EXECUTED. D-006 REQUIRED BEFORE REMOTE EVALUATION.
-- This helper only rejects/downgrades existing candidates. It never learns an alias.
-- Requires the protocol schema and reviewed source_normalized_title column.
create function health.radiography_protocol_gate(
 p_query text,p_service_id uuid,p_explicit_selection boolean default false
) returns text language plpgsql stable parallel safe set search_path=pg_catalog as $$
declare
 protocol record; service record; normalized text; canonical text; source_tokens text[];
 request_tokens text[]; requested_views text[]; declared_views text[];
 token text; source_title text; stop_words text[];
begin
 select s.* into service from health.services s join catalog.items i
  on i.id=s.catalog_item_id and i.status='active' where s.catalog_item_id=p_service_id;
 if not found then
  if exists(select 1 from catalog.items i join catalog.domains d on d.id=i.domain_id
   where i.id=p_service_id and i.status='active' and d.code<>'health_diagnostics')
  then return 'not_applicable'; end if;
  return 'reject';
 end if;
 normalized:=core.normalized_text(p_query);
 select n.normalized_name into canonical from catalog.item_names n
  where n.item_id=p_service_id and n.is_primary order by n.created_at desc limit 1;
 select p.* into protocol from health.imaging_protocols p where p.service_id=p_service_id;
 if not found then
  -- Preserve an already approved, complete literal identity as a nominal order.
  -- This does not establish its missing acquisition details. Added AP/PA, side,
  -- contrast, quantity or any nonliteral query still requires clarification.
  if service.service_type='imaging' and service.modality='radiography' then
   if nullif(normalized,'') is not null and normalized=canonical then return 'legacy_literal'; end if;
   return 'clarify';
  end if;
  return 'not_applicable';
 end if;
 if service.service_type<>'imaging' or service.modality is distinct from 'radiography'
  or not protocol.projection_set_complete then return 'clarify'; end if;
 source_title:=protocol.source_normalized_title;
 if nullif(normalized,'') is null or nullif(source_title,'') is null then return 'reject'; end if;
 -- A later change to a name, service, anatomy or stored view must invalidate
 -- this reviewed snapshot, not silently acquire its original approval.
 if service.laterality is distinct from protocol.clinical_contract->>'laterality'
  or service.contrast_mode is distinct from protocol.clinical_contract->>'contrast_mode'
  or canonical is distinct from core.normalized_text(protocol.clinical_contract->>'canonical_name')
  or protocol.source_normalized_title is distinct from protocol.clinical_contract->>'normalized_alias'
  or protocol.acquisition_variant is distinct from protocol.clinical_contract->>'acquisition_variant'
  or protocol.projection_set_complete is distinct from (protocol.clinical_contract->>'projection_set_complete')::boolean
  or protocol.view_count is distinct from (protocol.clinical_contract->>'view_count')::integer
  or protocol.patient_posture is distinct from protocol.clinical_contract->>'patient_posture'
  or protocol.comparative is distinct from (protocol.clinical_contract->>'comparative')::boolean
  or (select count(*) from health.service_anatomy a where a.service_id=p_service_id and a.role='target')<>1
  or not exists(select 1 from health.service_anatomy a join health.anatomical_sites n on n.id=a.anatomical_site_id
   where a.service_id=p_service_id and a.role='target' and n.status='active'
    and n.code=protocol.clinical_contract->>'anatomy_code')
  or (select jsonb_agg(jsonb_build_object('projection_code',v.projection_code,'projection_side',v.projection_side,
       'patient_posture',v.patient_posture,'angle_degrees',v.angle_degrees) order by v.ordinal)
      from health.imaging_protocol_views v where v.service_id=p_service_id)
      is distinct from protocol.clinical_contract->'views'
 then return 'clarify'; end if;
 declared_views:=array(select distinct v.projection_code from health.imaging_protocol_views v
  where v.service_id=p_service_id order by v.projection_code);
 if cardinality(declared_views)=0 or 'unspecified'=any(declared_views) then return 'clarify'; end if;
 -- A reviewed full source/canonical name supplies its nominal protocol, not an
 -- inferred quantity of exposures. Its attributes were fixed by the import.
 if normalized=source_title or normalized=canonical then return 'pass'; end if;
 -- This first gate deliberately does not interpret negation, eponyms, plural
 -- views, quantitative series, synonyms or typos as an equivalent protocol.
 -- Unknown words must remain a clarification, never a silent selection bypass.
 stop_words:=array['radiografia','radiografias','rx','rayos','x','de','del','el','la','los','las','en','y'];
 request_tokens:=array(select w from regexp_split_to_table(normalized,' +') w
  where not w=any(stop_words));
 source_tokens:=array(select w from regexp_split_to_table(source_title,' +') w
  where not w=any(stop_words));
 if cardinality(request_tokens)=0 then return 'clarify'; end if;
 -- Count each word: a repeated order/qualifier must not vanish into a set.
 for token in select distinct unnest(request_tokens) loop
  if (select count(*) from unnest(request_tokens) w where w=token)>
     (select count(*) from unnest(source_tokens) w where w=token)
  then return 'reject'; end if;
 end loop;
 requested_views:=array(select distinct case w
   when 'ap' then 'AP' when 'pa' then 'PA' when 'lateral' then 'lateral'
   when 'oblicua' then 'oblique' when 'axial' then 'axial' when 'tangencial' then 'tangential' end
  from unnest(request_tokens) w where w in ('ap','pa','lateral','oblicua','axial','tangencial') order by 1);
 if cardinality(requested_views)>0 and requested_views<>declared_views then return 'reject'; end if;
 -- Automatic resolution is restricted to literal reviewed identities. An
 -- explicit visitor choice may fill omitted details after seeing that full name;
 -- it cannot add/replace any requirement already expressed in the query.
 if p_explicit_selection then return 'pass'; end if;
 return 'clarify';
end $$;

create function catalog.resolve_items_radiography_guarded(
 p_query text,p_domain_code text default 'health_diagnostics',
 p_provider_brand_id uuid default null,p_limit integer default 10
) returns table(item_id uuid,display_name text,matched_term text,term_source text,
 provider_brand_id uuid,confidence numeric,resolution_status text,match_method text,
 explanation_data jsonb,result_rank bigint)
language sql stable parallel safe set search_path=pg_catalog as $$
with base as materialized (
 select r.* from catalog.resolve_items_v6(p_query,p_domain_code,p_provider_brand_id,p_limit) r
), gated as materialized (
 select b.*,case when p_domain_code='health_diagnostics'
  then health.radiography_protocol_gate(p_query,b.item_id,false) else 'not_applicable' end as gate from base b
), summary as (
 select coalesce(bool_or(gate='reject'),false) as pruned from gated
)
select g.item_id,g.display_name,g.matched_term,g.term_source,g.provider_brand_id,g.confidence,
 case when g.gate='clarify' or s.pruned then 'ambiguous' else g.resolution_status end,
 g.match_method,g.explanation_data || jsonb_build_object('radiography_protocol_gate',g.gate,
  'radiography_candidates_pruned',s.pruned),g.result_rank
from gated g cross join summary s where g.gate<>'reject' order by g.result_rank;
$$;

create function public.api_validate_radiography_selection(p_query text,p_service_id uuid)
returns jsonb language sql stable security definer set search_path=pg_catalog as $$
 select jsonb_build_object('gate',g,'selection_allowed',g in ('pass','not_applicable','legacy_literal'))
 from (select health.radiography_protocol_gate(p_query,p_service_id,true) g) result;
$$;

revoke all on function health.radiography_protocol_gate(text,uuid,boolean),
 catalog.resolve_items_radiography_guarded(text,text,uuid,integer),
 public.api_validate_radiography_selection(text,uuid) from public,anon,authenticated;
grant execute on function health.radiography_protocol_gate(text,uuid,boolean),
 catalog.resolve_items_radiography_guarded(text,text,uuid,integer),
 public.api_validate_radiography_selection(text,uuid) to service_role;

-- ISOLATED PROPOSAL. NOT EXECUTED. Preserve the original line across OCR correction.
create function public.guard_radiography_package(p_payload jsonb,p_original_items jsonb)
returns jsonb language plpgsql stable parallel safe set search_path=pg_catalog as $$
declare
 item record; candidate jsonb; checked jsonb; kept jsonb; output_items jsonb='[]'::jsonb;
 original text; gate text; changed boolean; rejected boolean; next_status text; aligned boolean;
begin
 aligned:=case when jsonb_typeof(p_original_items)='array' and jsonb_typeof(p_payload->'items')='array'
  then jsonb_array_length(p_original_items)=jsonb_array_length(p_payload->'items')
    and jsonb_array_length(p_original_items)<=30 else false end;
 for item in select value,ordinality from jsonb_array_elements(coalesce(p_payload->'items','[]'::jsonb)) with ordinality loop
  kept:='[]'::jsonb; changed:=false; rejected:=false;
  original:=case when aligned then p_original_items->>(item.ordinality::integer-1) else null end;
  if not coalesce(aligned,false) or (item.value->>'index')::integer is distinct from item.ordinality::integer
   or nullif(trim(original),'') is null
  then
   output_items:=output_items || jsonb_build_array(item.value || jsonb_build_object(
    'status','ambiguous','reason_code','radiography_original_mapping_missing','candidates','[]'::jsonb));
   continue;
  end if;
  for candidate in select value from jsonb_array_elements(coalesce(item.value->'candidates','[]'::jsonb)) loop
   gate:=health.radiography_protocol_gate(original,(candidate->>'service_id')::uuid,false);
   if gate='reject' then changed:=true; rejected:=true; continue; end if;
   checked:=candidate;
   if gate='clarify' then
    changed:=true;
    checked:=candidate || jsonb_build_object('resolution_status','ambiguous',
     'explanation',coalesce(candidate->'explanation','{}'::jsonb) || jsonb_build_object(
      'radiography_protocol_gate','clarify','original_line_checked',true));
   end if;
   kept:=kept || jsonb_build_array(checked);
  end loop;
  if rejected then
   kept:=coalesce((select jsonb_agg(c.value || jsonb_build_object('resolution_status','ambiguous') order by c.ordinality)
    from jsonb_array_elements(kept) with ordinality c),'[]'::jsonb);
  end if;
  next_status:=item.value->>'status';
  if jsonb_array_length(kept)=0 then next_status:='no_match';
  elsif next_status='resolved' and (jsonb_array_length(kept)<>1 or kept->0->>'resolution_status'<>'resolved')
  then next_status:='ambiguous'; end if;
  output_items:=output_items || jsonb_build_array(item.value || jsonb_build_object(
   'status',next_status,'candidates',kept,
   'reason_code',case when changed then 'radiography_protocol_clarification' else item.value->>'reason_code' end));
 end loop;
 return p_payload || jsonb_build_object('items',output_items,
  'offers',coalesce((select jsonb_agg(o.value order by o.ordinality)
   from jsonb_array_elements(coalesce(p_payload->'offers','[]'::jsonb)) with ordinality o
   where exists(select 1 from jsonb_array_elements(output_items) i
    where i->>'status'='resolved' and i->>'index'=o.value->>'item_index'
     and exists(select 1 from jsonb_array_elements(i->'candidates') c
      where c->>'service_id'=o.value->>'item_id' and c->>'resolution_status'='resolved'))),'[]'::jsonb),
  'radiography_protocol_version','reviewed-source-contract-v1');
end $$;

-- New Worker entry keeps both the pre-normalization originals and resolver inputs.
-- Existing package/price/location logic continues to own offer construction.
create function public.api_resolve_radiography_package(
 p_items jsonb,p_original_items jsonb,p_from_ocr boolean default false,
 p_domain_code text default 'health_diagnostics',p_latitude double precision default null,
 p_longitude double precision default null,p_location_id uuid default null,p_limit integer default 10
) returns jsonb language sql stable security definer set search_path=pg_catalog as $$
 with resolved as materialized (
  select case when p_from_ocr then public.api_resolve_ocr_package(
   p_items,p_domain_code,p_latitude,p_longitude,p_location_id,p_limit)
  else public.api_resolve_package(p_items,p_domain_code,p_latitude,p_longitude,p_location_id,p_limit) end as payload
 ) select case when p_domain_code='health_diagnostics'
  then public.guard_radiography_package(r.payload,p_original_items) else r.payload end from resolved r;
$$;
revoke all on function public.guard_radiography_package(jsonb,jsonb),
 public.api_resolve_radiography_package(jsonb,jsonb,boolean,text,double precision,double precision,uuid,integer)
 from public,anon,authenticated;
grant execute on function public.guard_radiography_package(jsonb,jsonb),
 public.api_resolve_radiography_package(jsonb,jsonb,boolean,text,double precision,double precision,uuid,integer)
 to service_role;

CREATE OR REPLACE FUNCTION catalog.search_items(p_query text, p_domain_code text DEFAULT 'health_diagnostics'::text, p_provider_brand_id uuid DEFAULT NULL::uuid, p_limit integer DEFAULT 10)
 RETURNS TABLE(item_id uuid, display_name text, matched_term text, term_source text, provider_brand_id uuid, similarity_score real, weighted_score numeric)
 LANGUAGE sql
 STABLE
 SET search_path TO 'pg_catalog'
AS $function$
select r.item_id, r.display_name, r.matched_term, r.term_source,
       r.provider_brand_id, r.confidence::real, r.confidence
from catalog.resolve_items_radiography_guarded(p_query, p_domain_code, p_provider_brand_id, p_limit) r
where r.resolution_status in ('resolved', 'ambiguous')
order by r.confidence desc, r.display_name
limit greatest(1, least(coalesce(p_limit, 10), 50));
$function$;

CREATE OR REPLACE FUNCTION public.api_resolve_package_links_legacy(p_items jsonb, p_domain_code text DEFAULT 'health_diagnostics'::text, p_latitude double precision DEFAULT NULL::double precision, p_longitude double precision DEFAULT NULL::double precision, p_location_id uuid DEFAULT NULL::uuid, p_limit integer DEFAULT 10)
 RETURNS jsonb
 LANGUAGE sql
 STABLE PARALLEL SAFE SECURITY DEFINER
 SET search_path TO 'public', 'catalog', 'core', 'supply', 'geo', 'gis', 'extensions'
AS $function$
with input_items as materialized (
  select
    x.ordinality::integer as item_index,
    trim(x.value) as input,
    core.normalized_text(trim(x.value)) as normalized_query
  from jsonb_array_elements_text(
    case when jsonb_typeof(coalesce(p_items, '[]'::jsonb)) = 'array'
      then coalesce(p_items, '[]'::jsonb)
      else '[]'::jsonb
    end
  ) with ordinality as x(value, ordinality)
  where trim(x.value) <> ''
), resolved_rows as materialized (
  select
    i.item_index,
    i.input,
    i.normalized_query,
    r.item_id,
    r.display_name,
    r.matched_term,
    r.term_source,
    r.confidence,
    r.resolution_status,
    r.match_method,
    r.explanation_data,
    r.result_rank
  from input_items i
  left join lateral catalog.resolve_items_radiography_guarded(
    i.input,
    p_domain_code,
    null,
    greatest(1, least(coalesce(p_limit, 10), 50))
  ) r on true
), item_payload as (
  select
    rr.item_index,
    rr.input,
    rr.normalized_query,
    case
      when count(rr.item_id) = 0 then 'no_match'
      when count(rr.item_id) > 1 or bool_or(rr.resolution_status = 'ambiguous') then 'ambiguous'
      else 'resolved'
    end as status,
    case
      when count(rr.item_id) = 0 then 'service_not_found'
      when count(rr.item_id) > 1 or bool_or(rr.resolution_status = 'ambiguous') then 'ambiguous_service'
      else null
    end as reason_code,
    coalesce(jsonb_agg(jsonb_build_object(
      'service_id', rr.item_id,
      'display_name', rr.display_name,
      'matched_term', rr.matched_term,
      'term_source', rr.term_source,
      'confidence', rr.confidence,
      'resolution_status', rr.resolution_status,
      'match_method', rr.match_method,
      'explanation', coalesce(rr.explanation_data, '{}'::jsonb)
    ) order by rr.result_rank, rr.display_name)
      filter (where rr.item_id is not null), '[]'::jsonb) as candidates
  from resolved_rows rr
  group by rr.item_index, rr.input, rr.normalized_query
), resolved_items as (
  select
    rr.item_index,
    (array_agg(rr.item_id order by rr.result_rank))[1] as item_id
  from resolved_rows rr
  group by rr.item_index
  having count(rr.item_id) = 1
     and bool_and(rr.resolution_status = 'resolved')
), expanded_offers as (
  select
    ri.item_index,
    o.catalog_item_id as item_id,
    o.id as offer_id,
    o.provider_brand_id,
    b.name as provider_name,
    o.requires_quote as offer_requires_quote,
    os.id as offer_scope_id,
    os.scope_type,
    case os.scope_type when 'location' then 3 when 'market' then 2 else 1 end::smallint as scope_specificity,
    l.id as provider_location_id,
    l.name as provider_location_name,
    l.coordinates,
    price.price_type,
    price.price_key,
    price.amount_minor,
    price.currency,
    price.last_seen_at as price_last_seen_at,
    coalesce(link.url, link_parent.url) as source_url
  from resolved_items ri
  join supply.offers o
    on o.catalog_item_id = ri.item_id
   and o.status = 'active'
  join core.provider_brands b
    on b.id = o.provider_brand_id
   and b.status = 'active'
  join supply.offer_scopes os
    on os.offer_id = o.id
   and os.status = 'active'
  join lateral (
    select pl.id, pl.name, pl.coordinates
    from core.provider_locations pl
    where pl.status = 'active'
      and (p_location_id is null or pl.id = p_location_id)
      and (
        (os.scope_type = 'location' and pl.id = os.provider_location_id)
        or (os.scope_type = 'market' and exists (
          select 1
          from core.provider_market_locations pml
          where pml.provider_market_id = os.provider_market_id
            and pml.provider_location_id = pl.id
        ))
        or (os.scope_type = 'brand' and pl.provider_brand_id = o.provider_brand_id)
      )
  ) l on true
  left join lateral (
    select rp.price_type, rp.price_key, rp.amount_minor, rp.currency, pv.last_seen_at
    from supply.resolve_prices(o.id, l.id) rp
    left join supply.price_versions pv on pv.id = rp.price_version_id
    order by rp.specificity desc,
      case when rp.price_type = 'regular' then 0 else 1 end,
      rp.amount_minor asc,
      rp.price_key
    limit 1
  ) price on true
  left join lateral (
    select ol.url
    from supply.offer_links ol
    where ol.offer_scope_id = os.id
      and ol.link_type = 'details'
      and ol.status = 'active'
    order by ol.verified_at desc nulls last, ol.created_at desc
    limit 1
  ) link on true
  left join lateral (
    select ol.url
    from supply.offer_links ol
    where ol.offer_scope_id = (
      select parent.id
      from supply.offer_scopes parent
      where parent.offer_id = o.id and parent.scope_type = 'brand' and parent.status = 'active'
      limit 1
    )
      and ol.link_type = 'details'
      and ol.status = 'active'
    order by ol.verified_at desc nulls last, ol.created_at desc
    limit 1
  ) link_parent on true
), ranked_offers as (
  select
    eo.*,
    row_number() over (
      partition by eo.item_index, eo.offer_id, eo.provider_location_id
      order by eo.scope_specificity desc,
        eo.amount_minor nulls last,
        eo.offer_scope_id
    ) as scope_rank
  from expanded_offers eo
), offer_payload as (
  select coalesce(jsonb_agg(jsonb_build_object(
    'item_index', ro.item_index,
    'item_id', ro.item_id,
    'offer_id', ro.offer_id,
    'provider_brand_id', ro.provider_brand_id,
    'provider_name', ro.provider_name,
    'provider_location_id', ro.provider_location_id,
    'provider_location_name', ro.provider_location_name,
    'latitude', case when ro.coordinates is null then null else gis.st_y(ro.coordinates::gis.geometry) end,
    'longitude', case when ro.coordinates is null then null else gis.st_x(ro.coordinates::gis.geometry) end,
    'distance_meters', case
      when ro.coordinates is null or p_latitude is null or p_longitude is null then null
      else gis.st_distance(
        ro.coordinates,
        gis.st_setsrid(gis.st_makepoint(p_longitude, p_latitude), 4326)::gis.geography
      )
    end,
    'source_url', ro.source_url,
    'price_type', ro.price_type,
    'price_key', ro.price_key,
    'amount_minor', ro.amount_minor,
    'currency', ro.currency,
    'price_last_seen_at', ro.price_last_seen_at,
    'requires_quote', (ro.offer_requires_quote or ro.amount_minor is null)
  ) order by ro.item_index, ro.provider_name, ro.provider_location_name, ro.amount_minor nulls last)
    filter (where ro.scope_rank = 1), '[]'::jsonb) as offers
  from ranked_offers ro
)
select jsonb_build_object(
  'engine_version', 'clinical-resolver-v6',
  'items', coalesce((
    select jsonb_agg(jsonb_build_object(
      'index', ip.item_index,
      'input', ip.input,
      'normalized_query', ip.normalized_query,
      'status', ip.status,
      'reason_code', ip.reason_code,
      'candidates', ip.candidates
    ) order by ip.item_index)
    from item_payload ip
  ), '[]'::jsonb),
  'offers', coalesce((select offers from offer_payload), '[]'::jsonb)
);
$function$;

CREATE OR REPLACE FUNCTION public.api_resolve_search_v4(p_query text, p_domain_code text DEFAULT 'health_diagnostics'::text, p_latitude double precision DEFAULT NULL::double precision, p_longitude double precision DEFAULT NULL::double precision, p_location_id uuid DEFAULT NULL::uuid, p_limit integer DEFAULT 20)
 RETURNS jsonb
 LANGUAGE sql
 STABLE PARALLEL SAFE SECURITY DEFINER
 SET search_path TO 'public', 'catalog', 'supply', 'core'
AS $function$
with valid_input as (
  select core.normalized_text(p_query) as normalized_query
  where core.normalized_text(p_query) <> ''
), candidates as materialized (
  select r.*
  from valid_input v
  cross join lateral catalog.resolve_items_radiography_guarded(
    p_query, p_domain_code, null,
    greatest(1, least(coalesce(p_limit, 20), 50))
  ) r
), candidate_offers as (
  select c.item_id,
    coalesce(jsonb_agg(jsonb_build_object(
      'offer_id', x.offer_id,
      'provider_brand_id', x.provider_brand_id,
      'provider_name', x.provider_name,
      'provider_location_id', x.provider_location_id,
      'provider_location_name', x.provider_location_name,
      'latitude', x.latitude,
      'longitude', x.longitude,
      'distance_meters', x.distance_meters,
      'source_url', x.source_url,
      'study_url', x.study_url,
      'location_url', x.location_url,
      'booking_url', x.booking_url,
      'link_capability', x.link_capability,
      'link_handoff', x.link_handoff,
      'price_type', x.price_type,
      'price_key', x.price_key,
      'amount_minor', x.amount_minor,
      'currency', x.currency,
      'price_last_seen_at', x.price_last_seen_at
    ) order by x.distance_meters nulls last, x.provider_name, x.provider_location_name)
      filter (where x.offer_id is not null
        and (x.amount_minor is not null or x.provider_location_id is not null)),
      '[]'::jsonb) as offers
  from candidates c
  left join lateral (
    select distinct on (s.offer_id, s.provider_location_id, s.price_type, s.price_key)
      s.offer_id, s.provider_brand_id, s.provider_name,
      s.provider_location_id, s.provider_location_name,
      s.latitude, s.longitude, s.distance_meters, s.source_url,
      s.study_url, s.location_url, s.booking_url, s.link_capability,
      s.link_handoff,
      s.price_type, s.price_key, s.amount_minor, s.currency,
      s.price_last_seen_at
    from public.api_search(
      c.display_name, p_domain_code, p_latitude, p_longitude,
      p_location_id, greatest(1, least(coalesce(p_limit, 20), 100))
    ) s
    where s.service_id = c.item_id
    order by s.offer_id, s.provider_location_id, s.price_type, s.price_key,
             s.distance_meters nulls last, s.amount_minor nulls last
  ) x on true
  group by c.item_id
), payload as (
  select c.item_id, c.result_rank, c.display_name, c.matched_term,
         c.term_source, c.provider_brand_id, c.confidence,
         c.resolution_status, c.match_method, c.explanation_data,
         coalesce(o.offers, '[]'::jsonb) as offers
  from candidates c
  left join candidate_offers o on o.item_id = c.item_id
), summary as (
  select count(*)::integer as candidate_count,
         coalesce(bool_or(resolution_status = 'ambiguous'), false) as has_ambiguous
  from payload
), response_status as (
  select case
    when candidate_count = 0 then 'no_match'
    when has_ambiguous or candidate_count > 1 then 'ambiguous'
    else 'resolved'
  end as status
  from summary
)
select jsonb_build_object(
  'query', p_query,
  'normalized_query', coalesce((select normalized_query from valid_input), ''),
  'engine_version', 'clinical-resolver-v6',
  'status', (select status from response_status),
  'candidates', coalesce((
    select jsonb_agg(jsonb_build_object(
      'service_id', p.item_id,
      'display_name', p.display_name,
      'matched_term', p.matched_term,
      'term_source', p.term_source,
      'provider_brand_id', p.provider_brand_id,
      'confidence', p.confidence,
      'resolution_status', p.resolution_status,
      'match_method', p.match_method,
      'explanation', p.explanation_data,
      'offers', p.offers
    ) order by p.result_rank)
    from payload p
  ), '[]'::jsonb)
);
$function$;

CREATE OR REPLACE FUNCTION public.api_resolve_search_v4_links_legacy(p_query text, p_domain_code text DEFAULT 'health_diagnostics'::text, p_latitude double precision DEFAULT NULL::double precision, p_longitude double precision DEFAULT NULL::double precision, p_location_id uuid DEFAULT NULL::uuid, p_limit integer DEFAULT 20)
 RETURNS jsonb
 LANGUAGE sql
 STABLE SECURITY DEFINER
 SET search_path TO 'public'
AS $function$
with valid_input as (
  select core.normalized_text(p_query) as normalized_query
  where core.normalized_text(p_query) <> ''
), candidates as materialized (
  select r.*
  from valid_input v
  cross join lateral catalog.resolve_items_radiography_guarded(
    p_query,
    p_domain_code,
    null,
    greatest(1, least(coalesce(p_limit, 20), 50))
  ) r
), candidate_offers as (
  select c.item_id,
    coalesce(jsonb_agg(jsonb_build_object(
      'offer_id', x.offer_id,
      'provider_brand_id', x.provider_brand_id,
      'provider_name', x.provider_name,
      'provider_location_id', x.provider_location_id,
      'provider_location_name', x.provider_location_name,
      'latitude', x.latitude,
      'longitude', x.longitude,
      'distance_meters', x.distance_meters,
      'source_url', x.source_url,
      'price_type', x.price_type,
      'price_key', x.price_key,
      'amount_minor', x.amount_minor,
      'currency', x.currency,
      'price_last_seen_at', x.price_last_seen_at
    ) order by x.distance_meters nulls last, x.provider_name)
      filter (where x.offer_id is not null
        and (x.amount_minor is not null or x.provider_location_id is not null)),
      '[]'::jsonb) as offers
  from candidates c
  left join lateral (
    select distinct on (s.offer_id, s.price_type, s.price_key)
      s.offer_id, s.provider_brand_id, s.provider_name,
      s.provider_location_id, s.provider_location_name,
      s.latitude, s.longitude, s.distance_meters, s.source_url,
      s.price_type, s.price_key, s.amount_minor, s.currency,
      s.price_last_seen_at
    from public.api_search(
      c.display_name,
      p_domain_code,
      p_latitude,
      p_longitude,
      p_location_id,
      greatest(1, least(coalesce(p_limit, 20), 100))
    ) s
    where s.service_id = c.item_id
    order by s.offer_id, s.price_type, s.price_key,
             s.distance_meters nulls last, s.amount_minor nulls last
  ) x on true
  group by c.item_id
), payload as (
  select c.item_id, c.result_rank, c.display_name, c.matched_term,
         c.term_source, c.provider_brand_id, c.confidence,
         c.resolution_status, c.match_method, c.explanation_data,
         coalesce(o.offers, '[]'::jsonb) as offers
  from candidates c
  left join candidate_offers o on o.item_id = c.item_id
), summary as (
  select count(*)::integer as candidate_count,
         coalesce(bool_or(resolution_status = 'ambiguous'), false) as has_ambiguous
  from payload
), response_status as (
  select case
    when candidate_count = 0 then 'no_match'
    when has_ambiguous or candidate_count > 1 then 'ambiguous'
    else 'resolved'
  end as status
  from summary
)
select jsonb_build_object(
  'query', p_query,
  'normalized_query', coalesce((select normalized_query from valid_input), ''),
  'engine_version', 'clinical-resolver-v6',
  'status', (select status from response_status),
  'candidates', coalesce((
    select jsonb_agg(jsonb_build_object(
      'service_id', p.item_id,
      'display_name', p.display_name,
      'matched_term', p.matched_term,
      'term_source', p.term_source,
      'provider_brand_id', p.provider_brand_id,
      'confidence', p.confidence,
      'resolution_status', p.resolution_status,
      'match_method', p.match_method,
      'explanation', p.explanation_data,
      'offers', p.offers
    ) order by p.result_rank)
    from payload p
  ), '[]'::jsonb)
);
$function$;

CREATE OR REPLACE FUNCTION public.api_resolve_package(p_items jsonb, p_domain_code text DEFAULT 'health_diagnostics'::text, p_latitude double precision DEFAULT NULL::double precision, p_longitude double precision DEFAULT NULL::double precision, p_location_id uuid DEFAULT NULL::uuid, p_limit integer DEFAULT 10)
 RETURNS jsonb
 LANGUAGE sql
 STABLE PARALLEL SAFE SECURITY DEFINER
 SET search_path TO 'public', 'catalog', 'core', 'supply', 'geo', 'gis', 'extensions'
AS $function$
select case when p_domain_code='health_diagnostics' then public.guard_radiography_package((
select public.apply_package_confidence_guard(public.api_resolve_package_unfiltered(
  p_items, p_domain_code, p_latitude, p_longitude, p_location_id, p_limit
))
),p_items) else (
select public.apply_package_confidence_guard(public.api_resolve_package_unfiltered(
  p_items, p_domain_code, p_latitude, p_longitude, p_location_id, p_limit
))
) end;
$function$;

CREATE OR REPLACE FUNCTION public.api_resolve_ocr_package(p_items jsonb, p_domain_code text DEFAULT 'health_diagnostics'::text, p_latitude double precision DEFAULT NULL::double precision, p_longitude double precision DEFAULT NULL::double precision, p_location_id uuid DEFAULT NULL::uuid, p_limit integer DEFAULT 10)
 RETURNS jsonb
 LANGUAGE sql
 STABLE PARALLEL SAFE SECURITY DEFINER
 SET search_path TO 'public', 'catalog', 'core', 'supply', 'geo', 'gis', 'extensions'
AS $function$
select case when p_domain_code='health_diagnostics' then public.guard_radiography_package((
select case
  when p_domain_code = 'health_diagnostics' then public.api_resolve_ocr_package_internal(
    p_items, p_domain_code, p_latitude, p_longitude, p_location_id, p_limit
  )
  else public.api_resolve_package(
    p_items, p_domain_code, p_latitude, p_longitude, p_location_id, p_limit
  ) || jsonb_build_object(
    'ocr_corrections', '[]'::jsonb,
    'ocr_correction_version', 'ocr-corrections-v1'
  )
end
),p_items) else (
select case
  when p_domain_code = 'health_diagnostics' then public.api_resolve_ocr_package_internal(
    p_items, p_domain_code, p_latitude, p_longitude, p_location_id, p_limit
  )
  else public.api_resolve_package(
    p_items, p_domain_code, p_latitude, p_longitude, p_location_id, p_limit
  ) || jsonb_build_object(
    'ocr_corrections', '[]'::jsonb,
    'ocr_correction_version', 'ocr-corrections-v1'
  )
end
) end;
$function$;
