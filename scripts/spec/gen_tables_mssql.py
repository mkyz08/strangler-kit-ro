#!/usr/bin/env python3
"""SQL Serverの現行DBのカタログ（scripts/spec/mssql_catalog.sql の出力のJSON）から、テーブル定義書・DBオブジェクト仕様書の骨格と、
ストアドプロシージャの一覧を生成する（SKILL spec-db ステップ2a。DDLの書き写しをサブエージェントにさせないため）。

使い方:
  python3 -I scripts/spec/gen_tables_mssql.py <catalog.json> <docsのディレクトリ> [--ddl <DDLのSQLファイル>] [--detail-lines 50]
      [--side <接頭辞>:<その側の名前>:<それ以外の側の名前>] [--force] [名前…]
- docs/tables/<テーブル物理名>_<論理名>.md（論理名は docs/テーブル一覧.md から。ファイル名を見て何の表か分かるように）: §1の論理名・種類・利用単位（docs/テーブル一覧.md から）、§2の列（型・NULL・PK・FK・既定値・
  IDENTITY・計算列・照合順序）、§3の制約・索引、§4のFKによるリレーション、§5のトリガーと、このテーブルに書き込むプログラム。
- docs/db_objects/<名前>[_<日本語名>].md（日本語名は docs/_work/db_object_names.tsv〈名前<TAB>日本語名〉にあれば付ける）: トリガー・関数・ビューの全件と、--detail-lines 行を超えるストアドプロシージャ。§2のインターフェース
  （引数・ビューの列・トリガーの契機）と§3の参照・更新するテーブルを機械的に書く。処理内容はサブエージェントが書く。
- docs/db_objects/ストアドプロシージャ一覧.md: 全ストアドプロシージャの一覧（引数・行数・読み書きするテーブル・トランザクション・
  動的SQL・定義箇所）。個別の仕様書を作らないプロシージャは、この一覧が仕様の索引になる（詳細は使う単位の仕様化で補う）。
- --side: プロシージャの名前の接頭辞で呼び出し側を分ける命名規則がある場合に、一覧に「側」の列を出す
  （例: Kartrisは `--side _:管理側:公開側`）。指定しなければ「側」の列を出さない。
- --rename: 文書は作らず、論理名・日本語名の対応に合わせて既にある文書のファイル名を変え、docs/以下の参照を置き換える
  （DBオブジェクトの日本語名は、仕様書を書いたサブエージェントの完了報告からオーケストレーターが tsv に書く）。
- 既にある文書は上書きしない（--force で上書き）。サブエージェントが書いた部分を消さないため。ストアドプロシージャ一覧.md は毎回作り直す。
- 書き込むテーブルの判定はSQL文の正規表現（INSERT・UPDATE・DELETE・MERGEの対象。別名は同じ文のFROMから解決）による推定。
  動的SQLの中は判定できない。読むテーブルは sys.sql_expression_dependencies による。"""
import json, os, re, sys, datetime

args = sys.argv[1:]
if len(args) < 2: raise SystemExit(__doc__)
CAT, DOCS = args[0], args[1]
opt = lambda k, d=None: args[args.index(k) + 1] if k in args else d
FORCE = "--force" in args
RENAME = "--rename" in args
DDL = opt("--ddl")
DETAIL = int(opt("--detail-lines", "50"))
SIDE = opt("--side")
skip = {opt("--ddl"), opt("--detail-lines"), SIDE}
ONLY = {a for a in args[2:] if not a.startswith("--") and a not in skip}
TODAY = datetime.date.today().isoformat()

d = json.load(open(CAT, encoding="utf-8"))
info = json.loads(d["info"]) if isinstance(d["info"], str) else d["info"]
tables = {t["table"]: t for t in d["tables"]}
fks = d.get("fks") or []
mods = d["modules"]
esc = lambda s: ("" if s is None else str(s)).replace("|", "\\|").replace("\r", " ").replace("\n", " ").strip()
SRC = f"現行DB `{info['db']}` のカタログ（`scripts/spec/mssql_catalog.sql`、{info['taken'][:10]}取得。照合順序 `{info['collation']}`）"


