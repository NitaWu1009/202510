alter table "public"."authorities" alter column "authority_oid" set not null;
comment on column "public"."authorities"."authority_oid" is E'機關名稱OID';
