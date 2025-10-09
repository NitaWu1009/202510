CREATE TABLE public.cyber_attack_defense_exercise_chief_contact_persons (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    cyber_attack_defense_exercise_chief_contact_survey_id uuid,
    order_num integer,
    contact_type character varying,
    unit character varying,
    email character varying,
    phone character varying,
    telecom_carrier character varying,
    mobile_os character varying,
    cyber_attack_defense_exercise_management_id uuid,
    created_at timestamp with time zone DEFAULT now(),
    updated_at timestamp with time zone DEFAULT now(),
    is_deleted boolean DEFAULT false
);
