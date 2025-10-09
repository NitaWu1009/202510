UPDATE authorities
SET property_name = '中央機關'
WHERE property_name IS NULL
   OR property_name = ''
   OR property_name NOT IN (
       '中央機關',
       '地方機關',
       '行政法人',
       '公營事業',
       '財團法人',
       '民間'
   );
