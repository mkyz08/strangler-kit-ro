#!/usr/bin/env bash
# C# / VB.NET / ASP.NET（.NET Framework）の現行システムから、規模と仕様単位の候補を機械的に数え上げる。
# 観点の詳細は docs/rules/inventory/dotnet_framework.md を参照。
#
# 使い方: scripts/inventory/dotnet.sh <legacyのルート> [出力ディレクトリ]
#   出力ディレクトリを指定すると、候補の一覧（ファイルパス）を種類ごとのファイルに書き出す。
#   指定しない場合は件数のサマリのみを表示する。
#
# 出力は「候補」であり確定した一覧ではない。kickoff-specが候補を確認し、仕様単位一覧
# （docs/仕様単位一覧.md）の件数と突き合わせて網羅性を確認する。
# GNU find/grepを前提とする（Linux/WSL/Git Bash）。
set -u

if [ $# -lt 1 ] || [ ! -d "$1" ]; then
  echo "使い方: $0 <legacyのルート> [出力ディレクトリ]" >&2
  exit 2
fi
root="$1"
out="${2:-}"
[ -n "$out" ] && mkdir -p "$out"

# 外部ライブラリ・ビルド成果物・自動生成コードを除外して列挙する
src_files() { # $@: -iname パターン（find の式）
  find "$root" \( -type d \( -iname bin -o -iname obj -o -iname packages -o -iname node_modules \
       -o -name .git -o -name .vs -o -iname 'Service References' -o -iname 'Connected Services' \) -prune \) \
       -o -type f \( "$@" \) ! -iname '*.designer.cs' ! -iname '*.designer.vb' ! -iname 'Reference.cs' ! -iname 'Reference.vb' \
       ! -iname 'AssemblyInfo.vb' ! -iname '*.min.js' ! -path '*/My Project/*' -print
}

save() { # $1: ファイル名, stdin: 一覧
  if [ -n "$out" ]; then sort > "$out/$1"; else cat > /dev/null; fi
}

count_lines() { # stdin: ファイル一覧 → 合計行数
  local total=0 n
  while IFS= read -r f; do n=$(wc -l < "$f"); total=$((total + n)); done
  echo "$total"
}

grep_files() { # $1: 正規表現, 残り: find の式 → 該当ファイル一覧
  local re="$1"; shift
  src_files "$@" | while IFS= read -r f; do grep -qE "$re" "$f" 2>/dev/null && echo "$f"; done
}

section() { echo; echo "## $1"; }
item() { printf -- "- %s: %s\n" "$1" "$2"; }

echo "# 棚卸しサマリ（.NET Framework）: $root"

section "1. 規模"
for ext in cs vb aspx ascx master cshtml vbhtml; do
  list="$(src_files -iname "*.$ext")"
  if [ -n "$list" ]; then
    item ".$ext" "$(echo "$list" | wc -l)ファイル / $(echo "$list" | count_lines)行"
    echo "$list" | save "files_$ext.txt"
  fi
done
item "除外した自動生成" "*.designer.cs/.vb, Reference.cs/.vb, My Project/, AssemblyInfo.vb, bin/obj/packages 等"

section "プロジェクト（.csproj / .vbproj）"
src_files -iname '*.csproj' -o -iname '*.vbproj' | sort | while IFS= read -r p; do
  type="$(grep -oE '<OutputType>[^<]+' "$p" | head -1 | sed 's/<OutputType>//')"
  dir="$(dirname "$p")"
  web=""; [ -f "$dir/Web.config" ] || [ -f "$dir/web.config" ] && web=" (Web)"
  refs="$(grep -c '<ProjectReference' "$p")"
  opts=""
  case "$p" in *.vbproj|*.VBPROJ)
    for o in OptionStrict OptionExplicit OptionCompare OptionInfer; do
      v="$(grep -oE "<$o>[^<]+" "$p" | head -1 | sed "s/<$o>//")"; opts="$opts $o=${v:-既定}"
    done; opts=",$opts";;
  esac
  echo "- ${p#$root/}: ${type:-不明}${web}, ProjectReference ${refs}件${opts}"
done
# Webサイトプロジェクト（プロジェクトファイルが無い）: App_Code を持つフォルダ
ws="$(find "$root" -type d -iname App_Code -not -path '*/bin/*' 2>/dev/null)"
item "Webサイトプロジェクトの候補（App_Codeを持つフォルダ）" "$( [ -n "$ws" ] && echo "$ws" | wc -l || echo 0)"
echo "$ws" | grep -v '^$' | save "web_site_projects.txt"
vbopt="$(src_files -iname '*.vb' | xargs grep -liE '^[[:space:]]*Option[[:space:]]+(Strict|Compare|Explicit|Infer)[[:space:]]' 2>/dev/null)"
item "先頭にOption文があるVB.NETファイル（プロジェクトの既定を上書き）" "$( [ -n "$vbopt" ] && echo "$vbopt" | wc -l || echo 0)"
echo "$vbopt" | grep -v '^$' | save "vb_option_files.txt"
item "Option Compare Text のVB.NETファイル" "$(src_files -iname '*.vb' | xargs grep -liE '^[[:space:]]*Option[[:space:]]+Compare[[:space:]]+Text' 2>/dev/null | wc -l)"
item "On Error を使うVB.NETファイル" "$(src_files -iname '*.vb' | xargs grep -liE '^[[:space:]]*On[[:space:]]+Error[[:space:]]+(Resume|GoTo)' 2>/dev/null | wc -l)"

