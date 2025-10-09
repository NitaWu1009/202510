alter table "public"."authorities" add column "need_send_recommend_committee" boolean
 not null default 'false';