def read_text(path):
    b = open(path, "rb").read()
    if b.startswith(b"\xef\xbb\xbf"): return b[3:].decode("utf-8")
    if b.startswith((b"\xff\xfe", b"\xfe\xff")): return b.decode("utf-16")
    try: return b.decode("utf-8")
    except UnicodeDecodeError: return b.decode("cp1252")


# DDLファイルの定義箇所（CREATE文の行）
ddl_line = {}
if DDL:
    for no, line in enumerate(read_text(DDL).splitlines(), 1):
        m = re.match(r"\s*CREATE\s+(?:OR\s+ALTER\s+)?(TABLE|PROCEDURE|PROC|FUNCTION|VIEW|TRIGGER)\s+(?:\[?dbo\]?\.)?\[?([\w]+)\]?", line, re.I)
        if m: ddl_line.setdefault(m.group(2), no)
ddl_name = os.path.relpath(DDL) if DDL else ""
where = lambda n: f"`{ddl_name}:{ddl_line[n]}`" if n in ddl_line else "（DDLファイルに無い）"

# テーブル一覧（論理名・種類・使用単位）
inv = {}
p = os.path.join(DOCS, "テーブル一覧.md")
if os.path.exists(p):
    for line in open(p, encoding="utf-8"):
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) >= 8 and c[0].startswith("`") and c[0].strip("`") in tables:
            inv[c[0].strip("`")] = c


def safe(s):
    s = re.sub(r"（[^）]*）|\([^)]*\)", "", s or "").strip()
    return re.sub(r'[\\/:*?"<>|`\s]+', "", s)


objname = {}
p2 = os.path.join(DOCS, "_work", "db_object_names.tsv")
if os.path.exists(p2):
    for line in open(p2, encoding="utf-8"):
        c = line.rstrip("\n").split("\t")
        if len(c) >= 2 and c[1].strip(): objname[c[0].strip()] = safe(c[1])


def tfile(t):
    j = safe(inv[t][1]) if t in inv else ""
    return f"{t}_{j}.md" if j else f"{t}.md"


def ofile(n):
    return f"{n}_{objname[n]}.md" if n in objname else f"{n}.md"


def typ(c):
    t, n = c["type"], c.get("max_length")
    if t in ("nvarchar", "nchar"): return f"{t}({'max' if n == -1 else n // 2})"
    if t in ("varchar", "char", "varbinary", "binary"): return f"{t}({'max' if n == -1 else n})"
    if t in ("decimal", "numeric"): return f"{t}({c.get('precision')},{c.get('scale')})"
    if t in ("datetime2", "time", "datetimeoffset") and c.get("scale") is not None: return f"{t}({c['scale']})"
    return t


def strip_comments(s):
    s = re.sub(r"/\*.*?\*/", " ", s, flags=re.S)
    return re.sub(r"--[^\n]*", " ", s)


def writes(defn):
    """書き込むテーブルと操作（I/U/D）。別名は FROM/JOIN 句から解決する。"""
    s = strip_comments(defn)
    alias = {}
    for t in tables:
        for m in re.finditer(r"\[?\b" + t + r"\]?\s+(?:AS\s+)?\[?(\w+)\]?", s, re.I):
            a = m.group(1)
            if a.upper() not in ("SET", "WHERE", "ON", "INNER", "LEFT", "RIGHT", "JOIN", "WITH", "VALUES", "SELECT", "AS",
                                 "OUTPUT", "FROM", "ORDER", "GROUP", "UNION", "WHEN", "AND", "OR", "END", "INTO", "DEFAULT"):
                alias.setdefault(a.lower(), t)
    out = {}
    pat = r"\b(INSERT\s+(?:INTO\s+)?|UPDATE\s+(?:TOP\s*\([^)]*\)\s*)?|DELETE\s+(?:TOP\s*\([^)]*\)\s*)?(?:FROM\s+)?|MERGE\s+(?:INTO\s+)?)(?:\[?dbo\]?\.)?\[?(#?\w+)\]?"
    for m in re.finditer(pat, s, re.I):
        op = m.group(1).strip().split()[0].upper()[0]
        n = m.group(2)
        if n.upper() in ("FROM", "SET", "INTO"): continue
        t = n if n in tables else alias.get(n.lower())
        if t: out.setdefault(t, set()).add({"I": "C", "U": "U", "D": "D", "M": "U"}[op])
    return out


