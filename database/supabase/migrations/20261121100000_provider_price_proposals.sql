-- Provider supplied prices are proposals. Only an authenticated Admin review
-- may create a new public price version; existing versions remain historical.
begin;

create table identity.provider_price_proposals (
  id uuid primary key default gen_random_uuid(),
  submitted_by uuid not null references auth.users(id) on delete restrict,
  offer_scope_id uuid not null references supply.offer_scopes(id) on delete restrict,
  price_type text not null check (price_type in ('regular','online','promo','member','cash','from','insurance','other')),
  channel text not null check (channel in ('any','web','in_person','app','phone','whatsapp','partner')),
  price_key text not null default 'default' check (length(price_key) between 1 and 100),
  amount_minor bigint not null check (amount_minor > 0),
  currency char(3) not null default 'MXN' check (currency ~ '^[A-Z]{3}$'),
  conditions jsonb not null default '{}'::jsonb check (jsonb_typeof(conditions) = 'object' and pg_column_size(conditions) <= 4096),
  source_url text check (source_url is null or (length(source_url) <= 1000 and source_url ~ '^https://')),
  reason text not null check (length(trim(reason)) between 5 and 1500),
  source_id uuid not null references ingest.sources(id) on delete restrict,
  source_observation_id uuid not null references ingest.source_observations(id) on delete restrict,
  status text not null default 'pending' check (status in ('pending','approved','rejected')),
  reviewed_by uuid references auth.users(id) on delete restrict,
  reviewed_at timestamptz,
  review_reason text check (review_reason is null or length(review_reason) <= 2000),
  applied_price_version_id uuid references supply.price_versions(id) on delete restrict,
  created_at timestamptz not null default now(),
  check ((status = 'pending' and reviewed_by is null and reviewed_at is null and applied_price_version_id is null)
      or (status = 'approved' and reviewed_by is not null and reviewed_at is not null and applied_price_version_id is not null)
      or (status = 'rejected' and reviewed_by is not null and reviewed_at is not null and applied_price_version_id is null))
);

create index provider_price_proposals_status_created_idx
  on identity.provider_price_proposals(status, created_at desc);
create index provider_price_proposals_submitter_created_idx
  on identity.provider_price_proposals(submitted_by, created_at desc);
alter table identity.provider_price_proposals enable row level security;
alter table identity.provider_price_proposals force row level security;
revoke all on identity.provider_price_proposals from public, anon, authenticated, service_role;

create function public.api_server_provider_manageable_price_scopes(
  p_actor_user_id uuid, p_actor_aal text, p_limit integer default 200
) returns table (
  offer_scope_id uuid, offer_id uuid, catalog_item_id uuid, service_name text,
  provider_brand_id uuid, provider_name text, provider_location_id uuid,
  provider_location_name text, scope_type text, current_prices jsonb
) language plpgsql stable security definer
set search_path = pg_catalog, core, identity, supply, catalog, public
as $$
begin
  perform core.set_verified_provider_actor(p_actor_user_id, p_actor_aal);
  return query
  select s.id, o.id, i.id,
    coalesce((select n.name from catalog.item_names n where n.item_id=i.id and n.is_primary order by n.id limit 1), o.provider_display_name),
    b.id, b.name, l.id, l.name, s.scope_type,
    coalesce((select jsonb_agg(jsonb_build_object(
      'price_type',p.price_type,'channel',p.channel,'price_key',p.price_key,
      'amount_minor',p.amount_minor,'currency',p.currency,'conditions',p.conditions
    ) order by p.price_type,p.channel,p.price_key)
      from supply.price_versions p where p.offer_scope_id=s.id and p.is_current), '[]'::jsonb)
  from supply.offer_scopes s
  join supply.offers o on o.id=s.offer_id and o.status='active'
  join catalog.items i on i.id=o.catalog_item_id and i.status='active'
  join core.provider_brands b on b.id=o.provider_brand_id and b.status='active'
  left join core.provider_locations l on l.id=s.provider_location_id
  where s.status='active'
    and exists (
      select 1 from identity.provider_memberships m
      where m.user_id=p_actor_user_id and m.status='active'
        and m.role in ('brand_admin','location_manager','editor')
        and m.provider_brand_id=o.provider_brand_id
        and ((s.scope_type in ('brand','market') and m.scope_type='brand' and m.role in ('brand_admin','editor'))
          or (s.scope_type='location' and (
            (m.scope_type='brand' and m.role in ('brand_admin','editor'))
            or (m.scope_type='location' and m.provider_location_id=s.provider_location_id and m.role in ('location_manager','editor'))
          )))
    )
  order by b.name,l.name,o.provider_display_name,s.id
  limit greatest(1,least(coalesce(p_limit,200),500));
