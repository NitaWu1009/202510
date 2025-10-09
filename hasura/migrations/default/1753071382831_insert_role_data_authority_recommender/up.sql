INSERT INTO role (id, label, code, description, is_locked) VALUES
('59bfba47-5fcb-4dd5-aaff-30647800ece5', '稽核委員推薦機關', 'authority_committee_recommender', '稽核委員管理中推薦下屆稽核委員的機關', true),
('c38b23f0-c535-49fe-a72b-f137ac5d9e2f', '觀察員推薦機關', 'authority_observer_recommender', '觀察員管理中推薦下屆觀察員的機關', true);

UPDATE role
SET description = CASE id
    WHEN 'f802db7b-b637-4e5a-9c2e-e9111010ad09' THEN '稽核委員管理中推薦下屆稽核委員的人（前次委員）'
    WHEN 'bb07d967-4f53-4609-b1bc-1b2449241b95' THEN '觀察員管理中推薦下屆觀察員的人（前次觀察員）'
    ELSE description
END
WHERE id IN (
    'f802db7b-b637-4e5a-9c2e-e9111010ad09',
    'bb07d967-4f53-4609-b1bc-1b2449241b95'
);


-- 稽核委員推薦人
INSERT INTO role_perm (role_id, perm_code) VALUES
('59bfba47-5fcb-4dd5-aaff-30647800ece5', 'committee-management-page-page'),
('59bfba47-5fcb-4dd5-aaff-30647800ece5', 'committee-management-read-read'),
('59bfba47-5fcb-4dd5-aaff-30647800ece5', 'committee-management-update-update');

-- 觀察員推薦人
INSERT INTO role_perm (role_id, perm_code) VALUES
('c38b23f0-c535-49fe-a72b-f137ac5d9e2f', 'observer-management-page-page'),
('c38b23f0-c535-49fe-a72b-f137ac5d9e2f', 'observer-management-read-read'),
('c38b23f0-c535-49fe-a72b-f137ac5d9e2f', 'observer-management-update-update');
