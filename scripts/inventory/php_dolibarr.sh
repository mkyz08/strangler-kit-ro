#!/usr/bin/env bash
# 棚卸し: PHP（Dolibarr型の手続き型ページ＋モジュール記述子）の規模と仕様単位の候補を数える。
# 使い方: scripts/inventory/php_dolibarr.sh <legacyのルート（htdocs/の親）> <出力ディレクトリ>
# ガイド: docs/rules/inventory/php_dolibarr.md
set -euo pipefail
ROOT=${1:?legacyのルートを指定}; OUT=${2:?出力ディレクトリを指定}
H="$ROOT/htdocs"; mkdir -p "$OUT"

# 1. 規模（同梱の外部ライブラリ htdocs/includes/ を除く）
find "$H" -path "$H/includes" -prune -o -name '*.php' -print > "$OUT/php_files.txt"
echo "PHPファイル: $(wc -l < "$OUT/php_files.txt")"
echo "PHP行数: $(tr '\n' '\0' < "$OUT/php_files.txt" | xargs -0 cat | wc -l)"
for d in "$H"/*/; do
  d=${d%/}; b=$(basename "$d"); [ "$b" = includes ] || [ "$b" = langs ] && continue
  n=$(find "$d" -name '*.php' -print0 | xargs -0 cat 2>/dev/null | wc -l); echo "$n $b"
done | sort -rn > "$OUT/loc_by_dir.txt"

# 2. 画面の候補: ページ（部品のディレクトリを除いたPHPファイル）
find "$H" \( -path "$H/includes" -o -path "$H/install" -o -path "$H/langs" -o -path "$H/theme" -o -path "$H/custom" \
  -o -path '*/modulebuilder/template' -o -name class -o -name tpl -o -name lib -o -name ajax -o -name modules \
  -o -name js -o -name css \) -prune -o -name '*.php' -print | sort > "$OUT/pages.txt"
echo "画面の候補（ページ）: $(wc -l < "$OUT/pages.txt")（admin: $(grep -c '/admin/' "$OUT/pages.txt" || true)、public: $(grep -c '/public/' "$OUT/pages.txt" || true)）"
sed 's#.*/##' "$OUT/pages.txt" | sort | uniq -c | sort -rn > "$OUT/pages_by_basename.txt"
find "$H" -path "$H/includes" -prune -o -path '*/ajax/*' -name '*.php' -print | sort > "$OUT/ajax.txt"
echo "ajax: $(wc -l < "$OUT/ajax.txt")"

# モジュール記述子
ls "$H"/core/modules/mod*.class.php > "$OUT/modules.txt"; echo "モジュール: $(wc -l < "$OUT/modules.txt")"

# 3. バッチの候補
find "$ROOT/scripts" -name '*.php' 2>/dev/null | sort > "$OUT/scripts.txt"; echo "CLIスクリプト: $(wc -l < "$OUT/scripts.txt")"
grep -n "'jobtype' *=>" "$H"/core/modules/mod*.class.php > "$OUT/cronjobs.txt" || true
echo "cronジョブ定義: $(wc -l < "$OUT/cronjobs.txt")"

# 4. 帳票の候補
find "$H/core/modules" -path '*/doc/*.modules.php' | sort > "$OUT/doc_models.txt"
echo "文書モデル: $(wc -l < "$OUT/doc_models.txt")（PDF: $(grep -c '/pdf_' "$OUT/doc_models.txt" || true)、ODT: $(grep -c '/doc_generic_' "$OUT/doc_models.txt" || true)）"
find "$H/core/modules" -name 'pdf_*.php' ! -path '*/doc/*' | sort > "$OUT/other_pdf.txt"; echo "その他のPDF: $(wc -l < "$OUT/other_pdf.txt")"
ls "$H"/core/modules/export/export_*.modules.php "$H"/core/modules/import/import_*.modules.php > "$OUT/export_import.txt" 2>/dev/null || true
echo "エクスポート・インポート形式: $(wc -l < "$OUT/export_import.txt")"

# 5. 外部連携の候補
find "$H" -path "$H/includes" -prune -o -name 'api_*.class.php' -print | sort > "$OUT/api.txt"; echo "REST API: $(wc -l < "$OUT/api.txt")"
ls "$H"/webservices/server_*.php > "$OUT/soap.txt" 2>/dev/null || true; echo "SOAP: $(wc -l < "$OUT/soap.txt")"
grep -rlE "curl_init|getURLContent\(|SoapClient|ldap_connect|imap_open|ftp_connect|ssh2_connect" "$H" --include=*.php \
  | grep -v "/includes/" | sort > "$OUT/external_calls.txt" || true
echo "外部呼び出しのあるファイル: $(wc -l < "$OUT/external_calls.txt")"

# 6. DB
ls "$H"/install/mysql/tables/llx_*.sql | grep -v '\.key\.sql' | sed 's#.*/##; s/\.sql$//; s/-.*//' | sort -u > "$OUT/tables.txt"
echo "テーブル（DDL）: $(wc -l < "$OUT/tables.txt")（llx_c_*: $(grep -c '^llx_c_' "$OUT/tables.txt" || true)、*_extrafields: $(grep -c '_extrafields$' "$OUT/tables.txt" || true)）"
grep -ho "CREATE TRIGGER [a-z_0-9]*\|CREATE OR REPLACE FUNCTION [A-Za-z_0-9]*" "$H"/install/pgsql/functions/*.sql 2>/dev/null \
  | sort | uniq -c > "$OUT/pg_objects.txt" || true
echo "出力: $OUT"
