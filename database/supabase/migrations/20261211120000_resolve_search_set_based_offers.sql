-- Resolve-search: fetch candidate offers in one set-based pass (11-dic-2026).
--
-- Problem: api_resolve_search_v4 (20261203120000_radiography_protocol_guard)
-- attached offers by calling public.api_search(c.display_name, ...) once per
-- candidate. Each call repeats a full fuzzy catalog search (~250 ms). Broad
-- imaging words ("tomografia", "ultrasonido", "rayos x") return up to 46
-- candidates, so the RPC took >11 s and the Worker answered 504
-- upstream_timeout to every patient search with those words.
--
-- Fix: same candidates, same payload and same offer rules, but the offers are
-- read directly by candidate item id. The offer rules reproduce the live chain
-- api_search -> api_search_links_legacy_v1 -> api_search_scoped_v1:
--   * active offer, active brand (provider switch), active scope;
--   * scope filter for p_location_id (brand / location / market);
--   * expansion to concrete branches for location and market scopes;
--   * a brand fallback row is dropped when the same offer has a concrete branch
--     row for the same price, or when the offer has any active location scope;
--   * public latitude/longitude order and typed link metadata;
--   * one row per (offer, branch, price_type, price_key), at most
--     least(p_limit, 100) rows per candidate, as before.
-- Candidate selection, radiography gate, statuses and response shape are
-- unchanged. No clinical decision, alias or data is touched.

begin;

create or replace function public.api_resolve_search_v4(
  p_query text,
  p_domain_code text default 'health_diagnostics',
  p_latitude double precision default null,
  p_longitude double precision default null,
  p_location_id uuid default null,
  p_limit integer default 20
)
returns jsonb
language sql
stable
parallel safe
security definer
set search_path = public, catalog, supply, core, gis, extensions
as $function$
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
), candidate_items as (
  select distinct c.item_id from candidates c
), offer_rows as materialized (
  select
    ci.item_id,
    o.id as offer_id,
    o.provider_brand_id,
    b.name as provider_name,
    os.scope_type,
    os.provider_market_id,
    os.provider_location_id as scope_location_id,
    pv.price_type,
    pv.price_key,
    pv.amount_minor,
    pv.currency,
    pv.last_seen_at,
    ol.url as source_url
  from candidate_items ci
  join supply.offers o on o.catalog_item_id = ci.item_id and o.status = 'active'
  join core.provider_brands b on b.id = o.provider_brand_id and b.status = 'active'
  join supply.offer_scopes os on os.offer_id = o.id and os.status = 'active'
  left join supply.current_price_versions pv on pv.offer_scope_id = os.id
  left join lateral (
    select l.url
    from supply.offer_links l
    where l.offer_scope_id = os.id and l.link_type = 'details' and l.status = 'active'
    order by l.verified_at desc nulls last, l.created_at desc
    limit 1
  ) ol on true
  where (
    p_location_id is null
    or os.scope_type = 'brand'
    or (os.scope_type = 'location' and os.provider_location_id = p_location_id)
    or (os.scope_type = 'market' and exists (
      select 1 from core.provider_market_locations pml
      where pml.provider_market_id = os.provider_market_id
        and pml.provider_location_id = p_location_id
    ))
  )
), expanded as materialized (
  select
    r.item_id, r.offer_id, r.provider_brand_id, r.provider_name,
    r.price_type, r.price_key, r.amount_minor, r.currency, r.last_seen_at,
    r.source_url,
    l.id as provider_location_id,
    l.name as provider_location_name,
    case when l.coordinates is null then null else gis.st_y(l.coordinates::gis.geometry) end as latitude,
    case when l.coordinates is null then null else gis.st_x(l.coordinates::gis.geometry) end as longitude,
    case
      when l.coordinates is null or p_latitude is null or p_longitude is null then null
      else gis.st_distance(
        l.coordinates,
        gis.st_setsrid(gis.st_makepoint(p_longitude, p_latitude), 4326)::gis.geography
      )
    end as distance_meters
  from offer_rows r
  left join lateral (
    select pl.id
    from core.provider_locations pl
    where (
      r.scope_type = 'location' and pl.id = r.scope_location_id
    ) or (
      r.scope_type = 'market'
      and exists (
        select 1 from core.provider_market_locations pml
        where pml.provider_market_id = r.provider_market_id
          and pml.provider_location_id = pl.id
      )
    ) or (
      r.scope_type = 'brand' and p_location_id is not null
      and pl.provider_brand_id = r.provider_brand_id
      and pl.id = p_location_id
    )
  ) pl on true
  left join core.provider_locations l on l.id = pl.id
), preferred as (
  select e.*
  from expanded e
  where e.provider_location_id is not null
     or (
       not exists (
         select 1 from expanded concrete
         where concrete.offer_id = e.offer_id
           and concrete.provider_location_id is not null
           and concrete.price_type is not distinct from e.price_type
           and concrete.price_key is not distinct from e.price_key
       )
       and not exists (
         select 1 from supply.offer_scopes concrete
         where concrete.offer_id = e.offer_id
           and concrete.scope_type = 'location'
           and concrete.status = 'active'
       )
     )
), deduplicated as (
  select distinct on (p.item_id, p.offer_id, p.provider_location_id, p.price_type, p.price_key)
    p.*
  from preferred p
  order by p.item_id, p.offer_id, p.provider_location_id, p.price_type, p.price_key,
           p.distance_meters nulls last, p.amount_minor nulls last
), ranked as (
  select d.*,
    row_number() over (
      partition by d.item_id, d.provider_brand_id
      order by d.distance_meters nulls last, d.amount_minor nulls last,
               d.provider_name, d.offer_id
    ) as provider_rank
  from deduplicated d
), capped as (
  select r.*,
    row_number() over (
      partition by r.item_id
      order by case when r.provider_rank = 1 then 0 else 1 end,
               r.distance_meters nulls last, r.provider_name,
               r.provider_location_name, r.offer_id
    ) as item_rank
  from ranked r
), candidate_offers as (
  select x.item_id,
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
      'study_url', lm.study_url,
      'location_url', lm.location_url,
      'booking_url', lm.booking_url,
      'link_capability', lm.link_capability,
      'link_handoff', lm.handoff_data,
      'price_type', x.price_type,
      'price_key', x.price_key,
      'amount_minor', x.amount_minor,
      'currency', x.currency,
      'price_last_seen_at', x.last_seen_at
    ) order by x.distance_meters nulls last, x.provider_name, x.provider_location_name)
      filter (where x.amount_minor is not null or x.provider_location_id is not null),
      '[]'::jsonb) as offers
  from capped x
  left join lateral supply.resolve_offer_link_metadata(x.offer_id, x.provider_location_id) lm on true
  where x.item_rank <= greatest(1, least(coalesce(p_limit, 20), 100))
  group by x.item_id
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

revoke all on function public.api_resolve_search_v4(text, text, double precision, double precision, uuid, integer) from public, anon, authenticated;
grant execute on function public.api_resolve_search_v4(text, text, double precision, double precision, uuid, integer) to service_role;

commit;