end;
$$;

create function public.api_server_provider_create_price_proposal(
  p_actor_user_id uuid, p_actor_aal text, p_offer_scope_id uuid,
  p_price_type text, p_channel text, p_price_key text, p_amount_minor bigint,
  p_currency text, p_conditions jsonb, p_source_url text, p_reason text
) returns jsonb language plpgsql security definer
set search_path = pg_catalog, core, identity, supply, audit
as $$
declare
  v_scope supply.offer_scopes;
  v_brand_id uuid;
  v_id uuid;
  v_source_id uuid;
  v_observation_id uuid;
begin
  perform core.set_verified_provider_actor(p_actor_user_id, p_actor_aal);
  select s into v_scope
  from supply.offer_scopes s join supply.offers o on o.id=s.offer_id
  where s.id=p_offer_scope_id and s.status='active' and o.status='active'
  for share of s,o;
  if not found then raise exception 'Offer scope is not active'; end if;
  select o.provider_brand_id into v_brand_id
  from supply.offers o where o.id=v_scope.offer_id and o.status='active';
  if not exists (
    select 1 from identity.provider_memberships m
    where m.user_id=p_actor_user_id and m.status='active'
      and m.role in ('brand_admin','location_manager','editor') and m.provider_brand_id=v_brand_id
      and ((v_scope.scope_type in ('brand','market') and m.scope_type='brand' and m.role in ('brand_admin','editor'))
        or (v_scope.scope_type='location' and (
          (m.scope_type='brand' and m.role in ('brand_admin','editor'))
          or (m.scope_type='location' and m.provider_location_id=v_scope.provider_location_id and m.role in ('location_manager','editor'))
        )))
  ) then raise exception 'Insufficient provider membership'; end if;
  if p_price_type not in ('regular','online','promo','member','cash','from','insurance','other')
    or p_channel not in ('any','web','in_person','app','phone','whatsapp','partner')
    or p_price_key is null or length(trim(p_price_key)) not between 1 and 100
    or p_amount_minor is null or p_amount_minor <= 0
    or p_currency is null or p_currency !~ '^[A-Z]{3}$'
    or jsonb_typeof(coalesce(p_conditions,'{}'::jsonb)) <> 'object'
    or pg_column_size(coalesce(p_conditions,'{}'::jsonb)) > 4096
    or length(trim(coalesce(p_reason,''))) not between 5 and 1500
    or (p_source_url is not null and (length(p_source_url)>1000 or p_source_url !~ '^https://')) then
    raise exception 'Invalid provider price proposal';
  end if;
  if (select count(*) from identity.provider_price_proposals
      where submitted_by=p_actor_user_id and status='pending') >= 50 then
    raise exception 'Too many pending provider proposals';
  end if;
  insert into ingest.sources(name,source_type,provider_brand_id,trust_rank,usage_policy_status,notes)
  values('Provider portal price statement','provider_portal',v_brand_id,75,'review_required',
    'Provider supplied price; each statement remains a candidate until Admin review.')
  returning id into v_source_id;
  insert into ingest.source_observations(source_id,entity_type,attribute_name,observed_value,status,confidence)
  values(v_source_id,'price','provider_price_proposal',jsonb_build_object(
    'offer_scope_id',p_offer_scope_id,'price_type',p_price_type,'channel',p_channel,
    'price_key',trim(p_price_key),'amount_minor',p_amount_minor,'currency',p_currency,
    'conditions',coalesce(p_conditions,'{}'::jsonb),'source_url',nullif(trim(p_source_url),''),
    'reason',trim(p_reason)
  ),'candidate',0.9500)
  returning id into v_observation_id;
  insert into identity.provider_price_proposals(
    submitted_by,offer_scope_id,price_type,channel,price_key,amount_minor,
    currency,conditions,source_url,reason,source_id,source_observation_id
  ) values (
    p_actor_user_id,p_offer_scope_id,p_price_type,p_channel,trim(p_price_key),p_amount_minor,
    p_currency,coalesce(p_conditions,'{}'::jsonb),nullif(trim(p_source_url),''),trim(p_reason),
    v_source_id,v_observation_id
  ) returning id into v_id;
  insert into audit.events(actor_user_id,actor_type,action,entity_schema,entity_table,entity_id,after_data)
  values(p_actor_user_id,'user','provider.price_proposal_submitted','identity','provider_price_proposals',v_id,
    jsonb_build_object('offer_scope_id',p_offer_scope_id,'price_type',p_price_type,'channel',p_channel,
      'price_key',trim(p_price_key),'amount_minor',p_amount_minor,'currency',p_currency,'source_url',p_source_url));
  return jsonb_build_object('id',v_id,'status','pending');