section "2. 画面の候補"
# 画面は <%@ Page ディレクティブを持つ .aspx に限る（拡張子だけ .aspx の静的ファイル（XML等）を除く）
aspx_all="$(src_files -iname '*.aspx')"
aspx="$(echo "$aspx_all" | grep -v '^$' | while IFS= read -r f; do grep -qiE '<%@[[:space:]]*Page\b' "$f" 2>/dev/null && echo "$f"; done)"
aspx_other="$(echo "$aspx_all" | grep -v '^$' | while IFS= read -r f; do grep -qiE '<%@[[:space:]]*Page\b' "$f" 2>/dev/null || echo "$f"; done)"
item "WebForms .aspx（@ Pageあり）" "$( [ -n "$aspx" ] && echo "$aspx" | wc -l || echo 0)"
item ".aspxだが@ Pageが無いファイル（画面ではない。中身を確認する）" "$( [ -n "$aspx_other" ] && echo "$aspx_other" | wc -l || echo 0)"
echo "$aspx" | grep -v '^$' | save "screens_aspx.txt"
echo "$aspx_other" | grep -v '^$' | save "screens_aspx_not_page.txt"
# クラス名が Controller で終わり基底クラスを持つもの（基底が AdminControllerBase 等でも拾う）。抽象クラスは除く
ctrl="$( { src_files -iname '*.cs' | while IFS= read -r f; do
  grep -E 'class[[:space:]]+[A-Za-z_][A-Za-z0-9_]*Controller[[:space:]]*(<[^>]*>)?[[:space:]]*:' "$f" 2>/dev/null | grep -vq 'abstract' && echo "$f"
done; src_files -iname '*.vb' | while IFS= read -r f; do
  grep -iE '^[[:space:]]*(Public[[:space:]]+)?(Partial[[:space:]]+)?Class[[:space:]]+[A-Za-z_][A-Za-z0-9_]*Controller\b' "$f" 2>/dev/null | grep -viq 'MustInherit' \
    && grep -iqE '^[[:space:]]*Inherits[[:space:]]+[A-Za-z0-9_.]*Controller' "$f" && echo "$f"
done; } )"
item "MVC / Web API Controller" "$( [ -n "$ctrl" ] && echo "$ctrl" | wc -l || echo 0)ファイル"
actions=0
if [ -n "$ctrl" ]; then
  actions=$(echo "$ctrl" | while IFS= read -r f; do grep -ciE 'public[[:space:]]+(async[[:space:]]+)?(virtual[[:space:]]+|Overridable[[:space:]]+)?((Task<)?(ActionResult|ViewResult|JsonResult|FileResult|FileContentResult|PartialViewResult|RedirectToRouteResult|ContentResult)|Function[[:space:]].*As[[:space:]]+(Task\(Of[[:space:]]+)?(ActionResult|ViewResult|JsonResult|FileResult|FileContentResult|PartialViewResult|RedirectToRouteResult|ContentResult))' "$f"; done | awk '{s+=$1} END {print s+0}')
fi
item "MVC アクションメソッド" "$actions"
echo "$ctrl" | grep -v '^$' | save "screens_mvc_controllers.txt"
item "部品（.ascx / .master）" "$(src_files -iname '*.ascx' -o -iname '*.master' | wc -l)"

section "3. バッチの候補"
src_files -iname '*.csproj' -o -iname '*.vbproj' | while IFS= read -r p; do
  grep -qE '<OutputType>(Exe|WinExe)<' "$p" && echo "$p"
