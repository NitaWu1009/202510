-- 更新 highter
UPDATE authorities a
SET highter_name = h.authority_name,
    higher_oid  = h.authority_oid
FROM authorities h
WHERE a.highter_authority_id = h.id;

-- 更新 central
UPDATE authorities a
SET central_name = c.authority_name,
    central_oid  = c.authority_oid
FROM authorities c
WHERE a.central_authority_id = c.id;

-- 更新 parent
UPDATE authorities a
SET parent_name = p.authority_name,
    parent_oid  = p.authority_oid
FROM authorities p
WHERE a.parent_authority_id = p.id;

-- 更新 report
UPDATE authorities a
SET report_name = r.authority_name,
    report_oid  = r.authority_oid
FROM authorities r
WHERE a.report_authority_id = r.id;