end;
$$;

create function public.api_server_provider_my_price_proposals(
  p_actor_user_id uuid, p_actor_aal text, p_limit integer default 100
) returns table (
  id uuid, offer_scope_id uuid, service_name text, provider_name text,
  provider_location_name text, price_type text, channel text, price_key text,
  amount_minor bigint, currency char(3), conditions jsonb, source_url text,
  reason text, status text, created_at timestamptz, reviewed_at timestamptz,
  review_reason text
) language plpgsql stable security definer
set search_path = pg_catalog, core, identity, supply, catalog, public
as $$
begin
  perform core.set_verified_provider_actor(p_actor_user_id,p_actor_aal);
  return query select r.id,r.offer_scope_id,
    coalesce((select n.name from catalog.item_names n where n.item_id=o.catalog_item_id and n.is_primary order by n.id limit 1),o.provider_display_name),
    b.name,l.name,r.price_type,r.channel,r.price_key,r.amount_minor,r.currency,r.conditions,r.source_url,
    r.reason,r.status,r.created_at,r.reviewed_at,r.review_reason
  from identity.provider_price_proposals r
  join supply.offer_scopes s on s.id=r.offer_scope_id
  join supply.offers o on o.id=s.offer_id
  join core.provider_brands b on b.id=o.provider_brand_id
  left join core.provider_locations l on l.id=s.provider_location_id
  where r.submitted_by=p_actor_user_id
  order by r.created_at desc,r.id
  limit greatest(1,least(coalesce(p_limit,100),200));
end;
$$;

create function public.api_server_admin_provider_price_proposals(
  p_status text default 'pending', p_limit integer default 100
) returns table (
  id uuid, offer_scope_id uuid, submitted_by uuid, service_name text,
  provider_name text, provider_location_name text, price_type text,
  channel text, price_key text, amount_minor bigint, currency char(3),
  conditions jsonb, source_url text, reason text, status text,
  current_amount_minor bigint, current_currency char(3), current_last_seen_at timestamptz,
  created_at timestamptz, reviewed_at timestamptz, review_reason text
) language sql stable security definer
set search_path = pg_catalog, core, identity, supply, catalog, public
as $$
  select r.id,r.offer_scope_id,r.submitted_by,
    coalesce((select n.name from catalog.item_names n where n.item_id=o.catalog_item_id and n.is_primary order by n.id limit 1),o.provider_display_name),
    b.name,l.name,r.price_type,r.channel,r.price_key,r.amount_minor,r.currency,r.conditions,r.source_url,
    r.reason,r.status,current_price.amount_minor,current_price.currency,current_price.last_seen_at,
    r.created_at,r.reviewed_at,r.review_reason
  from identity.provider_price_proposals r
  join supply.offer_scopes s on s.id=r.offer_scope_id
  join supply.offers o on o.id=s.offer_id
  join core.provider_brands b on b.id=o.provider_brand_id
  left join core.provider_locations l on l.id=s.provider_location_id
  left join supply.price_versions current_price on current_price.offer_scope_id=s.id
    and current_price.price_type=r.price_type and current_price.channel=r.channel
    and current_price.price_key=r.price_key and current_price.is_current
  where p_status is null or p_status='' or r.status=p_status
  order by r.created_at,r.id
  limit greatest(1,least(coalesce(p_limit,100),200));
$$;

create function public.api_server_admin_review_provider_price_proposal(
  p_proposal_id uuid, p_decision text, p_reviewer_user_id uuid, p_reason text
) returns jsonb language plpgsql security definer
set search_path = pg_catalog, identity, supply, audit, public
as $$
declare
  v_request identity.provider_price_proposals;
  v_price_id uuid;
