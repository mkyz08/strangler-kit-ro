-- PostgreSQLの現行DBのカタログ（テーブル・列・制約・索引・トリガー・ビュー・関数・プロシージャ・シーケンス）を1つのJSONで出す。
-- gen_tables_pg.py の入力。psqlで流し、出力をそのまま1つのJSONにする:
--   psql "<接続文字列>" -X -At -v ON_ERROR_STOP=1 -f scripts/spec/pg_catalog.sql > catalog.json
-- 対象は、システムのスキーマ（pg_catalog・information_schema・pg_toast・pg_temp_*）と拡張機能が作ったオブジェクトを除く全スキーマ。
-- 名前は public スキーマのものはそのまま、それ以外は「スキーマ.名前」にする（schema の項目にも入れる）。
-- 件数は統計（pg_class.reltuples。最後の ANALYZE・VACUUM の時点の推定。一度も ANALYZE していない表は空）。正確な件数が要る表は個別に数える。
-- 定義の正本は現行DB。取得日と取得元のDBを定義書に書く。DBへは読むだけで、書き込まない。
WITH
ns AS (
  SELECT n.oid, n.nspname
    FROM pg_namespace n
   WHERE n.nspname NOT IN ('pg_catalog', 'information_schema', 'pg_toast')
     AND n.nspname NOT LIKE 'pg_temp_%' AND n.nspname NOT LIKE 'pg_toast_temp_%'
     AND NOT EXISTS (SELECT 1 FROM pg_depend d WHERE d.classid = 'pg_namespace'::regclass AND d.objid = n.oid AND d.deptype = 'e')
),
qn AS (  -- 表示する名前
  SELECT c.oid, CASE WHEN ns.nspname = 'public' THEN c.relname ELSE ns.nspname || '.' || c.relname END AS name, ns.nspname AS schema, c.relkind
    FROM pg_class c JOIN ns ON ns.oid = c.relnamespace
   WHERE NOT EXISTS (SELECT 1 FROM pg_depend d WHERE d.classid = 'pg_class'::regclass AND d.objid = c.oid AND d.deptype = 'e')
),
tbl AS (
  SELECT q.oid, q.name, q.schema, c.relkind, c.relpersistence, c.relispartition
    FROM qn q JOIN pg_class c ON c.oid = q.oid
   WHERE q.relkind IN ('r', 'p', 'f')  -- 通常の表・パーティション表（親）・外部表
),
fn AS (
  SELECT CASE WHEN ns.nspname = 'public' THEN p.proname ELSE ns.nspname || '.' || p.proname END AS name, ns.nspname AS schema, p.*
    FROM pg_proc p JOIN ns ON ns.oid = p.pronamespace
   WHERE NOT EXISTS (SELECT 1 FROM pg_depend d WHERE d.classid = 'pg_proc'::regclass AND d.objid = p.oid AND d.deptype = 'e')
)
SELECT json_build_object(
 'tables', (SELECT coalesce(json_agg(json_build_object(
     'table', t.name, 'schema', t.schema,
     'kind', CASE t.relkind WHEN 'p' THEN 'パーティション表（親）' WHEN 'f' THEN '外部表' ELSE CASE WHEN t.relispartition THEN 'パーティション（子）' ELSE '表' END END,
     'unlogged', t.relpersistence = 'u',
     'comment', obj_description(t.oid, 'pg_class'),
     'columns', (SELECT coalesce(json_agg(json_build_object(
          'no', a.attnum, 'name', a.attname, 'type', format_type(a.atttypid, a.atttypmod),
          'base_type', (SELECT ty.typname FROM pg_type ty WHERE ty.oid = a.atttypid),
          'nullable', NOT a.attnotnull,
          'ident', CASE a.attidentity WHEN 'a' THEN 'ALWAYS' WHEN 'd' THEN 'BY DEFAULT' ELSE NULL END,
          'generated', CASE WHEN a.attgenerated = 's' THEN pg_get_expr(ad.adbin, ad.adrelid) END,
          'default_def', CASE WHEN a.attgenerated = '' THEN pg_get_expr(ad.adbin, ad.adrelid) END,
          'collation', CASE WHEN a.attcollation <> 0 AND a.attcollation <> (SELECT ty.typcollation FROM pg_type ty WHERE ty.oid = a.atttypid)
                            THEN (SELECT co.collname FROM pg_collation co WHERE co.oid = a.attcollation) END,
          'comment', col_description(a.attrelid, a.attnum)) ORDER BY a.attnum), '[]')
        FROM pg_attribute a LEFT JOIN pg_attrdef ad ON ad.adrelid = a.attrelid AND ad.adnum = a.attnum
       WHERE a.attrelid = t.oid AND a.attnum > 0 AND NOT a.attisdropped),
     'indexes', (SELECT coalesce(json_agg(json_build_object(
          'name', ic.relname, 'pk', i.indisprimary, 'uniq', i.indisunique,
          'uniq_con', EXISTS (SELECT 1 FROM pg_constraint k WHERE k.conindid = i.indexrelid AND k.contype = 'u'),
          'nulls_not_distinct', (SELECT CASE WHEN current_setting('server_version_num')::int >= 150000
                                  THEN (SELECT (row_to_json(ii)->>'indnullsnotdistinct')::boolean FROM pg_index ii WHERE ii.indexrelid = i.indexrelid) END),
          'method', am.amname,
          'cols', (SELECT string_agg(pg_get_indexdef(i.indexrelid, k, true), ',' ORDER BY k) FROM generate_series(1, i.indnkeyatts) k),
          'include', (SELECT string_agg(pg_get_indexdef(i.indexrelid, k, true), ',' ORDER BY k) FROM generate_series(i.indnkeyatts + 1, i.indnatts) k),
          'filter', pg_get_expr(i.indpred, i.indrelid),
          'valid', i.indisvalid,
          'def', pg_get_indexdef(i.indexrelid)) ORDER BY i.indisprimary DESC, ic.relname), '[]')
        FROM pg_index i JOIN pg_class ic ON ic.oid = i.indexrelid JOIN pg_am am ON am.oid = ic.relam
       WHERE i.indrelid = t.oid),
     'checks', (SELECT coalesce(json_agg(json_build_object(
          'name', k.conname, 'definition', pg_get_constraintdef(k.oid, true), 'validated', k.convalidated,
          'col', (SELECT string_agg(a.attname, ',') FROM pg_attribute a WHERE a.attrelid = k.conrelid AND a.attnum = ANY (k.conkey))) ORDER BY k.conname), '[]')
        FROM pg_constraint k WHERE k.conrelid = t.oid AND k.contype IN ('c', 'x')),
     'triggers', (SELECT coalesce(json_agg(json_build_object(
          'name', tg.tgname,
          'timing', CASE WHEN tg.tgtype & 2 <> 0 THEN 'BEFORE' WHEN tg.tgtype & 64 <> 0 THEN 'INSTEAD OF' ELSE 'AFTER' END,
          'events', concat_ws(',', CASE WHEN tg.tgtype & 4 <> 0 THEN 'INSERT' END, CASE WHEN tg.tgtype & 16 <> 0 THEN 'UPDATE' END,
                              CASE WHEN tg.tgtype & 8 <> 0 THEN 'DELETE' END, CASE WHEN tg.tgtype & 32 <> 0 THEN 'TRUNCATE' END),
          'level', CASE WHEN tg.tgtype & 1 <> 0 THEN 'ROW' ELSE 'STATEMENT' END,
          'enabled', tg.tgenabled <> 'D',
          'function', (SELECT f.name FROM fn f WHERE f.oid = tg.tgfoid),
          'def', pg_get_triggerdef(tg.oid, true)) ORDER BY tg.tgname), '[]')
        FROM pg_trigger tg WHERE tg.tgrelid = t.oid AND NOT tg.tgisinternal),
     'row_count', (SELECT CASE WHEN c.reltuples >= 0 THEN c.reltuples::bigint END FROM pg_class c WHERE c.oid = t.oid)
   ) ORDER BY t.name), '[]') FROM tbl t),
 'fks', (SELECT coalesce(json_agg(json_build_object(
     'name', k.conname, 'from', qf.name, 'to', qt.name,
     'on_delete', CASE k.confdeltype WHEN 'a' THEN 'NO ACTION' WHEN 'r' THEN 'RESTRICT' WHEN 'c' THEN 'CASCADE' WHEN 'n' THEN 'SET NULL' WHEN 'd' THEN 'SET DEFAULT' END,
     'on_update', CASE k.confupdtype WHEN 'a' THEN 'NO ACTION' WHEN 'r' THEN 'RESTRICT' WHEN 'c' THEN 'CASCADE' WHEN 'n' THEN 'SET NULL' WHEN 'd' THEN 'SET DEFAULT' END,
     'deferrable', k.condeferrable, 'deferred', k.condeferred, 'not_trusted', NOT k.convalidated,
     'from_cols', (SELECT string_agg(a.attname, ',' ORDER BY x.n) FROM unnest(k.conkey) WITH ORDINALITY x(c, n) JOIN pg_attribute a ON a.attrelid = k.conrelid AND a.attnum = x.c),
     'to_cols', (SELECT string_agg(a.attname, ',' ORDER BY x.n) FROM unnest(k.confkey) WITH ORDINALITY x(c, n) JOIN pg_attribute a ON a.attrelid = k.confrelid AND a.attnum = x.c)
   ) ORDER BY k.conname), '[]')
   FROM pg_constraint k JOIN qn qf ON qf.oid = k.conrelid JOIN qn qt ON qt.oid = k.confrelid
  WHERE k.contype = 'f' AND NOT EXISTS (SELECT 1 FROM pg_class c WHERE c.oid = k.conrelid AND c.relispartition)),
 'modules', (SELECT coalesce(json_agg(m ORDER BY m->>'kind', m->>'name'), '[]') FROM (
   SELECT json_build_object(
     'name', f.name, 'schema', f.schema,
     'kind', CASE WHEN f.prokind = 'p' THEN 'PROCEDURE' WHEN f.prokind = 'a' THEN 'AGGREGATE' WHEN f.prokind = 'w' THEN 'WINDOW'
                  WHEN f.prorettype = 'trigger'::regtype THEN 'TRIGGER_FUNCTION' WHEN f.proretset THEN 'SET_FUNCTION' ELSE 'FUNCTION' END,
     'language', (SELECT l.lanname FROM pg_language l WHERE l.oid = f.prolang),
     'args', pg_get_function_arguments(f.oid),
     'returns', CASE WHEN f.prokind = 'p' THEN NULL ELSE pg_get_function_result(f.oid) END,
     'params', (SELECT coalesce(json_agg(json_build_object(
          'no', x.n, 'name', coalesce(f.proargnames[x.n], ''), 'type', format_type(x.ty, NULL),
          'mode', CASE coalesce(f.proargmodes[x.n], 'i') WHEN 'i' THEN 'IN' WHEN 'o' THEN 'OUT' WHEN 'b' THEN 'INOUT' WHEN 'v' THEN 'VARIADIC' WHEN 't' THEN 'TABLE' END)
          ORDER BY x.n), '[]')
        FROM unnest(coalesce(f.proallargtypes, f.proargtypes::oid[])) WITH ORDINALITY x(ty, n)),
     'volatility', CASE f.provolatile WHEN 'i' THEN 'IMMUTABLE' WHEN 's' THEN 'STABLE' ELSE 'VOLATILE' END,
     'security_definer', f.prosecdef,
     'overloads', (SELECT count(*) FROM fn g WHERE g.name = f.name),
     'definition', CASE WHEN f.prokind IN ('a', 'w') THEN NULL ELSE pg_get_functiondef(f.oid) END,
     'comment', obj_description(f.oid, 'pg_proc'),
     'columns', NULL, 'refs', NULL) AS m
     FROM fn f
   UNION ALL
   SELECT json_build_object(
     'name', q.name, 'schema', q.schema, 'kind', CASE q.relkind WHEN 'm' THEN 'MATERIALIZED_VIEW' ELSE 'VIEW' END,
     'language', 'sql', 'args', NULL, 'returns', NULL, 'params', '[]'::json, 'volatility', NULL, 'security_definer', false, 'overloads', 1,
     'definition', pg_get_viewdef(q.oid, true),
     'comment', obj_description(q.oid, 'pg_class'),
     'columns', (SELECT coalesce(json_agg(json_build_object('no', a.attnum, 'name', a.attname, 'type', format_type(a.atttypid, a.atttypmod),
                   'nullable', NOT a.attnotnull) ORDER BY a.attnum), '[]')
                   FROM pg_attribute a WHERE a.attrelid = q.oid AND a.attnum > 0 AND NOT a.attisdropped),
     -- ビューが参照する表・ビュー（pg_depend 経由の正確な依存。関数の本文は文字列なので依存が記録されない）
     'refs', (SELECT coalesce(json_agg(DISTINCT jsonb_build_object('name', r.name)), '[]')
                FROM pg_rewrite rw JOIN pg_depend d ON d.classid = 'pg_rewrite'::regclass AND d.objid = rw.oid AND d.refclassid = 'pg_class'::regclass
                JOIN qn r ON r.oid = d.refobjid
               WHERE rw.ev_class = q.oid AND d.refobjid <> q.oid)) AS m
     FROM qn q WHERE q.relkind IN ('v', 'm')
 ) s),
 'sequences', (SELECT coalesce(json_agg(json_build_object(
     'name', q.name, 'type', format_type(s.seqtypid, NULL), 'start', s.seqstart, 'increment', s.seqincrement,
     'min', s.seqmin, 'max', s.seqmax, 'cache', s.seqcache, 'cycle', s.seqcycle,
     'owned_by', (SELECT t.name || '.' || a.attname FROM pg_depend d JOIN qn t ON t.oid = d.refobjid
                    JOIN pg_attribute a ON a.attrelid = d.refobjid AND a.attnum = d.refobjsubid
                   WHERE d.classid = 'pg_class'::regclass AND d.objid = q.oid AND d.refclassid = 'pg_class'::regclass AND d.deptype IN ('a', 'i') LIMIT 1),
     'identity', EXISTS (SELECT 1 FROM pg_depend d WHERE d.classid = 'pg_class'::regclass AND d.objid = q.oid AND d.deptype = 'i')
   ) ORDER BY q.name), '[]')
   FROM qn q JOIN pg_sequence s ON s.seqrelid = q.oid),
 'info', json_build_object(
     'db', current_database(), 'taken', to_char(now(), 'YYYY-MM-DD"T"HH24:MI:SS'), 'version', version(),
     'collation', (SELECT datcollate FROM pg_database WHERE datname = current_database()),
     'ctype', (SELECT datctype FROM pg_database WHERE datname = current_database()),
     'provider', (SELECT CASE WHEN current_setting('server_version_num')::int >= 150000
                   THEN (SELECT row_to_json(d)->>'datlocprovider' FROM pg_database d WHERE d.datname = current_database()) END),
     'encoding', pg_encoding_to_char((SELECT encoding FROM pg_database WHERE datname = current_database())),
     'timezone', current_setting('TimeZone'), 'datestyle', current_setting('DateStyle'),
     'standard_conforming_strings', current_setting('standard_conforming_strings'),
     'schemas', (SELECT json_agg(nspname ORDER BY nspname) FROM ns),
     'extensions', (SELECT coalesce(json_agg(e.extname || ' ' || e.extversion ORDER BY e.extname), '[]') FROM pg_extension e))
);
