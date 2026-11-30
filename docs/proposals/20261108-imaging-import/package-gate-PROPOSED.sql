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
