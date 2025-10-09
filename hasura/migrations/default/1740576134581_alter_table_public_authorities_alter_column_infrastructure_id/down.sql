alter table "public"."authorities" rename column "infrastructure" to "infrastructure_id";
comment on column "public"."authorities"."infrastructure_id" is E'關鍵基礎設施八大領域 id';