TX = lambda s: bool(re.search(r"\bBEGIN\s+TRAN", strip_comments(s), re.I))
DYN = lambda s: bool(re.search(r"\bEXEC(?:UTE)?\s*\(|sp_executesql", strip_comments(s), re.I))
lines = lambda s: s.count("\n") + 1
KIND = {"SQL_STORED_PROCEDURE": "ストアドプロシージャ", "SQL_SCALAR_FUNCTION": "関数（スカラー）",
        "SQL_TABLE_VALUED_FUNCTION": "関数（表）", "SQL_INLINE_TABLE_VALUED_FUNCTION": "関数（インライン表）",
        "VIEW": "ビュー", "SQL_TRIGGER": "トリガー"}
for m in mods:
    m["w"] = writes(m["definition"] or "")
    m["refs_t"] = sorted({r["name"] for r in (m.get("refs") or []) if r["name"] in tables})
    m["refs_o"] = sorted({r["name"] for r in (m.get("refs") or []) if r["name"] not in tables})
    m["n"] = lines(m["definition"] or "")
detail = lambda m: m["kind"] != "SQL_STORED_PROCEDURE" or m["n"] > DETAIL

REV = """## 改訂履歴

本書の変更の記録。「訂正」はテスト・レビューで見つかった記述の誤りを直したもの（現行システムは変わっていない）、
「改訂」は改修で現行システムの挙動が変わったのに合わせて直したもの。どちらも本文の該当箇所に
「（訂正 YYYY-MM-DD: TC-…で判明。旧: …）」「（改訂 YYYY-MM-DD: <変更ID>。旧: …）」と注記する
（改修の進め方は`docs/rules/modification_with_speckit.md`）。

| 日付 | 種類（初版/訂正/改訂） | 変更ID（改訂の場合。Spec Kitの`specs/NNN-<変更名>/`等） | 内容（章・項目） | 関連するテストケース | 記入者 |
|---|---|---|---|---|---|
| {d} | 初版 | | 骨格を`scripts/spec/gen_tables_mssql.py`で生成 | | オーケストレーター |
"""


