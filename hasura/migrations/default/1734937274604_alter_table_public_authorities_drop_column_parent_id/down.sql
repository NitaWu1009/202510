comment on column "public"."authorities"."parent_id" is E'機關名稱、上級機關、中央目的事業主管機關的從屬關係';
alter table "public"."authorities" alter column "parent_id" drop not null;
alter table "public"."authorities" add column "parent_id" uuid;
