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
