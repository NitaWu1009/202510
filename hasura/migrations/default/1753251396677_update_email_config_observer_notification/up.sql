UPDATE audit_email 
SET topic_params = '{"year": "年份"}',
    content_params = '{"year": "年份", "link_query_observer": "系統連結", "over_date": "填寫結束日期"}',
    content = '您好\n臺端經遴選為「 {{ year }}政府機關資通安全稽核」觀察員,請查照。\n一、為辦理{{ year }}年資通安全稽核計畫整備作業,請依附件「數位發展部資通安全署蒐集個人資料告知事項暨個人資料提供同意書」及「資通安全稽核計畫業務參與人員保密切結書」填妥相關資料,並於{{ over_date }}前以電子郵件回復掃描檔予本案聯絡人,俾憑彙辦。\n三、有關{{ year }}年行政院國家資通安全會報資安稽核觀察員訓練及場次調查事宜,後續將另行通知。 \n系統連結：{{ link_query_observer }}'
FROM audit_document_mgmt
WHERE audit_email.type_id = audit_document_mgmt.id
  AND audit_document_mgmt.code = 'observer_notification';
