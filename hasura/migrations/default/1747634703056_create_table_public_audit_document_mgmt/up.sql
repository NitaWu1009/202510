CREATE TABLE "public"."audit_document_mgmt" (
    "id" uuid NOT NULL DEFAULT gen_random_uuid(),
    "year" int NOT NULL,
    "name" varchar NOT NULL,
    "code" varchar NOT NULL,
    "category" varchar NOT NULL,
    "created_at" timestamptz NOT NULL DEFAULT now(),
    "updated_at" timestamptz NOT NULL DEFAULT now(),
    "deleted_at" timestamptz,
    "is_deleted" boolean NOT NULL DEFAULT false,
    PRIMARY KEY ("id"),
    CONSTRAINT "audit_document_mgmt_category_check" CHECK (category IN ('document', 'email')),
    CONSTRAINT "audit_document_mgmt_code_check" CHECK (
        (
            category = 'document'
            AND code IN (
                'audit_plan',
                'audit_summary',
                'checklist_management',
                'technical_inspection_report',
                'onsite_audit_score_sheet',
                'observer_session_score_weight',
                'committee_privacy_consent',
                'committee_nda',
                'observer_privacy_consent',
                'observer_nda'
            )
        )
        OR (
            category = 'email'
            AND code IN (
                'send_committee_recommendation',
                'committee_intent_notification',
                'committee_intent_reminder',
                'committee_session_query',
                'observer_session_query',
                'committee_session_result_agree',
                'committee_session_result_disagree',
                'observer_session_result_agree',
                'observer_session_result_disagree',
                'recommend_observer',
                'auditee_fill_notification',
                'auditee_fill_reminder',
                'security_status_presentation_reminder',
                'remind_host_pre_audit',
                'committee_pre_audit',
                'observer_pre_audit',
                'committee_review_reminder',
                'observer_review_reminder',
                'visitor_review_reminder',
                'observer_feedback_reminder',
                'visitor_feedback_reminder',
                'remind_audit_control',
                'audit_control_notification',
                'audit_control_reminder',
                'superior_review_notification',
                'audit_control_review_reminder',
                'audit_control_result_approval',
                'audit_control_result_rejection',
                'audit_control_again',
                'second_party_report_notification',
                'network_attack_drill_notification',
                'social_engineering_drill_notification',
                'second_party_report_reminder',
                'network_attack_drill_reminder',
                'social_engineering_drill_reminder',
                'second_party_report_rejection',
                'network_attack_drill_rejection',
                'second_party_report_result',
                'superior_audit_control_reminder'
            )
        )
    ),
    CONSTRAINT "audit_document_mgmt_year_code_unique" UNIQUE (year, code)
);
-- Add comments
COMMENT ON TABLE "public"."audit_document_mgmt" IS E'稽核文件類型定義';
COMMENT ON COLUMN "public"."audit_document_mgmt"."name" IS E'類型名稱';
COMMENT ON COLUMN "public"."audit_document_mgmt"."code" IS E'類型代碼';
COMMENT ON COLUMN "public"."audit_document_mgmt"."year" IS E'年度 (西元年)';
COMMENT ON COLUMN "public"."audit_document_mgmt"."category" IS E'類型分類 (document: 文件, email: 郵件)';
COMMENT ON COLUMN "public"."audit_document_mgmt"."created_at" IS E'建立時間';
COMMENT ON COLUMN "public"."audit_document_mgmt"."updated_at" IS E'更新時間';
COMMENT ON COLUMN "public"."audit_document_mgmt"."deleted_at" IS E'刪除時間';
COMMENT ON COLUMN "public"."audit_document_mgmt"."is_deleted" IS E'是否已刪除';
-- Create trigger for updated_at
CREATE OR REPLACE FUNCTION "public"."set_current_timestamp_updated_at"() RETURNS TRIGGER AS $$
DECLARE _new record;
BEGIN _new := NEW;
_new."updated_at" = NOW();
RETURN _new;
END;
$$ LANGUAGE plpgsql;
CREATE TRIGGER "set_public_audit_document_mgmt_updated_at" BEFORE
UPDATE ON "public"."audit_document_mgmt" FOR EACH ROW EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_audit_document_mgmt_updated_at" ON "public"."audit_document_mgmt" IS 'trigger to set value of column "updated_at" to current timestamp on row update';
CREATE EXTENSION IF NOT EXISTS pgcrypto;
-- Insert initial data
INSERT INTO "public"."audit_document_mgmt" ("year", "name", "code", "category")
VALUES -- Document types
    (2025, '稽核計畫文件', 'audit_plan', 'document'),
    (2025, '稽核提要文件', 'audit_summary', 'document'),
    (
        2025,
        '查檢表管理',
        'checklist_management',
        'document'
    ),
    (
        2025,
        '技術檢測填報項目',
        'technical_inspection_report',
        'document'
    ),
    (
        2025,
        '實地稽核評分表',
        'onsite_audit_score_sheet',
        'document'
    ),
    (
        2025,
        '觀察員場次評分比重設定',
        'observer_session_score_weight',
        'document'
    ),
    (
        2025,
        '稽核委員個資同意書',
        'committee_privacy_consent',
        'document'
    ),
    (2025, '稽核委員保密切結書', 'committee_nda', 'document'),
    (
        2025,
        '觀察員個資同意書',
        'observer_privacy_consent',
        'document'
    ),
    (2025, '觀察員保密切結書', 'observer_nda', 'document'),
    -- Email types
    (
        2025,
        '發送推薦委員通知信',
        'send_committee_recommendation',
        'email'
    ),
    (
        2025,
        '詢問委員意願及結果通知信',
        'committee_intent_notification',
        'email'
    ),
    (
        2025,
        '詢問委員意願及結果稽催信',
        'committee_intent_reminder',
        'email'
    ),
    (
        2025,
        '稽核委員場次詢問',
        'committee_session_query',
        'email'
    ),
    (
        2025,
        '觀察員場次詢問',
        'observer_session_query',
        'email'
    ),
    (
        2025,
        '稽核委員場次結果(有出席)',
        'committee_session_result_agree',
        'email'
    ),
    (
        2025,
        '稽核委員場次結果(沒有出席)',
        'committee_session_result_disagree',
        'email'
    ),
    (
        2025,
        '觀察員場次結果(有出席)',
        'observer_session_result_agree',
        'email'
    ),
    (
        2025,
        '觀察員場次結果(沒有出席)',
        'observer_session_result_disagree',
        'email'
    ),
    (2025, '推薦觀察員', 'recommend_observer', 'email'),
    (
        2025,
        '受稽機關填寫通知信',
        'auditee_fill_notification',
        'email'
    ),
    (
        2025,
        '受稽機關填寫稽催信',
        'auditee_fill_reminder',
        'email'
    ),
    (
        2025,
        '資安現況簡報稽催信',
        'security_status_presentation_reminder',
        'email'
    ),
    (
        2025,
        '提醒主辦人員行前通知信',
        'remind_host_pre_audit',
        'email'
    ),
    (
        2025,
        '行前通知信(稽核委員)',
        'committee_pre_audit',
        'email'
    ),
    (
        2025,
        '行前通知信(觀察員、觀摩人員)',
        'observer_pre_audit',
        'email'
    ),
    (
        2025,
        '書審稽核委員填寫稽催信',
        'committee_review_reminder',
        'email'
    ),
    (
        2025,
        '書審觀察員填寫稽催信',
        'observer_review_reminder',
        'email'
    ),
    (
        2025,
        '書審觀摩人員填寫稽催信',
        'visitor_review_reminder',
        'email'
    ),
    (
        2025,
        '觀察員心得填寫稽催信',
        'observer_feedback_reminder',
        'email'
    ),
    (
        2025,
        '觀摩人員心得填寫稽催信',
        'visitor_feedback_reminder',
        'email'
    ),
    (
        2025,
        '提醒啟動稽核管考通知信',
        'remind_audit_control',
        'email'
    ),
    (
        2025,
        '稽核管考通知信',
        'audit_control_notification',
        'email'
    ),
    (
        2025,
        '稽核管考稽催信',
        'audit_control_reminder',
        'email'
    ),
    (
        2025,
        '上級/中央目的事業主管機關審查通知信',
        'superior_review_notification',
        'email'
    ),
    (
        2025,
        '稽核管考審查稽催信',
        'audit_control_review_reminder',
        'email'
    ),
    (
        2025,
        '管考審核結果通知信(同意)',
        'audit_control_result_approval',
        'email'
    ),
    (
        2025,
        '管考審核結果通知信(不同意)',
        'audit_control_result_rejection',
        'email'
    ),
    (2025, '再次管考通知信', 'audit_control_again', 'email'),
    (
        2025,
        '第二方稽核報告填報通知信',
        'second_party_report_notification',
        'email'
    ),
    (
        2025,
        '網路攻防演練填報通知信',
        'network_attack_drill_notification',
        'email'
    ),
    (
        2025,
        '社交工程演練填報通知信',
        'social_engineering_drill_notification',
        'email'
    ),
    (
        2025,
        '第二方稽核報告填報稽催信',
        'second_party_report_reminder',
        'email'
    ),
    (
        2025,
        '網路攻防演練填報稽催信',
        'network_attack_drill_reminder',
        'email'
    ),
    (
        2025,
        '社交工程演練填報稽催信',
        'social_engineering_drill_reminder',
        'email'
    ),
    (
        2025,
        '第二方稽核報告填報退回通知信',
        'second_party_report_rejection',
        'email'
    ),
    (
        2025,
        '網路攻防演練填報退回通知信',
        'network_attack_drill_rejection',
        'email'
    ),
    (
        2025,
        '第二方稽核報告填報審核結果通知信',
        'second_party_report_result',
        'email'
    ),
    (
        2025,
        '稽核管考稽催信(上級、中央目的事業主管機關使用)',
        'superior_audit_control_reminder',
        'email'
    );