-- 發送推薦委員通知信
UPDATE audit_email
SET topic_params = '{}',
    content_params = '{"link_recommend_member": "系統連結"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'send_committee_recommendation';

-- 詢問委員意願及結果通知信
UPDATE audit_email
SET topic_params = '{}',
    content_params = '{"link_query_member": "系統連結", "over_date": "填寫結束日期"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'committee_intent_notification';
  
-- 詢問委員意願及結果稽催信
UPDATE audit_email
SET topic_params = '{}',
    content_params = '{"link_query_member": "系統連結", "over_date": "填寫結束日期"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'committee_intent_reminder';

-- 稽核委員場次詢問
UPDATE audit_email
SET topic_params = '{"year_season": "年份季度"}',
    content_params = '{"link_query_member_place": "系統連結", "year_season": "年份季度", "season": "季度", "over_date": "填寫結束日期"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'committee_session_query';

-- 觀察員場次詢問
UPDATE audit_email
SET topic_params = '{"year_season": "年份季度"}',
    content_params = '{"link_query_observer_place": "系統連結", "year_season": "年份季度", "season": "季度", "over_date": "填寫結束日期"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'observer_session_query';
  
  
-- 稽核委員場次結果(有出席)
UPDATE audit_email
SET topic_params = '{"year_season": "年份季度"}',
    content_params = '{"link_member_place_result_agree": "系統連結", "sessions": "出席場次"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'committee_session_result_agree';
  
-- 稽核委員場次結果(沒有出席)
UPDATE audit_email
SET topic_params = '{"year_season": "年份季度"}',
    content_params = '{"link_member_place_result_disagree": "系統連結", "year_season": "年份季度"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'committee_session_result_disagree';
  
-- 觀察員場次結果(有出席)
UPDATE audit_email
SET topic_params = '{"year_season": "年份季度"}',
    content_params = '{"[link_observer_place_result_agree]": "系統連結", "sessions": "出席場次"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'observer_session_result_agree';

-- 觀察員場次結果(沒有出席)
UPDATE audit_email
SET topic_params = '{"year_season": "年份季度"}',
    content_params = '{"link_observer_place_result_disagree": "系統連結", "year_season": "年份季度", "season": "季度"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'observer_session_result_disagree';
  
-- 推薦觀察員
UPDATE audit_email
SET topic_params = '{"year": "年份"}',
    content_params = '{"link_recommend_observer": "系統連結"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'recommend_observer';
  
-- 受稽機關填寫通知信
UPDATE audit_email
SET topic_params = '{}',
    content_params = '{"link_place_fill": "系統連結", "over_date": "填寫結束日期"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'auditee_fill_notification';
  
-- 受稽機關填寫稽催信
UPDATE audit_email
SET topic_params = '{}',
    content_params = '{"link_place_fill": "系統連結", "over_date": "填寫結束日期"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'auditee_fill_reminder';
  
-- 資安現況簡報稽催信
UPDATE audit_email
SET topic_params = '{}',
    content_params = '{"link_place_fill": "系統連結", "over_date": "填寫結束日期"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'security_status_presentation_reminder';
  
-- 提醒主辦人員行前通知信
UPDATE audit_email
SET topic_params = '{"remind_date": "提醒稽核日期", "audit_agency": "受稽機關名稱"}',
    content_params = '{"link_place_pre_notice": "系統連結", "remind_date": "提醒稽核日期", "audit_agency": "受稽機關名稱"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'remind_host_pre_audit';
  
-- 行前通知信(稽核委員)
UPDATE audit_email
SET topic_params = '{"audit_date": "稽核日期", "audit_agency": "受稽機關名稱"}',
    content_params = '{"link_member_fill_pre": "系統連結", "facets": "委員構面", "audit_agency": "受稽機關名稱", "audit_date": "稽核日期", "meeting_address": "會議地址", "contact_info": "連絡資訊"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'committee_pre_audit';

-- 行前通知信(觀察員、觀摩人員)
UPDATE audit_email
SET topic_params = '{"audit_date": "稽核日期", "audit_agency": "受稽機關名稱"}',
    content_params = '{"link_observer_fill_pre": "系統連結-觀察員", "link_observation_fill_pre": "系統連結-觀摩人員", "audit_agency": "受稽機關名稱", "audit_date": "稽核日期", "meeting_address": "會議地址", "contact_info": "連絡資訊"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'observer_pre_audit';

-- 書審稽核委員填寫稽催信
UPDATE audit_email
SET topic_params = '{"audit_date": "稽核日期", "audit_agency": "受稽機關名稱"}',
    content_params = '{"link_member_fill_pre": "系統連結", "audit_agency": "受稽機關名稱"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'committee_review_reminder';

-- 書審觀察員填寫稽催信
UPDATE audit_email
SET topic_params = '{"audit_date": "稽核日期", "audit_agency": "受稽機關名稱"}',
    content_params = '{"link_observer_fill_pre": "系統連結", "audit_agency": "受稽機關名稱"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'observer_review_reminder';

-- 書審觀摩人員填寫稽催信
UPDATE audit_email
SET topic_params = '{"audit_date": "稽核日期", "audit_agency": "受稽機關名稱"}',
    content_params = '{"link_observation_fill_pre": "系統連結", "audit_agency": "受稽機關名稱"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'visitor_review_reminder';

-- 觀察員心得填寫稽催信
UPDATE audit_email
SET topic_params = '{"audit_date": "稽核日期", "audit_agency": "受稽機關名稱"}',
    content_params = '{"link_observer_experience": "系統連結", "audit_agency": "受稽機關名稱"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'observer_feedback_reminder';