def gen_table(t):
    T = tables[t]
    cols = T.get("columns") or []
    idx = T.get("indexes") or []
    pk = next((i for i in idx if i.get("pk")), None)
    pkcols = (pk.get("cols") or "").split(",") if pk else []
    fk_out = [f for f in fks if f["from"] == t]
    fk_in = [f for f in fks if f["to"] == t]
    colfk = {}
    for f in fk_out:
        for a, b in zip(f["from_cols"].split(","), f["to_cols"].split(",")):
            colfk[a] = f"`{f['to']}.{b}`"
    iv = inv.get(t, [])
    L = [f"# テーブル定義書: {t}（{iv[1] if iv else '<論理名>'}）", "",
         "- 作成: SKILL `spec-db`（骨格: `scripts/spec/gen_tables_mssql.py`、読み取りの部分: `legacy-analyzer`）",
         f"- 作成日: {TODAY}",
         f"- 定義元: {SRC}。DDL: {where(t)}", "",
         "現行DBのテーブルの定義と使われ方を記述する。定義の正本は現行のDDL（または現行DB）であり、本書はその読み取りと、",
         "アプリ・DB内ロジックからの使われ方を加えたもの。DDLが無く、SQL・エンティティから推定した項目は「推定」と明記する。",
         "§2の型・NULL・PK・FK・デフォルト、§3、§4のFKの行、§5のトリガーと書き込むプログラムの一覧は、カタログから機械的に生成した。", "",
         "## 1. 概要", "",
         "- 論理名・用途（業務上何を表すか）:",
         f"- 種類（業務/マスタ/履歴・ログ/システム）: {iv[2] if iv else ''}",
         f"- 主な利用単位（参照/更新。`docs/テーブル一覧.md`と同じ内容）: 参照 {iv[4] if iv and iv[4] else '（未記入）'}／更新 {iv[5] if iv and iv[5] else '（未記入）'}",
         f"- 件数の目安（分かれば）: テスト環境のDB（初期データ＋サンプルデータ）で{T.get('row_count') or 0}件（{info['taken'][:10]}）", "",
         "## 2. 列定義", "",
         "| No | 列物理名 | 論理名 | 型（現行の型のまま。長さ・精度・単位（BYTE/CHAR）を含む） | NULL | PK | FK（参照先） | デフォルト | コード種別（`docs/コード値一覧.md`） | 値の設定元（画面の入力/計算/採番/トリガー/バッチ） | 説明 |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for c in cols:
        note = []
        if c.get("ident"): note.append("IDENTITY（DBが採番）")
        if c.get("computed"): note.append(f"計算列 `{esc(c.get('computed_def'))}`")
        if c.get("collation") and c["collation"] != info["collation"]: note.append(f"照合順序 `{c['collation']}`")
        setby = "採番（IDENTITY）" if c.get("ident") else ("計算列" if c.get("computed") else "")
        L.append(f"| {c['no']} | `{c['name']}` | | `{typ(c)}` | {'可' if c['nullable'] else '不可'} | {'○' if c['name'] in pkcols else ''} | "
                 f"{colfk.get(c['name'], '')} | {('`' + esc(c['default_def']) + '`') if c.get('default_def') else ''} | | {setby} | {'。'.join(note)} |")
    L += ["", "## 3. 制約・インデックス", "", "| 名前 | 種類（PK/UNIQUE/FK/CHECK/INDEX） | 対象列 | 内容（参照先・条件・ON DELETE等） |", "|---|---|---|---|"]
    for i in idx:
        k = "PK" if i.get("pk") else ("UNIQUE" if i.get("uniq_con") or i.get("uniq") else "INDEX")
        det = [i["kind"].lower()]
        if i.get("include"): det.append(f"INCLUDE `{i['include']}`")
        if i.get("filter"): det.append(f"条件 `{esc(i['filter'])}`")
        L.append(f"| `{i['name']}` | {k} | `{i.get('cols') or ''}` | {'。'.join(det)} |")
    for f in fk_out:
        st = "（無効）" if f.get("disabled") else ("（未検証 NOCHECK）" if f.get("not_trusted") else "")
        L.append(f"| `{f['name']}` | FK | `{f['from_cols']}` | `{f['to']}.{f['to_cols'].replace(',', '・')}`。ON DELETE {f['on_delete']}・ON UPDATE {f['on_update']}{st} |")
    for c in T.get("checks") or []:
        L.append(f"| `{c['name']}` | CHECK | `{c.get('col') or '（表）'}` | `{esc(c['definition'])}`{'（無効）' if c.get('disabled') else ''} |")
    for c in cols:
        if c.get("default_name"):
            L.append(f"| `{c['default_name']}` | DEFAULT | `{c['name']}` | `{esc(c['default_def'])}` |")
    L += ["", "## 4. リレーション", "", "| 関連テーブル | 関係（1対多等） | 結合条件 | 備考（FK制約の有無。制約が無くアプリで結合しているだけの場合はその旨） |", "|---|---|---|---|"]
    for f in fk_out:
        L.append(f"| `{f['to']}` | 多対1（このテーブルが参照する側） | `{t}.{f['from_cols']}` = `{f['to']}.{f['to_cols']}` | FK制約あり（`{f['name']}`） |")
    for f in fk_in:
        L.append(f"| `{f['from']}` | 1対多（このテーブルが参照される側） | `{f['from']}.{f['from_cols']}` = `{t}.{f['to_cols']}` | FK制約あり（`{f['name']}`） |")
    if not fk_out and not fk_in:
        L.append("| （FK制約なし） | | | FK制約の無い結合は`legacy-analyzer`が追記する |")
    L += ["", "## 5. DB内ロジック", "", "このテーブルに設定されたトリガー、このテーブルを更新するストアドプロシージャ・DBジョブ。詳細は`docs/db_objects/`の",
          "各文書を参照する。", "", "| 種類 | 名前 | 処理内容の要約 | 詳細 |", "|---|---|---|---|"]
    for tr in T.get("triggers") or []:
        L.append(f"| トリガー（{'INSTEAD OF' if tr.get('instead_of') else 'AFTER'} {tr.get('events') or ''}{'。無効' if tr.get('disabled') else ''}） | `{tr['name']}` | | `docs/db_objects/{ofile(tr['name'])}` |")
    wr = [m for m in mods if t in m["w"] and m["kind"] != "SQL_TRIGGER"]
    for m in sorted(wr, key=lambda m: m["name"]):
        if detail(m):
            L.append(f"| {KIND.get(m['kind'], m['kind'])}（{'・'.join(sorted(m['w'][t]))}） | `{m['name']}` | | `docs/db_objects/{ofile(m['name'])}` |")
    small = sorted(m["name"] for m in wr if not detail(m))
    if small:
        L.append(f"| ストアドプロシージャ（{DETAIL}行以下。{len(small)}本） | " + "・".join(f"`{n}`" for n in small) +
                 " | （一覧のみ） | `docs/db_objects/ストアドプロシージャ一覧.md` |")
    L += ["", "- 書き込むプログラムの判定はSQL文の正規表現による推定（C=INSERT、U=UPDATE・MERGE、D=DELETE）。動的SQLの中は判定できない。", "",
          "## 6. データの特徴・注意点", "", "- 論理削除の列と扱い、履歴の持ち方（世代管理）:",
          "- 列の使われ方がDDLの定義と食い違うもの（文字型に数値・日付を入れている、使われていない列、用途が途中で変わった列）:",
          "- 現行DB固有の挙動への依存（ルールID。例: `ORA-01`空文字=NULL、`ORA-10`DATE型の時刻部分）:", "",
          "## 7. 未確定事項", "", "- [ ]", "", REV.format(d=TODAY)]
    return "\n".join(L)


def gen_obj(m):
    k = KIND.get(m["kind"], m["kind"])
    L = [f"# DBオブジェクト仕様書: {m['name']}（{k}）", "",
         "- 作成: SKILL `spec-db`（骨格: `scripts/spec/gen_tables_mssql.py`、処理内容: `legacy-analyzer`）",
         f"- 作成日: {TODAY}", f"- 種類: {k}",
         f"- 定義元: {SRC}。DDL: {where(m['name'])}。{m['n']}行", "",
         "アプリのソースには現れない隠れ仕様になりやすい（`docs/rules/db/common.md` DB-09）。処理内容を、テストで確かめられる程度に",
         "具体的に書く。§2と§3の「参照・更新するテーブル」はカタログから機械的に生成した。", "",
         "## 1. 概要", "", "- 目的:", "- 呼び出し元・起動の契機（どの単位から呼ばれるか、どのテーブルの操作で動くか、DBジョブの実行時刻）:"]
    if m["kind"] == "SQL_TRIGGER":
        T = tables.get(m["parent"], {})
        tr = next((x for x in T.get("triggers") or [] if x["name"] == m["name"]), {})
        L[-1] += f" テーブル`{m['parent']}`の{'INSTEAD OF' if tr.get('instead_of') else 'AFTER'} {tr.get('events') or ''}（文単位。SQL Serverのトリガーは行単位にならない）"
    L += ["", "## 2. インターフェース", "", "- 引数・戻り値（プロシージャ・関数）、列（ビュー）、対象テーブルとタイミング（トリガー: BEFORE/AFTER、INSERT/UPDATE/DELETE、行/文）:", "",
          "| 名前 | 型 | 入出力 | 説明 |", "|---|---|---|---|"]
    for p in m.get("params") or []:
        if not p["name"]:
            L.append(f"| （戻り値） | `{typ(p)}` | 戻り値 | |"); continue
        L.append(f"| `{p['name']}` | `{typ(p)}` | {'出力' if p.get('output') else '入力'}{'（既定値あり）' if p.get('has_default') else ''} | |")
    for c in m.get("columns") or []:
        L.append(f"| `{c['name']}` | `{typ(c)}` | 列（NULL{'可' if c['nullable'] else '不可'}） | |")
    if not (m.get("params") or m.get("columns")):
        L.append("| （なし） | | | |")
    w = m["w"]
    L += ["", "## 3. 処理内容", "", "| No | 処理（条件 → 結果） | 定義箇所（ファイル:行） |", "|---|---|---|", "| | | |", "",
          "- 参照・更新するテーブル: 参照 " + ("・".join(f"`{x}`" for x in m["refs_t"]) or "なし") +
          "／更新 " + ("・".join(f"`{x}`（{''.join(sorted(v))}）" for x, v in sorted(w.items())) or "なし") +
          ("／呼び出す関数・プロシージャ・ビュー " + "・".join(f"`{x}`" for x in m["refs_o"]) if m["refs_o"] else "") +
          "（機械的な判定。更新はSQL文の正規表現、参照は`sys.sql_expression_dependencies`による）",
          f"- トランザクション: {'あり（BEGIN TRAN）' if TX(m['definition']) else 'なし（呼び出し側のトランザクションに従う）'}。動的SQL: {'あり' if DYN(m['definition']) else 'なし'}",
          "- 例外・エラー時の挙動（エラーコード・メッセージ、ロールバックの範囲）:",
          "- 現行DB固有の構文・挙動への依存（ルールID）:", "",
          "## 4. 特記事項・現行のバグ", "", "## 5. 未確定事項", "", "- [ ]", "", REV.format(d=TODAY)]
    return "\n".join(L)


def save(path, text):
    if os.path.exists(path) and not FORCE: return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write(text + ("" if text.endswith("\n") else "\n"))
    return True


ALLNAMES = set(tables) | {m["name"] for m in mods}


def owner(f):
    """文書のファイル名から、その物理名（最長一致）。名前に「_」を含むので、日本語名の付いたファイル名から一意に戻すため。"""
    best = None
    for n in ALLNAMES:
        if (f == n + ".md" or f.startswith(n + "_")) and (best is None or len(n) > len(best)): best = n
    return best


def existing(dirn, name):
    """名前（物理名）の文書が既にあればそのファイル名（日本語名の有無を問わない）。"""
    d0 = os.path.join(DOCS, dirn)
    if not os.path.isdir(d0): return None
    return next((f for f in sorted(os.listdir(d0)) if f.endswith(".md") and owner(f) == name), None)


if RENAME:
    moves = []
    for dirn, names, fn in (("tables", tables, tfile), ("db_objects", [m["name"] for m in mods], ofile)):
        for n in names:
            cur, new = existing(dirn, n), fn(n)
            if cur and cur != new:
                os.rename(os.path.join(DOCS, dirn, cur), os.path.join(DOCS, dirn, new)); moves.append((f"{dirn}/{cur}", f"{dirn}/{new}"))
    for root, _, fs in os.walk(DOCS):
        for f in fs:
            if not f.endswith(".md"): continue
            q = os.path.join(root, f); s = open(q, encoding="utf-8").read(); o = s
            for a, b in moves: s = s.replace(a, b)
            if s != o: open(q, "w", encoding="utf-8").write(s)
    print(f"改名 {len(moves)}件")
    raise SystemExit(0)

nt = no = 0
for t in sorted(tables):
    if ONLY and t not in ONLY: continue
    if existing("tables", t) and not FORCE: continue
    nt += save(os.path.join(DOCS, "tables", tfile(t)), gen_table(t))
for m in mods:
    if ONLY and m["name"] not in ONLY: continue
    if not detail(m) or (existing("db_objects", m["name"]) and not FORCE): continue
    no += save(os.path.join(DOCS, "db_objects", ofile(m["name"])), gen_obj(m))

# プロシージャの一覧（毎回作り直す）
procs = sorted((m for m in mods if m["kind"] == "SQL_STORED_PROCEDURE"), key=lambda m: m["name"])
C = ["# ストアドプロシージャ一覧", "",
     "- 作成: SKILL `spec-db`（`scripts/spec/gen_tables_mssql.py`で生成。手で編集しない。再生成で上書きされる）",
     f"- 定義元: {SRC}", "",
     f"全{len(procs)}本。{DETAIL}行を超えるもの（{sum(1 for m in procs if detail(m))}本）は個別の仕様書（`docs/db_objects/<名前>_<日本語名>.md`）がある。",
     f"{DETAIL}行以下のものは本表が仕様の索引で、処理内容は使う単位の仕様化（リクエスト仕様書）で必要に応じて書く（spec-dbの範囲の決定）。",
     *([f"名前が`{SIDE.split(':')[0]}`で始まるものは{SIDE.split(':')[1]}、それ以外は{SIDE.split(':')[2]}から呼ばれる（命名規則による推定。呼び出し元は各単位の仕様化で確かめる）。"] if SIDE else []),
     "書き込むテーブルはSQL文の正規表現による推定（C=INSERT、U=UPDATE・MERGE、D=DELETE）、読むテーブル・呼び出すものは",
     "`sys.sql_expression_dependencies`による。動的SQLの中は判定できない。", "",
     "| 名前 |" + (" 側 |" if SIDE else "") + " 行数 | 引数 | 書き込むテーブル | 読むテーブル | 呼び出す関数等 | トランザクション | 動的SQL | 仕様書 | 定義箇所 |",
     "|---|" + ("---|" if SIDE else "") + "---|---|---|---|---|---|---|---|---|"]
side = lambda n: (f" {SIDE.split(':')[1] if n.startswith(SIDE.split(':')[0]) else SIDE.split(':')[2]} |" if SIDE else "")
for m in procs:
    ps = "、".join(f"`{p['name']}`{'（出力）' if p.get('output') else ''}" for p in (m.get("params") or []) if p["name"]) or "なし"
    wr = "・".join(f"`{x}`（{''.join(sorted(v))}）" for x, v in sorted(m["w"].items())) or ""
    rd = "・".join(f"`{x}`" for x in m["refs_t"] if x not in m["w"])
    ot = "・".join(f"`{x}`" for x in m["refs_o"])
    C.append(f"| `{m['name']}` |{side(m['name'])} {m['n']} | {ps} | {wr} | {rd} | {ot} | "
             f"{'あり' if TX(m['definition']) else ''} | {'あり' if DYN(m['definition']) else ''} | "
             f"{('`docs/db_objects/' + ofile(m['name']) + '`') if detail(m) else '（一覧のみ）'} | {where(m['name'])} |")
os.makedirs(os.path.join(DOCS, "db_objects"), exist_ok=True)
open(os.path.join(DOCS, "db_objects", "ストアドプロシージャ一覧.md"), "w", encoding="utf-8").write("\n".join(C) + "\n")
print(f"テーブル定義書 {nt}件、DBオブジェクト仕様書 {no}件を生成（既存はスキップ）。プロシージャ一覧 {len(procs)}本")
