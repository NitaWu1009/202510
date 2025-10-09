UPDATE phrases SET "order" = 8 WHERE id = '0c78a558-3e9f-495f-9f05-64e42acbab06';

UPDATE phrases SET "order" = 5, name = '財團法人(屬政府捐助超過50%者)' WHERE id = '199d2f2c-5998-442f-9e90-778d1a13e15a';
UPDATE phrases SET "order" = 4, name = '財團法人(屬政府捐助50%以下者)' WHERE id = '0769283a-8ed6-4aac-8481-b378817f4f12';

INSERT INTO phrases (id, code, name, "order", is_active, created_at, updated_at, updated_by) VALUES
(
    gen_random_uuid(),
    'property_name',
    '財團法人(屬政府捐助50%以下，但為主管機關加強監督之財團法人)',
    6,
    true,
    now(),
    now(),
    'system'
),
(
    gen_random_uuid(),
    'property_name',
    '財團法人(屬日本撤退臺灣接收其所遺留財產而成立者)',
    7,
    true,
    now(),
    now(),
    'system'
);
