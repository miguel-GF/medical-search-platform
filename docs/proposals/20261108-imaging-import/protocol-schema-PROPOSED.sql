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