done | tee >(save "batch_exe_projects.txt") | wc -l | xargs -I{} printf -- "- Exe/WinExe プロジェクト: %s\n" {}
svc="$(grep_files '(:|Inherits)[[:space:]]*(System\.ServiceProcess\.)?ServiceBase\b' -iname '*.cs' -o -iname '*.vb')"
vbmain="$(grep_files '^[[:space:]]*(Public[[:space:]]+)?(Shared[[:space:]]+)?Sub[[:space:]]+Main[[:space:]]*\(' -iname '*.vb')"
item "VB.NETの Sub Main（コンソールアプリ・バッチの入口）" "$( [ -n "$vbmain" ] && echo "$vbmain" | wc -l || echo 0)"
echo "$vbmain" | grep -v '^$' | save "batch_vb_sub_main.txt"
item "Windowsサービス（ServiceBase）" "$( [ -n "$svc" ] && echo "$svc" | wc -l || echo 0)"
echo "$svc" | grep -v '^$' | save "batch_windows_services.txt"
sched="$(grep_files 'class[[:space:]]+[A-Za-z0-9_]+[[:space:]]*:[[:space:]]*(I?Async)?(ITask|Task|IScheduledTask|ScheduledTask|TaskBase|IJob)\b|\bIJob\b|Hangfire|RecurringJob|System\.Timers\.Timer|System\.Threading\.Timer|new[[:space:]]+Timer[[:space:]]*\(|New[[:space:]]+(System\.Timers\.)?Timer[[:space:]]*\(' -iname '*.cs' -o -iname '*.vb')"
item "ジョブ・定期タスク（Quartz.NET/Hangfire/独自のITask等/Timer）" "$( [ -n "$sched" ] && echo "$sched" | wc -l || echo 0)ファイル"
echo "$sched" | grep -v '^$' | save "batch_jobs_timers.txt"
# ソリューションの外のスクリプトがDBに接続・更新していることがある（タスクスケジューラ等で起動される）
scripts_db="$(grep_files 'ADODB\.|Provider=|Data Source=|Initial Catalog=|sqlcmd|osql|Invoke-Sqlcmd|SqlConnection|UPDATE[[:space:]]+[A-Za-z_\[]|INSERT[[:space:]]+INTO' -iname '*.vbs' -o -iname '*.ps1' -o -iname '*.bat' -o -iname '*.cmd' -o -iname '*.js' -path '*[Ss]cript*')"
item "DBに接続するスクリプト（.vbs/.ps1/.bat/.cmd。外部から起動されるバッチの候補）" "$( [ -n "$scripts_db" ] && echo "$scripts_db" | wc -l || echo 0)"
echo "$scripts_db" | grep -v '^$' | save "batch_scripts_db.txt"

section "4. 帳票の候補"
item "帳票定義（.rpt / .rdlc）" "$(src_files -iname '*.rpt' -o -iname '*.rdlc' | tee >(save "report_definitions.txt") | wc -l)"
item "Excelテンプレート（.xlsx / .xls / .xlsm）" "$(src_files -iname '*.xlsx' -o -iname '*.xls' -o -iname '*.xlsm' | tee >(save "report_excel_templates.txt") | wc -l)"
libs="$(src_files -iname 'packages.config' -o -iname '*.csproj' -o -iname '*.vbproj' | xargs grep -ohiE 'iTextSharp|itext7|PdfSharp|MigraDoc|CrystalDecisions|Microsoft\.ReportViewer|ActiveReports|NPOI|ClosedXML|EPPlus|Microsoft\.Office\.Interop\.Excel|CsvHelper' 2>/dev/null | sort -fu | paste -sd, -)"
item "帳票系ライブラリ" "${libs:-なし}"
dl="$(grep_files 'Content-Disposition|text/csv|application/pdf|application/vnd\.(ms-excel|openxmlformats)|\bFileResult\b|FileStreamResult|FileContentResult|return[[:space:]]+File[[:space:]]*\(|MimeTypes\.|TransmitFile|BinaryWrite' -iname '*.cs' -o -iname '*.vb')"
item "ダウンロード出力をしているファイル" "$( [ -n "$dl" ] && echo "$dl" | wc -l || echo 0)"
echo "$dl" | grep -v '^$' | save "report_download_points.txt"

section "5. 外部連携の候補"
item "公開サービス（.svc / .asmx）" "$(src_files -iname '*.svc' -o -iname '*.asmx' | tee >(save "if_exposed_services.txt") | wc -l)"
item "ジェネリックハンドラー（.ashx）" "$(src_files -iname '*.ashx' | tee >(save "if_handlers.txt") | wc -l)"
refs="$(find "$root" -type d \( -iname 'Service References' -o -iname 'Connected Services' \) 2>/dev/null)"
item "サービス参照（Service References）" "$( [ -n "$refs" ] && echo "$refs" | wc -l || echo 0)"
net="$(grep_files '\b(HttpClient|WebClient|HttpWebRequest|FtpWebRequest|SmtpClient|SftpClient)\b' -iname '*.cs' -o -iname '*.vb')"
item "HTTP/FTP/メール送信をしているファイル" "$( [ -n "$net" ] && echo "$net" | wc -l || echo 0)"
echo "$net" | grep -v '^$' | save "if_network_clients.txt"
# 文字列リテラル・属性値の先頭がUNCパス: @"\\server\ / "\\\\server\\ / ="\\server\
unc="$(grep_files '(@"|=")\\\\[A-Za-z0-9][A-Za-z0-9._-]*\\|"\\\\\\\\[A-Za-z0-9][A-Za-z0-9._-]*\\\\' -iname '*.cs' -o -iname '*.config')"
# VB.NETの文字列は \ をエスケープしないので "\\server\ がそのまま書かれる
unc="$(printf '%s\n%s' "$unc" "$(grep_files '"\\\\[A-Za-z0-9][A-Za-z0-9._-]*\\' -iname '*.vb')" | grep -v '^$')"
item "UNCパス（共有フォルダ）を含むファイル" "$( [ -n "$unc" ] && echo "$unc" | wc -l || echo 0)"
echo "$unc" | grep -v '^$' | save "if_unc_paths.txt"

