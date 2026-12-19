#!/usr/bin/env python3
"""SQL Serverの現行DBのカタログ（scripts/spec/mssql_catalog.sql の出力のJSON）から、テーブル定義書・DBオブジェクト仕様書の骨格と、
ストアドプロシージャの一覧を生成する（SKILL spec-db ステップ2a。DDLの書き写しをサブエージェントにさせないため）。

使い方:
  python3 -I scripts/spec/gen_tables_mssql.py <catalog.json> <docsのディレクトリ> [--ddl <DDLのSQLファイル>] [--detail-lines 50]
      [--side <接頭辞>:<その側の名前>:<それ以外の側の名前>] [--src <現行ソースのルート>] [--force] [名前…]
- docs/tables/<テーブル物理名>_<論理名>.md（論理名は docs/テーブル一覧.md から。ファイル名を見て何の表か分かるように）: §1の論理名・種類・利用単位（docs/テーブル一覧.md から）、§2の列（型・NULL・PK・FK・既定値・
  IDENTITY・計算列・照合順序）、§3の制約・索引、§4のFKによるリレーション、§5のトリガーと、このテーブルに書き込むプログラム。
- docs/db_objects/<名前>[_<日本語名>].md（日本語名は docs/_work/db_object_names.tsv〈名前<TAB>日本語名〉にあれば付ける）: トリガー・関数・ビューの全件と、--detail-lines 行を超えるストアドプロシージャ。§2のインターフェース
  （引数・ビューの列・トリガーの契機）と§3の参照・更新するテーブルを機械的に書く。処理内容はサブエージェントが書く。
- docs/db_objects/ストアドプロシージャ一覧.md: 全ストアドプロシージャの一覧（引数・行数・読み書きするテーブル・トランザクション・
  動的SQL・定義箇所）。個別の仕様書を作らないプロシージャは、この一覧が仕様の索引になる（詳細は使う単位の仕様化で補う）。
- --side: プロシージャの名前の接頭辞で呼び出し側を分ける命名規則がある場合に、一覧に「側」の列を出す
  （例: 管理側の名前が`_`で始まるなら `--side _:管理側:公開側`）。指定しなければ「側」の列を出さない。
- --rename: 文書は作らず、論理名・日本語名の対応に合わせて既にある文書のファイル名を変え、docs/以下の参照を置き換える
  （DBオブジェクトの日本語名は、仕様書を書いたサブエージェントの完了報告からオーケストレーターが tsv に書く）。
  最後に docs/以下（*.md）に旧名が残っていないかを検索し、残りの件数と場所を出す（ディレクトリ付きでない参照は置き換えないため）。
- --src: 現行ソース（`*.vb`・`*.cs`・`*.vbs`・`*.aspx`・`*.ascx`）のルート（例: `--src legacy/<システム名>`）。指定すると、(1) 文字列に埋め込まれた
  `UPDATE/INSERT INTO/DELETE FROM tblXxx` をテーブル定義書の§5に「アプリのソース」として行番号つきで出し、(2) DBオブジェクト仕様書の
  呼び出し元（逆引き）にソースの該当行を加える。指定が無ければ行わない（呼び出し元はDB内だけ）。
- 機械的な注記（SQL文の解析による候補。業務上の意味は`legacy-analyzer`が確かめる）: §3 索引名と中身の列の食い違い、§4 プロシージャの
  `JOIN … ON a.X = b.Y` のうちFK制約の無い結合・種別の列で参照先が変わる列（`<接頭辞>ParentID`／`<接頭辞>ParentType`）、§5 トリガー・EXEC先を1段たどった間接の書き込み・
  動的SQL、トリガーが `SELECT @x = … FROM INSERTED/DELETED` で1行だけ読む注意、§6 書き込むプロシージャの引数が列より狭いもの。
- 既にある文書は上書きしない（--force で上書き）。サブエージェントが書いた部分を消さないため。ストアドプロシージャ一覧.md は毎回作り直す。
- 書き込むテーブルの判定はSQL文の正規表現（INSERT・UPDATE・DELETE・MERGEの対象。別名は同じ文のFROMから解決）による推定。
  動的SQLの中は判定できない（動的SQLのプロシージャは「動的SQL（対象は人が確かめる）」と必ず出す）。読むテーブルは sys.sql_expression_dependencies による。"""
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
SRCROOT = opt("--src")
skip = {opt("--ddl"), opt("--detail-lines"), SIDE, SRCROOT}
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
        if not m:
            # `IF OBJECT_ID(…) IS NULL EXEC('CREATE PROCEDURE … AS …')` のあとの `ALTER PROCEDURE` が本体の定義（CREATEが先に無い場合だけ）
            m = re.match(r"\s*ALTER\s+(PROCEDURE|PROC|FUNCTION|VIEW|TRIGGER)\s+(?:\[?dbo\]?\.)?\[?([\w]+)\]?", line, re.I)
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


