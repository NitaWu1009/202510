CREATE TABLE public.cyber_attack_defense_exercise_se_excluded_ips (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    authority_name character varying,
    editor character varying,
    editor_contact_phone character varying,
    secondary_contact_name character varying,
    secondary_contact_phone character varying,
    cyber_attack_defense_exercise_management_id uuid,
    created_at timestamp with time zone DEFAULT now(),
    updated_at timestamp with time zone DEFAULT now(),
    is_deleted boolean DEFAULT false
);