section "6. DBアクセス"
prov="$(src_files -iname '*.config' | xargs grep -ohiE 'providerName="[^"]+"' 2>/dev/null | sort -fu | paste -sd, -)"
item "接続文字列のプロバイダ" "${prov:-不明}"
item "接続文字列の数（.config）" "$(src_files -iname '*.config' | xargs grep -ohiE '<add[^>]+connectionString=' 2>/dev/null | wc -l)"
other="$(grep_files '(Data Source|Initial Catalog|User ID|Uid)[[:space:]]*=' -iname '*.txt' -o -iname '*.json' -o -iname '*.ini' -o -iname '*.xml')"
item "接続文字列らしき記述がある.config以外のファイル（独自の設定ファイル）" "$( [ -n "$other" ] && echo "$other" | wc -l || echo 0)"
echo "$other" | grep -v '^$' | save "db_other_connection_files.txt"
item "ストアドプロシージャ呼び出し（CommandType.StoredProcedure）" "$(src_files -iname '*.cs' -o -iname '*.vb' | xargs grep -oh 'CommandType\.StoredProcedure' 2>/dev/null | wc -l)箇所"
item "型付きDataSet（.xsd）" "$(src_files -iname '*.xsd' | wc -l)"
item "Entity Framework（.edmx / DbContext）" "$(src_files -iname '*.edmx' | wc -l) / $(grep_files '(:|Inherits)[[:space:]]*DbContext\b' -iname '*.cs' -o -iname '*.vb' | wc -l)"
sqlf="$(grep_files '"[[:space:]]*(SELECT|INSERT[[:space:]]+INTO|UPDATE[[:space:]]+[A-Za-z_]+[[:space:]]+SET|DELETE[[:space:]]+FROM|MERGE[[:space:]]+INTO)\b' -iname '*.cs' -o -iname '*.vb')"
sqlds="$(grep_files 'SelectCommand=|InsertCommand=|UpdateCommand=|DeleteCommand=' -iname '*.aspx' -o -iname '*.ascx')"
item ".aspx/.ascxにSQLを持つ SqlDataSource" "$( [ -n "$sqlds" ] && echo "$sqlds" | wc -l || echo 0)ファイル"
echo "$sqlds" | grep -v '^$' | save "db_sqldatasource_pages.txt"
item "SQL文字列を含むファイル" "$( [ -n "$sqlf" ] && echo "$sqlf" | wc -l || echo 0)"
echo "$sqlf" | grep -v '^$' | save "db_sql_files.txt"
item "DDLらしきファイル（CREATE TABLEを含む .sql）" "$(src_files -iname '*.sql' | while IFS= read -r f; do grep -qi 'create[[:space:]]\+table' "$f" && echo "$f"; done | tee >(save "db_ddl_files.txt") | wc -l)"

section "7. 文字コード"
# UTF-8でないソース（Shift_JIS・Windows-1252等）は、Grep・Readで行の内容や行番号を確かめにくく、仕様書に引用すると文字化けする
nonutf8="$(src_files -iname '*.cs' -o -iname '*.vb' -o -iname '*.aspx' -o -iname '*.ascx' -o -iname '*.master' -o -iname '*.asax' -o -iname '*.config' -o -iname '*.sql' -o -iname '*.js' -o -iname '*.resx' | while IFS= read -r f; do iconv -f UTF-8 -t UTF-8 "$f" > /dev/null 2>&1 || { printf '%s\t%s\n' "$f" "$(file -b --mime-encoding "$f" 2>/dev/null)"; }; done)"
item "UTF-8でないソース（ファイルと推定の文字コード）" "$( [ -n "$nonutf8" ] && echo "$nonutf8" | wc -l || echo 0)"
echo "$nonutf8" | grep -v '^$' | save "source_non_utf8.txt"

echo
echo "※ 件数は候補。ジョブスケジューラの定義・外部連携の取り決め等ソースから分からない事項は"
echo "  docs/rules/inventory/dotnet_framework.md §7 に従いユーザーに確認すること。"
[ -n "$out" ] && echo "※ 候補の一覧: $out/"
exit 0
