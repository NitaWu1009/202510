UPDATE role
SET is_visible = false
WHERE id IN (
'f802db7b-b637-4e5a-9c2e-e9111010ad09', 
'ba827cf5-d367-4891-8682-a140fb9debaa', 
'c02fdd5a-5adc-4c5f-8c13-4214dd241c64', 
'bb07d967-4f53-4609-b1bc-1b2449241b95', 
'fe90d89d-5a50-4222-87b0-fadcf0a5db4d', 
'ed661d27-a49d-4879-85a9-7bb5b3915b88', 
'b4c68dd8-b871-4183-93a1-34763870b476', 
'235d049b-3198-402b-b7ea-e10fcc15d907', 
'90033d86-99de-4f64-bd73-a592c6b63cda', 
'8c133660-3c3d-471d-9256-cd25b1a4773a', 
'cb6ad6c0-c85b-4f2b-b8a3-3d18809fb914', 
'107f2ffb-5d66-4a8f-beb6-e4948d66a2ce', 
'4515cc5e-a1eb-4f24-9c85-0bfe44e031ea');

INSERT INTO role (id, label, description, is_locked, is_visible) VALUES
('94aaa0af-5113-43b2-a6db-56d7379c68c4', '一般權限', '稽核委員管理中推薦下屆稽核委員的人（前次委員或機關）', true, true);
