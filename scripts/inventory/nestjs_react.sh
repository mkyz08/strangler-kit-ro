#!/usr/bin/env bash
# 棚卸し: NestJS（サーバ）＋React（SPA）のモノレポの規模と仕様単位の候補を数える。
# 使い方: scripts/inventory/nestjs_react.sh <legacyのルート> <出力ディレクトリ> [サーバの相対パス] [画面の相対パス]
#   既定: packages/server・packages/webapp
# ガイド: docs/rules/inventory/nestjs_react.md
# 出力のファイルの行は「ファイル:行:内容」。現行ソースは読むだけで変更しない。
set -euo pipefail
ROOT=$(cd "${1:?legacyのルートを指定}" && pwd); mkdir -p "${2:?出力ディレクトリを指定}"; OUT=$(cd "$2" && pwd)
S=${3:-packages/server}; W=${4:-packages/webapp}
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
cd "$ROOT"
[ -d "$S/src" ] && [ -d "$W/src" ] || { echo "サーバ($S/src)か画面($W/src)が見つかりません" >&2; exit 1; }

PRUNE=( \( -name node_modules -o -name dist -o -name build -o -name .git -o -name graphify-out \) -prune -o )
code() { find "$1" "${PRUNE[@]}" -type f \( -name '*.ts' -o -name '*.tsx' -o -name '*.js' -o -name '*.jsx' \) \
  ! -name '*.spec.*' ! -name '*.test.*' ! -name '*.e2e-spec.*' ! -name '*.d.ts' -print | sort; }
loc() { tr '\n' '\0' | xargs -0 -r cat | wc -l; }
# 空行と、行頭がコメント（// /* *）の行を除いた行数
net() { tr '\n' '\0' | xargs -0 -r cat | grep -cvE '^[[:space:]]*($|//|/\*|\*)' || true; }
hit() { grep -rnE --include='*.ts' --include='*.tsx' --include='*.js' --exclude='*.spec.*' --exclude='*.test.*' --exclude-dir=node_modules "$1" "$2" || true; }
cnt() { wc -l < "$1"; }

echo "# 1. 規模（テストを除く。総行数／空行・コメント行を除いた行数）"
for d in "$S" "$W" shared/*; do [ -d "$d" ] || continue
  code "$d" > "$OUT/.f"; echo "$d: $(cnt "$OUT/.f")ファイル $(loc < "$OUT/.f") / $(net < "$OUT/.f")行"; done
for d in "$S"/src/modules/*/; do [ -d "$d" ] || continue; code "$d" > "$OUT/.f"; echo "$(loc < "$OUT/.f") $(basename "$d")"; done | sort -rn > "$OUT/server_modules_loc.txt"
echo "サーバのモジュール: $(cnt "$OUT/server_modules_loc.txt")"
find "$W/src" "$S/src" -type d \( -name ee -o -name EE \) | sort > "$OUT/ee_dirs.txt"
echo "別ライセンスの可能性があるディレクトリ(ee/EE): $(cnt "$OUT/ee_dirs.txt")"

echo "# 2. 画面"
# 1行に書かれた path と、path: の次の行に書かれたものの両方を拾う
hit "^[[:space:]]*path:" "$W/src/routes" > "$OUT/routes.txt"
hit "<(Private|Public)?Route[[:space:]].*path=" "$W/src" > "$OUT/route_elements.txt"
echo "ルート定義(path:): $(cnt "$OUT/routes.txt")、<Route path>: $(cnt "$OUT/route_elements.txt")"
for k in Drawers Dialogs Alerts; do ls -1 "$W/src/containers/$k" > "$OUT/webapp_$k.txt" 2>/dev/null || : > "$OUT/webapp_$k.txt"; done
{ grep -nE "^[[:space:]]*[A-Z_]+ *= *['\"]" "$W/src/constants/drawers.ts" 2>/dev/null || true; } > "$OUT/drawer_names.txt"
echo "ドロワーの名前(定数): $(cnt "$OUT/drawer_names.txt")、ドロワーのディレクトリ: $(cnt "$OUT/webapp_Drawers.txt")、ダイアログ: $(cnt "$OUT/webapp_Dialogs.txt")、確認(Alert)の分類: $(cnt "$OUT/webapp_Alerts.txt")"
hit "^[[:space:]]*@Controller\(" "$S/src" > "$OUT/controllers.txt"
hit "^[[:space:]]*@(Get|Post|Put|Patch|Delete|All)\(" "$S/src" > "$OUT/endpoints.txt"
echo "Controller: $(cnt "$OUT/controllers.txt")、エンドポイント: $(cnt "$OUT/endpoints.txt")"
hit "@(PublicRoute|Public|SkipAuth|IgnoreTenant[A-Za-z]*)\(" "$S/src" > "$OUT/public_endpoints.txt"
echo "認証・テナントの検査を外す印: $(cnt "$OUT/public_endpoints.txt")"

