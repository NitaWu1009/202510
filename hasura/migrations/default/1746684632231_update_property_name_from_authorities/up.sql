UPDATE authorities SET property_name = '財團法人(屬政府捐助超過50%者)' WHERE property_name = '行政法人';
UPDATE authorities SET property_name = '財團法人(屬政府捐助50%以下者)' WHERE property_name = '財團法人';