begin
  if p_decision not in ('approved','rejected') or length(trim(coalesce(p_reason,''))) < 5 or length(p_reason)>2000 then
    raise exception 'Decision and review reason are required';
  end if;
  select * into v_request from identity.provider_price_proposals where id=p_proposal_id for update;
  if not found or v_request.status <> 'pending' then raise exception 'Proposal not pending'; end if;
  if p_decision='approved' then
    perform 1 from supply.offer_scopes s join supply.offers o on o.id=s.offer_id
      where s.id=v_request.offer_scope_id and s.status='active' and o.status='active'
      for update of s,o;
    if not found then raise exception 'Offer scope is no longer active'; end if;
    update supply.price_versions set is_current=false
      where offer_scope_id=v_request.offer_scope_id and price_type=v_request.price_type
        and channel=v_request.channel and price_key=v_request.price_key and is_current;
    insert into supply.price_versions(
      offer_scope_id,price_type,channel,price_key,amount_minor,currency,
      valid_from,conditions,first_seen_at,last_seen_at,is_current,confidence
    ) values (
      v_request.offer_scope_id,v_request.price_type,v_request.channel,v_request.price_key,
      v_request.amount_minor,v_request.currency,now(),v_request.conditions,now(),now(),true,1
    ) returning id into v_price_id;
    update ingest.source_observations set entity_id=v_price_id,attribute_name='amount',
      observed_value=observed_value||jsonb_build_object('price_version_id',v_price_id),status='accepted'
    where id=v_request.source_observation_id and source_id=v_request.source_id;
    update ingest.sources set usage_policy_status='approved',
      notes='Provider statement reviewed and approved through proposal '||p_proposal_id::text,
      updated_at=now()
    where id=v_request.source_id and provider_brand_id=(select o.provider_brand_id from supply.offer_scopes s join supply.offers o on o.id=s.offer_id where s.id=v_request.offer_scope_id);
    update supply.price_versions set source_observation_id=v_request.source_observation_id where id=v_price_id;
  else
    update ingest.source_observations set status='rejected'
    where id=v_request.source_observation_id and source_id=v_request.source_id;
  end if;
  update identity.provider_price_proposals set status=p_decision,reviewed_by=p_reviewer_user_id,
    reviewed_at=now(),review_reason=trim(p_reason),applied_price_version_id=v_price_id
  where id=p_proposal_id;
  insert into audit.events(actor_user_id,actor_type,action,entity_schema,entity_table,entity_id,after_data)
  values(p_reviewer_user_id,'admin','provider.price_proposal_'||p_decision,'identity','provider_price_proposals',p_proposal_id,
    jsonb_build_object('offer_scope_id',v_request.offer_scope_id,'price_version_id',v_price_id,
      'reason_length',length(p_reason),'amount_minor',case when p_decision='approved' then v_request.amount_minor else null end,
      'currency',case when p_decision='approved' then v_request.currency else null end));
  return jsonb_build_object('id',p_proposal_id,'status',p_decision,'price_version_id',v_price_id);
end;
$$;

revoke all on function public.api_server_provider_manageable_price_scopes(uuid,text,integer) from public,anon,authenticated,service_role;
revoke all on function public.api_server_provider_create_price_proposal(uuid,text,uuid,text,text,text,bigint,text,jsonb,text,text) from public,anon,authenticated,service_role;
revoke all on function public.api_server_provider_my_price_proposals(uuid,text,integer) from public,anon,authenticated,service_role;
revoke all on function public.api_server_admin_provider_price_proposals(text,integer) from public,anon,authenticated,service_role;
revoke all on function public.api_server_admin_review_provider_price_proposal(uuid,text,uuid,text) from public,anon,authenticated,service_role;
grant execute on function public.api_server_provider_manageable_price_scopes(uuid,text,integer) to service_role;
grant execute on function public.api_server_provider_create_price_proposal(uuid,text,uuid,text,text,text,bigint,text,jsonb,text,text) to service_role;
grant execute on function public.api_server_provider_my_price_proposals(uuid,text,integer) to service_role;
grant execute on function public.api_server_admin_provider_price_proposals(text,integer) to service_role;
grant execute on function public.api_server_admin_review_provider_price_proposal(uuid,text,uuid,text) to service_role;

commit;
