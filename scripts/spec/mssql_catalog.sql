-- SQL Serverの現行DBのカタログ（テーブル・列・制約・索引・トリガー・ビュー・プロシージャ・関数）を1つのJSONで出す。
-- gen_tables_mssql.py の入力。sqlcmdで流し、出力の行を連結して1つのJSONにする:
--   sqlcmd -S … -d <DB> -y 0 -i scripts/spec/mssql_catalog.sql | tr -d '\r\n' > catalog.json
--   （新しいsqlcmdは -h -1 と -y 0 を同時に指定できない。-y 0 だけで見出し行は出ない。出る版では先頭の見出し行を除く）
-- ビュー・表関数（TF・IF）の列は、型・長さ・精度・位取りまで取る（decimal(精度,位取り)を骨格に出すため）。
-- 定義の正本は現行DB。取得日と取得元のDBを定義書に書く。
SET NOCOUNT ON;
SELECT
 (SELECT t.name AS [table],
   (SELECT c.column_id AS no, c.name, TYPE_NAME(c.user_type_id) AS type, c.max_length, c.precision, c.scale,
           c.is_nullable AS nullable, c.is_identity AS ident, c.is_computed AS computed,
           cc.definition AS computed_def, dc.name AS default_name, dc.definition AS default_def, c.collation_name AS collation
      FROM sys.columns c
      LEFT JOIN sys.default_constraints dc ON dc.object_id = c.default_object_id
      LEFT JOIN sys.computed_columns cc ON cc.object_id = c.object_id AND cc.column_id = c.column_id
     WHERE c.object_id = t.object_id ORDER BY c.column_id FOR JSON PATH) AS columns,
   (SELECT i.name, i.type_desc AS kind, i.is_primary_key AS pk, i.is_unique AS uniq, i.is_unique_constraint AS uniq_con,
           i.filter_definition AS filter,
           STUFF((SELECT ',' + c2.name + CASE WHEN ic.is_descending_key = 1 THEN ' DESC' ELSE '' END
                    FROM sys.index_columns ic JOIN sys.columns c2 ON c2.object_id = ic.object_id AND c2.column_id = ic.column_id
                   WHERE ic.object_id = i.object_id AND ic.index_id = i.index_id AND ic.is_included_column = 0
                   ORDER BY ic.key_ordinal FOR XML PATH('')), 1, 1, '') AS cols,
           STUFF((SELECT ',' + c2.name
                    FROM sys.index_columns ic JOIN sys.columns c2 ON c2.object_id = ic.object_id AND c2.column_id = ic.column_id
                   WHERE ic.object_id = i.object_id AND ic.index_id = i.index_id AND ic.is_included_column = 1
                   FOR XML PATH('')), 1, 1, '') AS include
      FROM sys.indexes i WHERE i.object_id = t.object_id AND i.type > 0 ORDER BY i.index_id FOR JSON PATH) AS indexes,
   (SELECT ck.name, ck.definition, COL_NAME(ck.parent_object_id, ck.parent_column_id) AS col, ck.is_disabled AS disabled
      FROM sys.check_constraints ck WHERE ck.parent_object_id = t.object_id ORDER BY ck.name FOR JSON PATH) AS checks,
   (SELECT tr.name, tr.is_disabled AS disabled, tr.is_instead_of_trigger AS instead_of,
           STUFF((SELECT ',' + te.type_desc FROM sys.trigger_events te WHERE te.object_id = tr.object_id FOR XML PATH('')), 1, 1, '') AS events
      FROM sys.triggers tr WHERE tr.parent_id = t.object_id FOR JSON PATH) AS triggers,
   (SELECT SUM(p.rows) FROM sys.partitions p WHERE p.object_id = t.object_id AND p.index_id IN (0, 1)) AS row_count
  FROM sys.tables t WHERE t.is_ms_shipped = 0 ORDER BY t.name FOR JSON PATH) AS tables,
 (SELECT fk.name, OBJECT_NAME(fk.parent_object_id) AS [from], OBJECT_NAME(fk.referenced_object_id) AS [to],
         fk.delete_referential_action_desc AS on_delete, fk.update_referential_action_desc AS on_update,
         fk.is_disabled AS disabled, fk.is_not_trusted AS not_trusted,
         STUFF((SELECT ',' + COL_NAME(fc.parent_object_id, fc.parent_column_id) FROM sys.foreign_key_columns fc
                 WHERE fc.constraint_object_id = fk.object_id ORDER BY fc.constraint_column_id FOR XML PATH('')), 1, 1, '') AS from_cols,
         STUFF((SELECT ',' + COL_NAME(fc.referenced_object_id, fc.referenced_column_id) FROM sys.foreign_key_columns fc
                 WHERE fc.constraint_object_id = fk.object_id ORDER BY fc.constraint_column_id FOR XML PATH('')), 1, 1, '') AS to_cols
    FROM sys.foreign_keys fk ORDER BY fk.name FOR JSON PATH) AS fks,
 (SELECT o.name, o.type_desc AS kind, OBJECT_NAME(o.parent_object_id) AS parent, m.definition,
   (SELECT p.parameter_id AS no, p.name, TYPE_NAME(p.user_type_id) AS type, p.max_length, p.precision, p.scale,
           p.is_output AS [output], p.has_default_value AS has_default
      FROM sys.parameters p WHERE p.object_id = o.object_id ORDER BY p.parameter_id FOR JSON PATH) AS params,
   (SELECT c.column_id AS no, c.name, TYPE_NAME(c.user_type_id) AS type, c.max_length, c.precision, c.scale, c.is_nullable AS nullable
      FROM sys.columns c WHERE c.object_id = o.object_id AND o.type IN ('V', 'TF', 'IF') ORDER BY c.column_id FOR JSON PATH) AS columns,
   (SELECT DISTINCT d.referenced_entity_name AS name FROM sys.sql_expression_dependencies d
     WHERE d.referencing_id = o.object_id AND d.referenced_entity_name IS NOT NULL FOR JSON PATH) AS refs
  FROM sys.objects o JOIN sys.sql_modules m ON m.object_id = o.object_id
 WHERE o.is_ms_shipped = 0 ORDER BY o.type_desc, o.name FOR JSON PATH) AS modules,
 (SELECT DB_NAME() AS db, CONVERT(varchar(30), SYSDATETIME(), 126) AS taken, @@VERSION AS version,
         CONVERT(nvarchar(128), DATABASEPROPERTYEX(DB_NAME(), 'Collation')) AS collation FOR JSON PATH, WITHOUT_ARRAY_WRAPPER) AS info
FOR JSON PATH, WITHOUT_ARRAY_WRAPPER;