echo "# 3. バッチ"
hit "^[[:space:]]*@Processor\(" "$S/src" > "$OUT/processors.txt"
hit "^[[:space:]]*@(Cron|Interval|Timeout)\(" "$S/src" > "$OUT/cron.txt"
hit "repeat:|upsertJobScheduler\(|addRepeatableJob" "$S/src" > "$OUT/repeat_jobs.txt"
hit "^[[:space:]]*@(Command|SubCommand)\(" "$S/src" > "$OUT/cli_commands.txt"
echo "@Processor: $(cnt "$OUT/processors.txt")、@Cron等: $(cnt "$OUT/cron.txt")、繰り返し登録: $(cnt "$OUT/repeat_jobs.txt")、CLIコマンド: $(cnt "$OUT/cli_commands.txt")"

echo "# 4. 帳票"
hit "application/pdf|convertHtmlContent|ApplicationPdf|text/csv|ApplicationCsv|spreadsheetml|ApplicationXlsx|XLSX\.|exceljs" "$S/src" > "$OUT/report_hits.txt"
cut -d: -f1 "$OUT/report_hits.txt" | sort -u > "$OUT/report_files.txt"
echo "PDF・CSV・XLSXに触れるファイル: $(cnt "$OUT/report_files.txt")"
ls -1d "$S"/src/modules/FinancialStatements/modules/*/ 2>/dev/null | xargs -r -n1 basename > "$OUT/financial_modules.txt" || true
echo "財務諸表のモジュール(部品を含む): $(cnt "$OUT/financial_modules.txt")"

echo "# 5. 外部連携"
hit "from '(axios|stripe|plaid|openai|twilio|resend|nodemailer|@aws-sdk/[a-z0-9-]+|@clickhouse/client|posthog-node|chromiumly|@ai-sdk/[a-z-]+|google-auth-library|passport-[a-z0-9-]+)'|[^A-Za-z.]fetch\(" "$S/src" > "$OUT/external_calls.txt"
echo "外部呼び出しのあるファイル: $(cut -d: -f1 "$OUT/external_calls.txt" | sort -u | wc -l)"

echo "# 5.5 権限の検査とイベントの購読（候補。ソースで確かめる）"
python3 -I "$HERE/nestjs_guards.py" "$S/src" "$OUT" || true  # 読めないデコレータがあると1。件数は表示に出る

echo "# 6. DB（マイグレーションを順に追った最終形）"
python3 -I - "$ROOT" "$S" "$OUT" <<'P'
import os, re, sys
root, server, out = sys.argv[1:]
base = os.path.join(root, server, 'src')
dirs = {}
for d, subs, files in os.walk(base):
    subs[:] = [s for s in subs if s not in ('node_modules', 'dist')]
    if os.path.basename(d) == 'migrations':
        dirs[d] = sorted(f for f in files if re.search(r'\.(js|ts)$', f) and '.spec.' not in f)
Q = r"""\(\s*['"`]([A-Za-z0-9_]+)['"`]"""
ev = re.compile(r'\.(createTable|createTableIfNotExists|dropTable|dropTableIfExists)' + Q +
                r'|\.renameTable' + Q + r"""\s*,\s*['"`]([A-Za-z0-9_]+)['"`]""")
odd = []
with open(os.path.join(out, 'tables.tsv'), 'w', encoding='utf-8') as w:
    w.write('DB\tテーブル\t作成したマイグレーション\t備考\n')
    for d, files in sorted(dirs.items()):
        db = os.path.basename(os.path.dirname(d)); live = {}
        for f in files:
            src = open(os.path.join(d, f), encoding='utf-8').read()
            # down（取り消し）側は最終形に効かないので見ない
            m = re.search(r'exports\.down|export\s+(?:async\s+)?(?:function|const)\s+down', src)
            up = src[:m.start()] if m else src
            calls = len(re.findall(r'\.(?:createTable|createTableIfNotExists|dropTable|dropTableIfExists|renameTable)\(', up))
            hits = list(ev.finditer(up))
            if calls != len(hits): odd.append(f'{db}/{f}: 呼び出し{calls}件のうち{len(hits)}件だけ読めた（名前が変数等）')
            if re.search(r'create\s+(?:or\s+replace\s+)?(?:view|trigger|procedure|function)\b', up, re.I): odd.append(f'{db}/{f}: DBオブジェクトの作成あり')
            for h in hits:
                op, name, old, new = h.groups()
                if old: live[new] = (live.pop(old, (f, ''))[0], f'{old}から改名({f})')
                elif op.startswith('create'): live[name] = (f, '')
                else: live.pop(name, None)
        for t, (f, n) in sorted(live.items()): w.write(f'{db}\t{t}\t{f}\t{n}\n')
        print(f'{db}: マイグレーション{len(files)}本、テーブル{len(live)}')
with open(os.path.join(out, 'tables_unparsed.txt'), 'w', encoding='utf-8') as w: w.write('\n'.join(odd) + ('\n' if odd else ''))
print(f'機械的に読めず目視が要るマイグレーション: {len(odd)}')
P
rm -f "$OUT/.f"; echo "出力: $OUT"
