comment on column "public"."authorities"."name" is E'機關名稱、上級機關、中央目的事業主管機關的從屬關係';
alter table "public"."authorities" alter column "name" drop not null;
alter table "public"."authorities" add column "name" bpchar;
