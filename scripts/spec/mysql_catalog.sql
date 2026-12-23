-- MySQL・MariaDBの現行DBのカタログ（表・列・索引・FK・トリガー・ビュー・プロシージャ・関数・イベント）を、1行に1つのJSONで出す。
-- gen_tables_mysql.py の入力。対象は接続したDB1つ。複数のDBを使うシステムでは、DBごとに流して別のファイルにする:
--   mysql -h <ホスト> -u <利用者> -p -N -B --raw --default-character-set=utf8mb4 <DB名> < scripts/spec/mysql_catalog.sql > <DB名>.jsonl
-- MySQL 5.7以降・MariaDB 10.2.3以降（JSON_OBJECT）。DBへは読むだけで、書き込まない。
-- CHECK制約は、製品・版で持ち方が違うので出さない（使っていれば SHOW CREATE TABLE で確かめる）。件数（table_rows）は統計の推定。
-- トリガー・ルーチン・イベントは、権限が無いと0件に見える。0件のときは、TRIGGER・EVENTの権限とルーチンの参照の権限があるかを確かめる。
SELECT JSON_OBJECT('k', 'server', 'r', JSON_OBJECT('v', VERSION(), 'm', @@sql_mode, 'c', @@character_set_server, 'l', @@collation_server, 'tz', @@time_zone, 'db', DATABASE(), 'taken', CAST(NOW() AS CHAR)));
SELECT JSON_OBJECT('k', 'schema', 'r', JSON_OBJECT('schema_name', schema_name, 'default_character_set_name', default_character_set_name, 'default_collation_name', default_collation_name))
  FROM information_schema.schemata WHERE schema_name = DATABASE();
SELECT JSON_OBJECT('k', 'tables', 'r', JSON_OBJECT('table_name', table_name, 'engine', engine, 'table_rows', table_rows, 'table_collation', table_collation, 'table_comment', table_comment))
  FROM information_schema.tables WHERE table_schema = DATABASE() AND table_type = 'BASE TABLE' ORDER BY table_name;
SELECT JSON_OBJECT('k', 'columns', 'r', JSON_OBJECT('table_name', table_name, 'column_name', column_name, 'ordinal_position', ordinal_position, 'column_default', column_default, 'is_nullable', is_nullable, 'column_type', column_type, 'collation_name', collation_name, 'column_key', column_key, 'extra', extra, 'generation_expression', generation_expression, 'column_comment', column_comment))
  FROM information_schema.columns WHERE table_schema = DATABASE() ORDER BY table_name, ordinal_position;
SELECT JSON_OBJECT('k', 'stats', 'r', JSON_OBJECT('table_name', table_name, 'index_name', index_name, 'non_unique', non_unique, 'seq_in_index', seq_in_index, 'column_name', column_name, 'sub_part', sub_part, 'nullable', nullable, 'index_type', index_type))
  FROM information_schema.statistics WHERE table_schema = DATABASE() ORDER BY table_name, index_name, seq_in_index;
SELECT JSON_OBJECT('k', 'triggers', 'r', JSON_OBJECT('trigger_name', trigger_name, 'event_object_table', event_object_table, 'action_timing', action_timing, 'event_manipulation', event_manipulation, 'action_statement', action_statement))
  FROM information_schema.triggers WHERE trigger_schema = DATABASE() ORDER BY trigger_name;
SELECT JSON_OBJECT('k', 'routines', 'r', JSON_OBJECT('routine_name', routine_name, 'routine_type', routine_type, 'routine_definition', routine_definition))
  FROM information_schema.routines WHERE routine_schema = DATABASE() ORDER BY routine_name;
SELECT JSON_OBJECT('k', 'views', 'r', JSON_OBJECT('table_name', table_name, 'view_definition', view_definition))
  FROM information_schema.views WHERE table_schema = DATABASE() ORDER BY table_name;
SELECT JSON_OBJECT('k', 'events', 'r', JSON_OBJECT('event_name', event_name, 'event_definition', event_definition))
  FROM information_schema.events WHERE event_schema = DATABASE() ORDER BY event_name;
SELECT JSON_OBJECT('k', 'fk', 'r', JSON_OBJECT('table_name', k.table_name, 'constraint_name', k.constraint_name, 'column_name', k.column_name, 'referenced_table_name', k.referenced_table_name,
    'referenced_column_name', k.referenced_column_name, 'update_rule', r.update_rule, 'delete_rule', r.delete_rule))
  FROM information_schema.key_column_usage k
  JOIN information_schema.referential_constraints r ON r.constraint_schema = k.constraint_schema AND r.constraint_name = k.constraint_name AND r.table_name = k.table_name
 WHERE k.table_schema = DATABASE() ORDER BY k.table_name, k.constraint_name, k.ordinal_position;