ALIAS_NG = {"SET", "WHERE", "ON", "INNER", "LEFT", "RIGHT", "JOIN", "WITH", "VALUES", "SELECT", "AS", "OUTPUT", "FROM", "ORDER",
            "GROUP", "UNION", "WHEN", "AND", "OR", "END", "INTO", "DEFAULT", "IS", "IN", "NOT", "NULL", "THEN", "ELSE", "BEGIN",
            "FULL", "CROSS", "OUTER", "HAVING", "OPTION", "COLLATE", "FOR", "EXISTS", "TOP", "IF", "RETURN", "DECLARE", "INSERT",
            "UPDATE", "DELETE", "EXEC", "EXECUTE", "GO", "PRINT", "COMMIT", "ROLLBACK", "WHILE", "ELSE", "BETWEEN", "LIKE"}
INS_DEL = ("INSERTED", "DELETED")  # トリガーの擬似テーブル


def alias_map(s, strict=False):
    """別名 → テーブル（`tblX [AS] 別名` の形から）。strict のとき、同じ別名が複数のテーブルを指す（文ごとに別名を使い回している）ものは除く。"""
    am, low = {}, s.lower()
    for t in tables:
        if t.lower() not in low: continue
        for m in re.finditer(r"\[?\b" + t + r"\]?\s+(?:AS\s+)?\[?(\w+)\]?", s, re.I):
            a = m.group(1)
            if a.upper() not in ALIAS_NG: am.setdefault(a.lower(), []).append(t)
    if strict: return {a: v[0] for a, v in am.items() if len(set(v)) == 1}
    return {a: v[0] for a, v in am.items()}


def writes(defn):
    """書き込むテーブルと操作（I/U/D）。別名は FROM/JOIN 句から解決する。
    拾う形: INSERT [INTO] t [(列)] VALUES／SELECT（位置指定・INTO省略を含む）、UPDATE [TOP(n)] t|別名 SET、
    DELETE [TOP(n)] [FROM] t|別名 [FROM … JOIN …]、MERGE [INTO] t、TRUNCATE TABLE t。"""
    s = strip_comments(defn)
    alias = alias_map(s)
    out = {}
    pat = (r"\b(INSERT\s+(?:INTO\s+)?|UPDATE\s+(?:TOP\s*\([^)]*\)\s*)?|DELETE\s+(?:TOP\s*\([^)]*\)\s*)?(?:FROM\s+)?|MERGE\s+(?:INTO\s+)?|TRUNCATE\s+TABLE\s+)"
           r"(?:\[?dbo\]?\.)?\[?(#?\w+)\]?")
    for m in re.finditer(pat, s, re.I):
        op = m.group(1).strip().split()[0].upper()[0]
        n = m.group(2)
        if n.upper() in ("FROM", "SET", "INTO"): continue
        t = n if n in tables else alias.get(n.lower())
        if t: out.setdefault(t, set()).add({"I": "C", "U": "U", "D": "D", "M": "U", "T": "D"}[op])
    return out


def split_top(x):
    """括弧・引用符の外のカンマで分ける。"""
    out, d, q, cur = [], 0, False, ""
    for ch in x:
        if ch == "'": q = not q
        if not q:
            if ch == "(": d += 1
            elif ch == ")": d -= 1
            elif ch == "," and d == 0: out.append(cur); cur = ""; continue
        cur += ch
    out.append(cur)
    return out


def paren_body(s, i):
    """s[i]=='(' の中身と閉じ括弧の次の位置。"""
    d, q = 0, False
    for k in range(i, len(s)):
        ch = s[k]
        if ch == "'": q = not q
        if q: continue
        if ch == "(": d += 1
        elif ch == ")":
            d -= 1
            if d == 0: return s[i + 1:k], k + 1
    return s[i + 1:], len(s)


