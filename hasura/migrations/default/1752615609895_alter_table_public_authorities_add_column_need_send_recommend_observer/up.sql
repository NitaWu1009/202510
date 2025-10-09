alter table "public"."authorities" add column "need_send_recommend_observer" boolean
 not null default 'false';