-- 觀摩人員心得填寫稽催信
UPDATE audit_email
SET topic_params = '{"audit_date": "稽核日期", "audit_agency": "受稽機關名稱"}',
    content_params = '{"link_observation_experience": "系統連結", "audit_agency": "受稽機關名稱"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'visitor_feedback_reminder';

-- 提醒啟動稽核管考通知信
UPDATE audit_email
SET topic_params = '{}',
    content_params = '{"link_management_assessment": "系統連結"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'remind_audit_control';

-- 稽核管考通知信
UPDATE audit_email
SET topic_params = '{"management_assessment_year": "管考年度", "audit_agency": "受稽機關名稱"}',
    content_params = '{"link_management_assessment": "系統連結", "audit_agency": "受稽機關名稱", "audit_date": "稽核日期", "management_assessment_filldate": "管考填寫日期"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'audit_control_notification';

-- 稽核管考稽催信
UPDATE audit_email
SET topic_params = '{"management_assessment_year": "管考年度", "audit_agency": "受稽機關名稱"}',
    content_params = '{"link_management_assessment": "系統連結", "audit_agency": "受稽機關名稱", "audit_date": "稽核日期", "management_assessment_filldate": "管考填寫日期"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'audit_control_reminder';

-- 上級/中央目的事業主管機關審查通知信
UPDATE audit_email
SET topic_params = '{"management_assessment_year": "管考年度", "audit_agency": "受稽機關名稱"}',
    content_params = '{"link_management_assessment_sign1": "系統連結", "audit_agency": "受稽機關名稱", "audit_date": "稽核日期", "management_assessment_filldate": "管考填寫日期"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'superior_review_notification';

-- 稽核管考審查稽催信
UPDATE audit_email
SET topic_params = '{"management_assessment_year": "管考年度", "audit_agency": "受稽機關名稱"}',
    content_params = '{"link_management_assessment_sign1": "系統連結", "audit_agency": "受稽機關名稱", "audit_date": "稽核日期", "management_assessment_filldate": "管考填寫日期"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'audit_control_review_reminder';

-- 管考審核結果通知信(同意)
UPDATE audit_email
SET topic_params = '{"management_assessment_year": "管考年度", "audit_agency": "受稽機關名稱"}',
    content_params = '{"link_management_assessment": "系統連結", "audit_agency": "受稽機關名稱", "audit_date": "稽核日期", "audit_central": "上級／監督／中央目的事業主管機關"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'audit_control_result_approval';

-- 管考審核結果通知信(不同意)
UPDATE audit_email
SET topic_params = '{"management_assessment_year": "管考年度", "audit_agency": "受稽機關名稱"}',
    content_params = '{"link_management_assessment": "系統連結", "audit_agency": "受稽機關名稱", "audit_date": "稽核日期", "audit_central": "上級／監督／中央目的事業主管機關"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'audit_control_result_rejection';

-- 再次管考通知信
UPDATE audit_email
SET topic_params = '{"management_assessment_year": "管考年度", "audit_agency": "受稽機關名稱"}',
    content_params = '{"link_management_assessment": "系統連結", "audit_agency": "受稽機關名稱", "audit_date": "稽核日期", "audit_central": "上級／監督／中央目的事業主管機關"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'audit_control_again';

-- 第二方稽核報告填報通知信
UPDATE audit_email
SET topic_params = '{"management_assessment_year": "管考年度", "audit_agency": "受稽機關名稱"}',
    content_params = '{"link_management_assessment": "系統連結"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'second_party_report_notification';

-- 網路攻防演練填報通知信
UPDATE audit_email
SET topic_params = '{"net_year": "網路攻防年度", "audit_agency": "受稽機關名稱"}',
    content_params = '{"link_net": "系統連結"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'network_attack_drill_notification';

-- 社交工程演練填報通知信
UPDATE audit_email
SET topic_params = '{"social_year": "網路攻防年度", "audit_agency": "受稽機關名稱"}',
    content_params = '{"link_social": "系統連結"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'social_engineering_drill_notification';

-- 第二方稽核報告填報稽催信
UPDATE audit_email
SET topic_params = '{"audit_agency": "受稽機關名稱"}',
    content_params = '{"link_two": "系統連結"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'second_party_report_reminder';

-- 網路攻防演練填報稽催信
UPDATE audit_email
SET topic_params = '{"audit_agency": "受稽機關名稱"}',
    content_params = '{"link_net": "系統連結"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'network_attack_drill_reminder';

-- 社交工程演練填報稽催信
UPDATE audit_email
SET topic_params = '{"audit_agency": "受稽機關名稱"}',
    content_params = '{"link_social": "系統連結"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'social_engineering_drill_reminder';

-- 第二方稽核報告填報退回通知信
UPDATE audit_email
SET topic_params = '{"audit_agency": "受稽機關名稱"}',
    content_params = '{"link_two": "系統連結"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'second_party_report_rejection';

-- 網路攻防演練填報退回通知信
UPDATE audit_email
SET topic_params = '{"audit_agency": "受稽機關名稱"}',
    content_params = '{"link_net": "系統連結"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'network_attack_drill_rejection';

-- 第二方稽核報告填報審核結果通知信
UPDATE audit_email
SET topic_params = '{"audit_agency": "受稽機關名稱"}',
    content_params = '{}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'second_party_report_result';

-- 稽核管考稽催信(上級、中央目的事業主管機關使用)
UPDATE audit_email
SET topic_params = '{"management_assessment_year": "管考年度", "audit_agency": "受稽機關名稱"}',
    content_params = '{"link_management_assessment": "系統連結", "audit_agency": "受稽機關名稱", "audit_date": "稽核日期", "management_assessment_filldate": "管考填寫日期"}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'superior_audit_control_reminder';