INTS = {"tinyint", "smallint", "int", "bigint"}
CHARS = {"varchar", "nvarchar", "char", "nchar"}
chars_of = lambda c: None if c.get("max_length") == -1 else (c["max_length"] // 2 if c["type"].startswith("n") else c["max_length"])


def narrower(p, c):
    """引数 p が列 c より狭い（値が切れる・範囲外になる）か。"""
    if p["type"] in INTS and c["type"] in INTS: return p["max_length"] < c["max_length"]
    if p["type"] in CHARS and c["type"] in CHARS:
        pl, cl = chars_of(p), chars_of(c)
        return pl is not None and cl is not None and pl < cl  # 列がmax（長さの上限なし）のものは、引数が有限でも拾わない（ノイズが多い）
    if p["type"] in ("decimal", "numeric") and c["type"] in ("decimal", "numeric"):
        return (p["precision"] - p["scale"] < c["precision"] - c["scale"]) or p["scale"] < c["scale"]
    return False


def narrow_params(m):
    """書き込む文（INSERT t (列) VALUES (@引数…)・UPDATE t SET 列 = @引数）のうち、引数の型・長さが列より狭いもの。
    [(テーブル, 列, 引数, 引数の型, 列の型)]。引数をそのまま列に入れる形だけを見る（式を介するものは拾わない）。"""
    s = strip_comments(m["definition"] or "")
    params = {p["name"].lower(): p for p in (m.get("params") or []) if p["name"]}
    alias = alias_map(s)
    pairs = []
    for mm in re.finditer(r"\bINSERT\s+(?:INTO\s+)?(?:\[?dbo\]?\.)?\[?(\w+)\]?\s*\(", s, re.I):
        t = mm.group(1)
        if t not in tables: continue
        cols, e = paren_body(s, mm.end() - 1)
        v = re.match(r"\s*VALUES\s*\(", s[e:], re.I)
        if not v: continue
        vals, _ = paren_body(s, e + v.end() - 1)
        cl, vl = split_top(cols), split_top(vals)
        if len(cl) != len(vl): continue
        pairs += [(t, c.strip(" []\r\n\t"), x.strip()) for c, x in zip(cl, vl)]
    for mm in re.finditer(r"\bUPDATE\s+(?:TOP\s*\([^)]*\)\s*)?(?:\[?dbo\]?\.)?\[?(\w+)\]?\s+SET\s+", s, re.I):
        t = mm.group(1) if mm.group(1) in tables else alias.get(mm.group(1).lower())
        if not t: continue
        rest, d, k = s[mm.end():], 0, 0
        while k < len(rest):
            if rest[k] == "(": d += 1
            elif rest[k] == ")": d -= 1
            elif d == 0 and re.match(r"(?:WHERE|FROM)\b", rest[k:], re.I) and (k == 0 or not rest[k - 1].isalnum()): break
            k += 1
        for part in split_top(rest[:k]):
            a = re.match(r"\s*\[?(\w+)\]?\s*=\s*(@\w+)\s*$", part)
            if a: pairs.append((t, a.group(1), a.group(2)))
    out = []
    for t, c, x in pairs:
        p = params.get(x.lower()) if re.fullmatch(r"@\w+", x) else None
        col = next((cc for cc in tables[t].get("columns") or [] if cc["name"].lower() == c.lower()), None)
        if p and col and narrower(p, col) and (t, col["name"], p["name"]) not in [(o[0], o[1], o[2]) for o in out]:
            out.append((t, col["name"], p["name"], typ(p), typ(col)))
    return out


def single_row_read(defn):
    """`SELECT @x = … FROM INSERTED/DELETED`（複数行の更新で最後の1行しか読まない）があるか。"""
    s = strip_comments(defn)
    for mm in re.finditer(r"\bSELECT\s+@\w+\s*=", s, re.I):
        seg = s[mm.end():mm.end() + 600]
        e = re.search(r";|\b(?:INSERT|UPDATE|DELETE|DECLARE|IF|SET|BEGIN|END|RETURN|PRINT|EXEC|EXECUTE)\b", seg, re.I)
        seg = seg[:e.start()] if e else seg
        if re.search(r"\bFROM\s+(?:INSERTED|DELETED)\b|\bJOIN\s+(?:INSERTED|DELETED)\b", seg, re.I): return True
    return False


def joins(defn):
    """`JOIN … ON a.X = b.Y` の結合条件。[((テーブルa, 列), (テーブルb, 列))]（別名はテーブルに解決できたものだけ）。"""
    s = strip_comments(defn)
    alias = alias_map(s, strict=True)
    res = set()
    for mm in re.finditer(r"\bON\b(.+?)(?=\b(?:INNER|LEFT|RIGHT|FULL|CROSS|OUTER|JOIN|WHERE|GROUP|ORDER|UNION|HAVING)\b|;|$)", s, re.I | re.S):
        for x in re.finditer(r"\[?(\w+)\]?\s*\.\s*\[?(\w+)\]?\s*=\s*\[?(\w+)\]?\s*\.\s*\[?(\w+)\]?", mm.group(1)):
            q = []
            for qual, col in ((x.group(1), x.group(2)), (x.group(3), x.group(4))):
                t = qual if qual in tables else alias.get(qual.lower())
                c = next((cc["name"] for cc in tables[t].get("columns") or [] if cc["name"].lower() == col.lower()), None) if t else None
                q.append((t, c) if c else None)
            if q[0] and q[1] and q[0] != q[1]: res.add(tuple(sorted(q)))
    return res


TX = lambda s: bool(re.search(r"\bBEGIN\s+TRAN", strip_comments(s), re.I))
DYN = lambda s: bool(re.search(r"\bEXEC(?:UTE)?\s*\(|sp_executesql", strip_comments(s), re.I))
lines = lambda s: s.count("\n") + 1
KIND = {"SQL_STORED_PROCEDURE": "ストアドプロシージャ", "SQL_SCALAR_FUNCTION": "関数（スカラー）",
        "SQL_TABLE_VALUED_FUNCTION": "関数（表）", "SQL_INLINE_TABLE_VALUED_FUNCTION": "関数（インライン表）",
        "VIEW": "ビュー", "SQL_TRIGGER": "トリガー"}
modbyname = {m["name"]: m for m in mods}
for m in mods:
    df = m["definition"] or ""
    m["w"] = writes(df)
    m["refs_t"] = sorted({r["name"] for r in (m.get("refs") or []) if r["name"] in tables})
    # 擬似テーブル INSERTED・DELETED は呼び出す先ではない
    m["refs_o"] = sorted({r["name"] for r in (m.get("refs") or []) if r["name"] not in tables and r["name"].upper() not in INS_DEL})
    m["n"] = lines(df)
    m["dyn"] = DYN(df)
    m["tokens"] = set(re.findall(r"\w+", strip_comments(df)))
    # EXECで呼ぶ先（sys.sql_expression_dependenciesに出ないことがあるので文面からも拾う）
    ex = {x.group(1) for x in re.finditer(r"\bEXEC(?:UTE)?\s+(?:@\w+\s*=\s*)?(?:\[?dbo\]?\.)?\[?(\w+)\]?", strip_comments(df), re.I)}
    m["calls"] = sorted(((set(m["refs_o"]) | ex) & set(modbyname)) - {m["name"]})
    m["single"] = m["kind"] == "SQL_TRIGGER" and single_row_read(df)
# 間接の書き込み: 呼ぶプロシージャが書くテーブルを1段だけたどる
for m in mods:
    wi = {}
    for c in m["calls"]:
        cm = modbyname[c]
        if cm["kind"] != "SQL_STORED_PROCEDURE": continue
        for t, ops in cm["w"].items():
            new = ops - m["w"].get(t, set())
            if new: wi.setdefault(t, {}).setdefault(c, set()).update(new)
    m["wi"] = wi
detail = lambda m: m["kind"] != "SQL_STORED_PROCEDURE" or m["n"] > DETAIL

# 呼び出し元（逆引き）。DB内は名前の一致（`[dbo].[fnX]` の角括弧付き・EXECも含む。コメントは除く）
callers = {}
for m in mods:
    for n in m["tokens"] & set(modbyname):
        if n != m["name"]: callers.setdefault(n, []).append(m)

# 現行ソースの走査（--src）。(a) 文字列に埋め込まれた UPDATE/INSERT INTO/DELETE FROM tbl… (b) DBオブジェクト名の出現
src_w, src_refs = {}, {}
SRC_EXT = (".vb", ".cs", ".vbs", ".aspx", ".ascx")
if SRCROOT:
    names_all = set(modbyname) | set(tables)
    wpat = re.compile(r"\b(UPDATE|INSERT\s+INTO|DELETE\s+FROM|DELETE|INSERT)\s+(?:\[?dbo\]?\.)?\[?(\w+)\]?", re.I)
    for root, dirs, fs in os.walk(SRCROOT):
        dirs[:] = sorted(x for x in dirs if x not in (".git", "graphify-out", "node_modules", "bin", "obj"))
        for f in sorted(fs):
            if not f.lower().endswith(SRC_EXT): continue
            q = os.path.join(root, f)
            try: txt = read_text(q)
            except Exception: continue
            rel = os.path.relpath(q)
            for no, line in enumerate(txt.splitlines(), 1):
                st = line.strip()
                if st.startswith(("'", "//", "REM ", "rem ")): continue  # VB・C#の行コメント
                for tok in set(re.findall(r"\w+", line)):
                    if tok in names_all: src_refs.setdefault(tok, []).append((rel, no))
                for mm in wpat.finditer(line):
                    n = mm.group(2)
                    if n in tables:
                        op = {"U": "U", "I": "C", "D": "D"}[mm.group(1).upper()[0]]
                        src_w.setdefault(n, []).append((rel, no, op))

REV = """## 改訂履歴

本書の変更の記録。「訂正」はテスト・レビューで見つかった記述の誤りを直したもの（現行システムは変わっていない）、
「改訂」は改修で現行システムの挙動が変わったのに合わせて直したもの。どちらも本文の該当箇所に
「（訂正 YYYY-MM-DD: TC-…で判明。旧: …）」「〔改修NNN〕」（NNN は下の表の変更IDの番号。日付と変更の名前は表で引く。改訂の旧い記述は本文に残さない。その変更の`spec.md`の「変更前」とgitに残る）と注記する
（改修の進め方は`docs/rules/modification_with_speckit.md`）。

| 日付 | 種類（初版/訂正/改訂） | 変更ID（改訂の場合。Spec Kitの`specs/NNN-<変更名>/`等） | 内容（章・項目） | 関連するテストケース | 記入者 |
|---|---|---|---|---|---|
| {d} | 初版 | | 骨格を`scripts/spec/gen_tables_mssql.py`で生成 | | オーケストレーター |
"""


ALLCOLS = {c["name"] for T in tables.values() for c in T.get("columns") or []}
FKPAIRS = {tuple(sorted([(f["from"], a), (f["to"], b)])) for f in fks for a, b in zip(f["from_cols"].split(","), f["to_cols"].split(","))}
JOINS = {}  # ((テーブル,列),(テーブル,列)) → 使うモジュール
for m in mods:
    for k in joins(m["definition"] or ""):
        if k not in FKPAIRS: JOINS.setdefault(k, []).append(m["name"])
NARROW = {}  # テーブル → [(プロシージャ, 列, 引数, 引数の型, 列の型)]
for m in mods:
    if m["kind"] in ("SQL_STORED_PROCEDURE", "SQL_TRIGGER"):
        for (tb, col, par, pt, ct) in narrow_params(m): NARROW.setdefault(tb, []).append((m["name"], col, par, pt, ct))
mlink = lambda m: ("`docs/db_objects/" + ofile(m["name"]) + "`") if detail(m) else "`docs/db_objects/ストアドプロシージャ一覧.md`"
opstr = lambda ops: "・".join(sorted(ops))


def index_note(t, i):
    """索引名が示す列（名前そのものが別の列名と同じ）と、中身の列が食い違うときの注記。"""
    if i.get("pk"): return ""
    cols = [c.replace(" DESC", "") for c in (i.get("cols") or "").split(",")]
    cand = re.sub(r"^(?:IX|UQ|UX|IDX|NCI|CI)_", "", i["name"], flags=re.I)
    cand = cand[len(t) + 1:] if cand.startswith(t + "_") else cand
    if cand in ALLCOLS and cand not in cols:
        return f"（注記: 名前は列 `{cand}` を示すが、中身は `{'・'.join(cols)}`。名前と中身が食い違う）"
    return ""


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
        if index_note(t, i): det.append(index_note(t, i))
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
    # FK制約の無い結合の候補（プロシージャ・ビュー等の JOIN … ON a.X = b.Y から）
    nofk = 0
    for k, users in sorted(JOINS.items()):
        for a, b in (k, k[::-1]):
            if a[0] != t: continue
            if k[0][0] == k[1][0] and a is not k[0]: continue
            ex = "・".join(f"`{u}`" for u in users[:4]) + (f" ほか{len(users) - 4}件" if len(users) > 4 else "")
            L.append(f"| `{b[0]}` | （不明。候補） | `{t}.{a[1]}` = `{b[0]}.{b[1]}` | 候補（FK制約なし。機械的に抽出）: {ex} が結合している。業務上の関係は`legacy-analyzer`が確かめる |")
            nofk += 1
    # 種別の列で参照先が変わる列（<接頭辞>ParentID と <接頭辞>ParentType の組み）
    names = {c["name"] for c in cols}
    for c in cols:
        if c["name"].endswith("ParentID") and c["name"][:-2] + "Type" in names and c["name"] not in colfk:
            ty = c["name"][:-2] + "Type"
            L.append(f"| （種別の列で変わる） | 多態の参照（候補） | `{t}.{c['name']}` = <`{ty}` の値が示すテーブルの主キー> | 候補（FKの無い多態の参照。機械的に抽出）: `{ty}` の値で参照先が変わるため、FK制約を張れない。`{ty}` の値と参照先の対応は`legacy-analyzer`が確かめる |")
            nofk += 1
    if not fk_out and not fk_in and not nofk:
        L.append("| （FK制約なし） | | | FK制約の無い結合は`legacy-analyzer`が追記する |")
    L += ["", "## 5. DB内ロジック", "", "このテーブルに設定されたトリガー、このテーブルを更新するストアドプロシージャ・DBジョブ。詳細は`docs/db_objects/`の",
          "各文書を参照する。", "", "| 種類 | 名前 | 処理内容の要約 | 詳細 |", "|---|---|---|---|"]
    own_tr = {tr["name"] for tr in T.get("triggers") or []}
    for tr in T.get("triggers") or []:
        tm = modbyname.get(tr["name"], {})
        note = "機械的な注記: INSERTED／DELETED を `SELECT @x = …` で1行だけ読む（複数行の更新では最後の1行しか見ない）。" if tm.get("single") else ""
        wt = "。このトリガーが書き込む: " + "・".join(f"`{x}`（{opstr(v)}）" for x, v in sorted(tm.get("w", {}).items())) if tm.get("w") else ""
        L.append(f"| トリガー（{'INSTEAD OF' if tr.get('instead_of') else 'AFTER'} {tr.get('events') or ''}{'。無効' if tr.get('disabled') else ''}） | `{tr['name']}` | {note}{wt.lstrip('。')} | `docs/db_objects/{ofile(tr['name'])}` |")
    wr = [m for m in mods if t in m["w"] and m["kind"] != "SQL_TRIGGER"]
    for m in sorted(wr, key=lambda m: m["name"]):
        if detail(m):
            L.append(f"| {KIND.get(m['kind'], m['kind'])}（{opstr(m['w'][t])}） | `{m['name']}` | | `docs/db_objects/{ofile(m['name'])}` |")
    small = sorted(m["name"] for m in wr if not detail(m))
    if small:
        L.append(f"| ストアドプロシージャ（{DETAIL}行以下。{len(small)}本） | " + "・".join(f"`{n}`" for n in small) +
                 " | （一覧のみ） | `docs/db_objects/ストアドプロシージャ一覧.md` |")
    # 他のテーブルのトリガーが書き込むもの（トリガー本体の INSERT・UPDATE・DELETE）
    for m in sorted((m for m in mods if m["kind"] == "SQL_TRIGGER" and t in m["w"] and m["name"] not in own_tr), key=lambda m: m["name"]):
        L.append(f"| トリガー（`{m['parent']}` の変更で動く。{opstr(m['w'][t])}） | `{m['name']}` | | `docs/db_objects/{ofile(m['name'])}` |")
    # EXECで呼ぶ先が書き込むもの（1段だけたどる）
    ind = sorted((m for m in mods if t in m["wi"] and m["kind"] in ("SQL_STORED_PROCEDURE", "SQL_TRIGGER")), key=lambda m: m["name"])
    ind_small = [m for m in ind if not detail(m)]
    for m in ind:
        if detail(m):
            via = "・".join(f"`{c}`" for c in sorted(m["wi"][t]))
            L.append(f"| {KIND.get(m['kind'], m['kind'])}{('（`' + m['parent'] + '` の変更で動く）') if m['kind'] == 'SQL_TRIGGER' else ''}（間接 {opstr(set().union(*m['wi'][t].values()))}。EXEC先 {via} が書く） | `{m['name']}` | | `docs/db_objects/{ofile(m['name'])}` |")
    if ind_small:
        L.append(f"| ストアドプロシージャ（間接。{DETAIL}行以下。{len(ind_small)}本） | " +
                 "・".join(f"`{m['name']}`（EXEC先 " + "・".join(sorted(m["wi"][t])) + "）" for m in ind_small) + " | （一覧のみ） | `docs/db_objects/ストアドプロシージャ一覧.md` |")
    # 動的SQL（対象は機械では判定できない）。本文にテーブル名が文字列として出てくるものを挙げる
    dyn_all = sorted(m["name"] for m in mods if m["dyn"] and m["kind"] in ("SQL_STORED_PROCEDURE", "SQL_TRIGGER"))
    for m in sorted((m for m in mods if m["dyn"] and t in m["tokens"] and t not in m["w"] and t not in m["wi"]
                     and m["kind"] in ("SQL_STORED_PROCEDURE", "SQL_TRIGGER")), key=lambda m: m["name"]):
        L.append(f"| 動的SQL（対象は人が確かめる）。本文に `{t}` が出てくる（読むだけの可能性もある） | `{m['name']}` | | {mlink(m)} |")
    # 現行ソースの文字列に埋め込まれたSQL（--src。行番号つき）
    for rel, no, op in src_w.get(t, []):
        L.append(f"| アプリのソース（文字列に埋め込まれたSQL。{op}） | `{rel}:{no}` | | |")
    L += ["", "- 書き込むプログラムの判定はSQL文の正規表現による推定（C=INSERT、U=UPDATE・MERGE、D=DELETE・TRUNCATE）。動的SQLの中は判定できない。"
          "「間接」はEXECで呼ぶプロシージャが書くもの（1段だけたどる）。", ]
    if dyn_all:
        L.append(f"- 動的SQLを使うプロシージャ（{len(dyn_all)}本）は、書き込む対象を機械では判定できない（対象は人が確かめる）: " + "・".join(f"`{n}`" for n in dyn_all) + "。")
    if SRCROOT:
        L.append(f"- アプリのソースの行は `--src {SRCROOT}` の `*.vb`・`*.cs`・`*.vbs`・`*.aspx`・`*.ascx` の文字列に埋め込まれた `UPDATE/INSERT INTO/DELETE FROM` を探したもの（行コメントは除く。複数行に分けた文字列は拾えない）。")
    else:
        L.append("- アプリのソースの文字列に埋め込まれたSQLは、`--src` を指定しなかったため調べていない。")
    L += ["", "## 6. データの特徴・注意点", "", "- 論理削除の列と扱い、履歴の持ち方（世代管理）:",
          "- 列の使われ方がDDLの定義と食い違うもの（文字型に数値・日付を入れている、使われていない列、用途が途中で変わった列）:",
          "- 現行DB固有の挙動への依存（ルールID。例: `ORA-01`空文字=NULL、`ORA-10`DATE型の時刻部分）:"]
    nw = NARROW.get(t, [])
    if nw:
        L += ["- 書き込むプログラムの引数が列より狭いもの（機械的に抽出。引数の型・長さで値が切れる、または範囲外でエラーになる。`docs/rules/db/sqlserver.md`）:"]
        for (pr, col, par, pt, ct) in sorted(set(nw)):
            L.append(f"  - `{pr}` の `{par}`（`{pt}`）→ 列 `{col}`（`{ct}`）")
    L += ["", "## 7. 未確定事項", "", "- [ ]", "", REV.format(d=TODAY)]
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
    if m["kind"] != "SQL_TRIGGER":
        cm_ = sorted(callers.get(m["name"], []), key=lambda x: x["name"])
        sr = src_refs.get(m["name"], [])
        L.append("- 呼び出し元（機械的な逆引き。名前の一致による。コメントは除く。動的SQLの文字列・設定やテーブルの値の中のSQLは拾えない）:")
        if cm_:
            L.append(f"  - DB内（{len(cm_)}件）:")
            L += [f"    - `{x['name']}`（{KIND.get(x['kind'], x['kind'])}）" for x in cm_]
        else:
            L.append("  - DB内: なし")
        if SRCROOT:
            if sr:
                L.append(f"  - アプリのソース（{len(sr)}件。識別子・文字列としての一致）:")
                L += [f"    - `{a}:{b}`" for a, b in sr[:30]]
                if len(sr) > 30: L.append(f"    - ほか{len(sr) - 30}件")
            else:
                L.append("  - アプリのソース: なし（`--src` の `*.vb`・`*.cs`・`*.vbs`・`*.aspx`・`*.ascx` に名前が出てこない。未使用の疑い）")
        else:
            L.append("  - アプリのソース: 調べていない（`--src` を指定しなかった）")
    if m["kind"] == "SQL_TRIGGER":
        T = tables.get(m["parent"], {})
        tr = next((x for x in T.get("triggers") or [] if x["name"] == m["name"]), {})
        L[-1] += f" テーブル`{m['parent']}`の{'INSTEAD OF' if tr.get('instead_of') else 'AFTER'} {tr.get('events') or ''}（文単位。SQL Serverのトリガーは行単位にならない）"
        if m["single"]:
            L.append("- **機械的な注記**: INSERTED／DELETED を `SELECT @x = …` で1行だけ読む文がある。複数行を一度に更新・削除すると、"
                     "読むのは最後の1行（SQL Serverは並びを保証しない）だけになり、他の行が処理から漏れる可能性がある。実際に漏れるかは処理内容で確かめる（`docs/rules/db/sqlserver.md`）。")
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
    ent = lambda xs: [f"  - {x}" for x in xs] or ["  - なし"]
    L += ["", "## 3. 処理内容", "", "| No | 処理（条件 → 結果） | 定義箇所（ファイル:行） |", "|---|---|---|", "| | | |", ""]
    if m["dyn"]:
        L += ["- **動的SQLのため、読み書きは機械では判定できない（対象は人が確かめる）。** 以下は動的でない文だけからの判定。"]
    L += ["- 参照するテーブル（機械的な判定。`sys.sql_expression_dependencies`による）:"] + ent(f"`{x}`" for x in m["refs_t"])
    L += ["- 更新するテーブル（機械的な判定。SQL文の正規表現による。C=INSERT、U=UPDATE、D=DELETE）:"] + ent(f"`{x}`（{opstr(v)}）" for x, v in sorted(w.items()))
    L += ["- 更新するテーブル（間接。呼ぶプロシージャが書くもの。1段だけたどる）:"] + ent(
        f"`{x}`（{opstr(set().union(*via.values()))}。経由: " + "・".join(f"`{c}`" for c in sorted(via)) + "）" for x, via in sorted(m["wi"].items()))
    L += ["- 呼び出す関数・プロシージャ・ビュー（`INSERTED`・`DELETED`は除く）:"] + ent(f"`{x}`" for x in sorted(set(m["refs_o"]) | set(m["calls"])))
    nwm = narrow_params(m)
    if nwm:
        L += ["- 引数が列より狭いもの（機械的に抽出。値が切れる、または範囲外でエラーになる）:"] + ent(
            f"`{par}`（`{pt}`）→ `{tb}.{col}`（`{ct}`）" for (tb, col, par, pt, ct) in nwm)
    L += [f"- トランザクション: {'あり（BEGIN TRAN）' if TX(m['definition']) else 'なし（呼び出し側のトランザクションに従う）'}。動的SQL: {'あり' if m['dyn'] else 'なし'}",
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
    # 後始末の点検: docs/以下の *.md に旧名（ディレクトリ付きでない参照・リンクの書き方違いを含む）が残っていないか
    olds = [(a.split("/", 1)[1], b.split("/", 1)[1]) for a, b in moves]
    left = []
    if olds:
        pats = [(re.compile(r"(?<![\w])" + re.escape(o)), o, nw) for o, nw in olds]
        for root, _, fs in os.walk(DOCS):
            for f in sorted(fs):
                if not f.endswith(".md"): continue
                q = os.path.join(root, f)
                for no, line in enumerate(open(q, encoding="utf-8").read().splitlines(), 1):
                    for pt, o, nw in pats:
                        if pt.search(line): left.append((os.path.relpath(q, DOCS), no, o, nw))
    print(f"旧名の残り {len(left)}件" + ("（なし）" if not left else ""))
    for q, no, o, nw in left[:30]: print(f"  {q}:{no}: {o}  →  {nw}")
    if len(left) > 30: print(f"  ほか{len(left) - 30}件")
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
     "`sys.sql_expression_dependencies`による。動的SQLの中は判定できない。",
     "行数はDBに登録された定義（`sys.sql_modules.definition`）の行数で、定義箇所の行の範囲（`CREATE`から`GO`の前まで）とは、",
     "前後の空行・コメントの扱いで違うことがある。改修で行数を保つかを確かめるときは、定義箇所の範囲で数える（Kartrisの改修012 K-012-3）。", "",
     "| 名前 |" + (" 側 |" if SIDE else "") + " 行数 | 引数 | 書き込むテーブル | 読むテーブル | 呼び出す関数等 | トランザクション | 動的SQL | 仕様書 | 定義箇所 |",
     "|---|" + ("---|" if SIDE else "") + "---|---|---|---|---|---|---|---|---|"]
side = lambda n: (f" {SIDE.split(':')[1] if n.startswith(SIDE.split(':')[0]) else SIDE.split(':')[2]} |" if SIDE else "")
for m in procs:
    ps = "、".join(f"`{p['name']}`{'（出力）' if p.get('output') else ''}" for p in (m.get("params") or []) if p["name"]) or "なし"
    wr = "・".join(f"`{x}`（{''.join(sorted(v))}）" for x, v in sorted(m["w"].items())) or ""
    if m["dyn"]: wr = (wr + "・" if wr else "") + "動的SQL（対象は人が確かめる）"
    rd = "・".join(f"`{x}`" for x in m["refs_t"] if x not in m["w"])
    ot = "・".join(f"`{x}`" for x in sorted(set(m["refs_o"]) | set(m["calls"])))
    C.append(f"| `{m['name']}` |{side(m['name'])} {m['n']} | {ps} | {wr} | {rd} | {ot} | "
             f"{'あり' if TX(m['definition']) else ''} | {'あり' if m['dyn'] else ''} | "
             f"{('`docs/db_objects/' + ofile(m['name']) + '`') if detail(m) else '（一覧のみ）'} | {where(m['name'])} |")
os.makedirs(os.path.join(DOCS, "db_objects"), exist_ok=True)
open(os.path.join(DOCS, "db_objects", "ストアドプロシージャ一覧.md"), "w", encoding="utf-8").write("\n".join(C) + "\n")
print(f"テーブル定義書 {nt}件、DBオブジェクト仕様書 {no}件を生成（既存はスキップ）。プロシージャ一覧 {len(procs)}本")
