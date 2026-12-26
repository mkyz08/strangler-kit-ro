#!/usr/bin/env python3
"""PostgreSQLの現行DBのカタログ（scripts/spec/pg_catalog.sql の出力のJSON）から、テーブル定義書・DBオブジェクト仕様書の骨格と、
関数・プロシージャの一覧を生成する（SKILL spec-db ステップ2a。DDLの書き写しをサブエージェントにさせないため）。
SQL Server版（gen_tables_mssql.py）と同じ形の文書を作る。

使い方:
  psql "<接続文字列>" -X -At -v ON_ERROR_STOP=1 -f scripts/spec/pg_catalog.sql > catalog.json
  python3 -I scripts/spec/gen_tables_pg.py <catalog.json> <docsのディレクトリ> [--ddl <DDLのSQLファイルか、マイグレーションのフォルダ>] [--detail-lines 50]
      [--src <現行ソースのルート>] [--src-ext .java,.php,…] [--force] [--rename] [名前…]
- docs/tables/<テーブル物理名>_<論理名>.md（論理名は docs/テーブル一覧.md から。無ければDBのコメント `COMMENT ON TABLE`）: §1の論理名・種類・利用単位・
  件数の推定、§2の列（型・NULL・PK・FK・既定値・採番〈IDENTITY・シーケンス〉・生成列・照合順序・DBのコメント）、§3の制約・索引
  （索引の方式・式・部分索引の条件・INCLUDE・NULLS NOT DISTINCT・遅延できるFK）、§4のFKによるリレーション、§5のトリガーと、このテーブルに
  書き込む関数・プロシージャ。
- docs/db_objects/<名前>[_<日本語名>].md（日本語名は docs/_work/db_object_names.tsv〈名前<TAB>日本語名〉にあれば付ける）: トリガー関数・ビュー・
  マテリアライズドビューの全件と、--detail-lines を超える関数・プロシージャ。同じ名前の関数（引数の違うもの。オーバーロード）は1つの文書にまとめる。
  §1の呼び出し元（DB内・アプリのソースの逆引き）、§2の引数・戻り値・列、§3の参照・更新するテーブルを機械的に書く。処理内容はサブエージェントが書く。
- docs/db_objects/関数・プロシージャ一覧.md: 全関数・プロシージャの一覧（引数・戻り値・言語・行数・読み書きするテーブル・揮発性・SECURITY DEFINER・
  例外の捕捉・トランザクションの制御・動的SQL・定義箇所）と、シーケンスの一覧。個別の仕様書を作らないものは、この一覧が仕様の索引になる。
- --rename: 文書は作らず、論理名・日本語名の対応に合わせて既にある文書のファイル名を変え、docs/以下の参照を置き換える。
- --src: 現行ソースのルート。指定すると、(1) 文字列に埋め込まれた `UPDATE/INSERT INTO/DELETE FROM <テーブル>` をテーブル定義書の§5に
  「アプリのソース」として行番号つきで出し、(2) DBオブジェクト仕様書の呼び出し元にソースの該当行を加える。対象の拡張子は --src-ext
  （既定: .java,.kt,.php,.py,.rb,.cs,.vb,.js,.ts,.go,.sql,.xml,.jsp,.erb,.tpl）。テーブル名に接頭辞を付けて組み立てるソース
  （`MAIN_DB_PREFIX."user"` 等）は拾えない。
- --write-funcs: SQLの文字列でなく関数で書き込むアプリ用（--src と一緒に使う）。`関数名:操作` を並べる。例: `insert:C,update:U,delete:D`。
  `->insert('表', …)`・`.update("表", …)` のように、第1引数が表の名前の呼び出しを§5に出す。第1引数が変数（`$table`）なら、同じファイルの中で
  その行より前にある、いちばん近い代入（`$table = '表'`）の表とみなし、「変数」と注記する（分岐で変わる・引数で渡される表は拾えない）。
- 列の論理名は、DBのコメントがあればそれを仮の値として入れる（「（コメントのまま）」と付ける。コメントは実際の使われ方と食い違うことが
  あるので、サブエージェントが使われ方と照らして確かめ、確かめたらこの印を消す）。
- --simple-master: 形の同じ選択肢のマスタ（値・表示名・並び順だけの表）の列の名前を並べる。例: `id,name,rank`。列がこれと完全に一致する表は、
  §6・§7を定型文にする（値の一覧は docs/コード値一覧.md を参照させる）。
- 機械的な注記（SQL文の解析による候補。業務上の意味は`legacy-analyzer`が確かめる）: §4 関数・ビューの `JOIN … ON a.X = b.Y` のうちFK制約の無い
  結合、§5 文単位のトリガー（`FOR EACH STATEMENT`。行ごとには動かない）・BEFORE トリガーが NEW を書き換えるもの（保存される値が変わる）・
  無効のトリガー、関数の動的SQL（`EXECUTE`）・`SECURITY DEFINER`・例外の捕捉（`EXCEPTION WHEN`。捕捉した範囲は取り消される）。
- 既にある文書は上書きしない（--force で上書き）。サブエージェントが書いた部分を消さないため。関数・プロシージャ一覧.md は毎回作り直す。
- 書き込むテーブルの判定はSQL文の正規表現（INSERT INTO・UPDATE・DELETE FROM・MERGE INTO・TRUNCATE の対象。別名は同じ文のFROMから解決）による推定。
  動的SQL（`EXECUTE`の文字列）の中は判定できない。ビューの参照するテーブルは pg_depend による正確な依存、関数の参照するテーブルは本文の
  名前の出現による推定（PostgreSQLは関数の本文の依存を記録しない）。"""
import json, os, re, sys, datetime

args = sys.argv[1:]
if len(args) < 2: raise SystemExit(__doc__)
CAT, DOCS = args[0], args[1]
opt = lambda k, d=None: args[args.index(k) + 1] if k in args else d
FORCE = "--force" in args
RENAME = "--rename" in args
DDL = opt("--ddl")
DETAIL = int(opt("--detail-lines", "50"))
SRCROOT = opt("--src")
SRC_EXT = tuple((opt("--src-ext") or ".java,.kt,.php,.py,.rb,.cs,.vb,.js,.ts,.go,.sql,.xml,.jsp,.erb,.tpl").split(","))
WFUNCS = {}
for x in filter(None, (opt("--write-funcs") or "").split(",")):
    fn, sep, op = x.partition(":")
    if not sep or op not in ("C", "U", "D", "CU", "CUD"): raise SystemExit(f"--write-funcs の書き方が違う: {x}（関数名:C・U・D・CU・CUD）")
    WFUNCS[fn.strip()] = op
if WFUNCS and not SRCROOT: raise SystemExit("--write-funcs は --src と一緒に指定する")
SIMPLE = [x.strip() for x in (opt("--simple-master") or "").split(",") if x.strip()]
skip = {opt("--ddl"), opt("--detail-lines"), SRCROOT, opt("--src-ext"), opt("--write-funcs"), opt("--simple-master")}
ONLY = {a for a in args[2:] if not a.startswith("--") and a not in skip}
TODAY = datetime.date.today().isoformat()

d = json.load(open(CAT, encoding="utf-8"))
info = d["info"]
tables = {t["table"]: t for t in d["tables"]}
fks = d.get("fks") or []
seqs = d.get("sequences") or []
esc = lambda s: ("" if s is None else str(s)).replace("|", "\\|").replace("\r", " ").replace("\n", " ").strip()
SRC = (f"現行DB `{info['db']}` のカタログ（`scripts/spec/pg_catalog.sql`、{info['taken'][:10]}取得。"
       f"照合順序 `{info['collation']}`・文字コード `{info['encoding']}`・タイムゾーン `{info['timezone']}`）")

# 同じ名前の関数（オーバーロード）は1つにまとめる。文書・一覧の単位は名前
mods_raw = d["modules"]
groups = {}
for m in mods_raw: groups.setdefault(m["name"], []).append(m)


def read_text(path):
    b = open(path, "rb").read()
    if b.startswith(b"\xef\xbb\xbf"): return b[3:].decode("utf-8")
    try: return b.decode("utf-8")
    except UnicodeDecodeError: return b.decode("cp932", errors="replace")


# DDLファイルの定義箇所（CREATE文の行）。フォルダを渡すと、中の.sqlを名前の順に全部見る（マイグレーションが複数のとき。最初に作った行を採る）
ddl_line = {}
ddl_files = sorted(os.path.join(DDL, f) for f in os.listdir(DDL) if f.endswith(".sql")) if DDL and os.path.isdir(DDL) else [DDL] if DDL else []
for ddl in ddl_files:
    for no, line in enumerate(read_text(ddl).splitlines(), 1):
        m = re.match(r'\s*CREATE\s+(?:OR\s+REPLACE\s+)?(?:UNLOGGED\s+|MATERIALIZED\s+)?(TABLE|PROCEDURE|FUNCTION|VIEW|TRIGGER|SEQUENCE)\s+'
                     r'(?:IF\s+NOT\s+EXISTS\s+)?(?:"?public"?\.)?"?([\w.]+)"?', line, re.I)
        if m: ddl_line.setdefault(m.group(2), f"{os.path.relpath(ddl)}:{no}")
where = lambda n: f"`{ddl_line[n]}`" if n in ddl_line else ("（DDLファイルに無い）" if DDL else "（DDLファイルの指定なし）")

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


def logical(t):
    if t in inv and inv[t][1]: return inv[t][1]
    return (tables[t].get("comment") or "").splitlines()[0] if tables[t].get("comment") else ""


def tfile(t):
    j = safe(logical(t))
    return f"{t}_{j}.md" if j else f"{t}.md"


def ofile(n):
    return f"{n}_{objname[n]}.md" if n in objname else f"{n}.md"


def strip_comments(s):
    s = re.sub(r"/\*.*?\*/", " ", s or "", flags=re.S)
    return re.sub(r"--[^\n]*", " ", s)


def body(defn):
    """pg_get_functiondef の出力から本文（$…$ の中）だけを取る。ヘッダ（引数の名前・型）を本文の出現に数えないため。"""
    m = re.search(r"(\$[\w]*\$)(.*)\1", defn or "", re.S)
    return m.group(2) if m else (defn or "")


# テーブル名の解決（public は名前だけ、他のスキーマは「スキーマ.名前」。引用符付きも）
def resolve(schema, name):
    name = name.strip('"')
    if schema:
        schema = schema.strip('"')
        k = name if schema == "public" else f"{schema}.{name}"
        return k if k in tables else None
    return name if name in tables else None


QN = r'(?:("?\w+"?)\s*\.\s*)?("?\w+"?)'   # [スキーマ.]名前
ALIAS_NG = {"SET", "WHERE", "ON", "INNER", "LEFT", "RIGHT", "JOIN", "WITH", "VALUES", "SELECT", "AS", "FROM", "ORDER", "GROUP", "UNION",
            "WHEN", "AND", "OR", "END", "INTO", "DEFAULT", "IS", "IN", "NOT", "NULL", "THEN", "ELSE", "BEGIN", "FULL", "CROSS", "OUTER",
            "HAVING", "USING", "RETURNING", "FOR", "EXISTS", "LIMIT", "OFFSET", "IF", "RETURN", "DECLARE", "INSERT", "UPDATE", "DELETE",
            "LATERAL", "NATURAL", "WINDOW", "EXCEPT", "INTERSECT", "LOOP", "PERFORM", "EXECUTE", "CALL", "ONLY", "TABLE"}


def table_refs(s):
    """本文に出てくるテーブル（[スキーマ.]名前 の一致）。"""
    out = set()
    for m in re.finditer(QN, s):
        t = resolve(m.group(1), m.group(2))
        if t: out.add(t)
    return out


def alias_map(s, strict=False):
    am = {}
    for m in re.finditer(QN + r'\s+(?:AS\s+)?("?\w+"?)', s, re.I):
        t = resolve(m.group(1), m.group(2))
        a = m.group(3).strip('"')
        if t and a.upper() not in ALIAS_NG: am.setdefault(a.lower(), []).append(t)
    if strict: return {a: v[0] for a, v in am.items() if len(set(v)) == 1}
    return {a: v[0] for a, v in am.items()}


def writes(defn):
    """書き込むテーブルと操作（C/U/D）。INSERT INTO t、UPDATE [ONLY] t|別名、DELETE FROM [ONLY] t、MERGE INTO t、TRUNCATE [TABLE] t[, t…]。"""
    s = strip_comments(body(defn))
    alias = alias_map(s)
    out = {}
    for m in re.finditer(r"\b(INSERT\s+INTO|UPDATE|DELETE\s+FROM|MERGE\s+INTO|TRUNCATE(?:\s+TABLE)?)\s+(?:ONLY\s+)?" + QN, s, re.I):
        op = m.group(1).split()[0].upper()
        t = resolve(m.group(2), m.group(3)) or (alias.get(m.group(3).strip('"').lower()) if not m.group(2) else None)
        if t: out.setdefault(t, set()).add({"INSERT": "C", "UPDATE": "U", "DELETE": "D", "MERGE": "U", "TRUNCATE": "D"}[op])
    return out


def joins(defn):
    s = strip_comments(body(defn))
    alias = alias_map(s, strict=True)
    res = set()
    for mm in re.finditer(r"\bON\b(.+?)(?=\b(?:INNER|LEFT|RIGHT|FULL|CROSS|OUTER|JOIN|WHERE|GROUP|ORDER|UNION|HAVING|LIMIT)\b|;|$)", s, re.I | re.S):
        for x in re.finditer(r'"?(\w+)"?\s*\.\s*"?(\w+)"?\s*=\s*"?(\w+)"?\s*\.\s*"?(\w+)"?', mm.group(1)):
            q = []
            for qual, col in ((x.group(1), x.group(2)), (x.group(3), x.group(4))):
                t = qual if qual in tables else alias.get(qual.lower())
                c = next((cc["name"] for cc in tables[t].get("columns") or [] if cc["name"].lower() == col.lower()), None) if t else None
                q.append((t, c) if c else None)
            if q[0] and q[1] and q[0] != q[1]: res.add(tuple(sorted(q)))
    return res


DYN = lambda s: bool(re.search(r"\bEXECUTE\s+(?!FUNCTION\b|PROCEDURE\b)", strip_comments(body(s)), re.I))
EXC = lambda s: bool(re.search(r"\bEXCEPTION\s+WHEN\b", strip_comments(body(s)), re.I))
TXC = lambda s: bool(re.search(r"\b(?:COMMIT|ROLLBACK)\s*;", strip_comments(body(s)), re.I))
NEWSET = lambda s: bool(re.search(r"\bNEW\s*\.\s*\w+\s*:?=", strip_comments(body(s)), re.I))
lines = lambda s: (s or "").count("\n") + 1
KIND = {"FUNCTION": "関数", "SET_FUNCTION": "関数（集合を返す）", "PROCEDURE": "プロシージャ", "TRIGGER_FUNCTION": "トリガー関数",
        "AGGREGATE": "集約関数", "WINDOW": "ウィンドウ関数", "VIEW": "ビュー", "MATERIALIZED_VIEW": "マテリアライズドビュー"}
ROUTINE = ("FUNCTION", "SET_FUNCTION", "PROCEDURE", "TRIGGER_FUNCTION")

# 名前ごとの集約
mods = []
for n, ms in groups.items():
    df = "\n".join(m.get("definition") or "" for m in ms)
    g = {"name": n, "kind": ms[0]["kind"], "overloads": ms, "definition": df,
         "language": "・".join(sorted({m.get("language") or "" for m in ms}))}
    g["w"] = {}
    for m in ms:
        for t, ops in writes(m.get("definition") or "").items(): g["w"].setdefault(t, set()).update(ops)
    if g["kind"] in ("VIEW", "MATERIALIZED_VIEW"):
        g["refs_t"] = sorted({r["name"] for m in ms for r in (m.get("refs") or []) if r["name"] in tables})
    else:
        g["refs_t"] = sorted(table_refs(strip_comments(body(df))) - set(g["w"]))
    g["n"] = sum(lines(m.get("definition")) for m in ms)
    g["dyn"] = any(DYN(m.get("definition")) for m in ms)
    g["exc"] = any(EXC(m.get("definition")) for m in ms)
    g["txc"] = any(TXC(m.get("definition")) for m in ms)
    g["secdef"] = any(m.get("security_definer") for m in ms)
    g["newset"] = g["kind"] == "TRIGGER_FUNCTION" and NEWSET(df)
    g["tokens"] = set(re.findall(r"[\w.]+", strip_comments(body(df)))) | set(re.findall(r"\w+", strip_comments(body(df))))
    mods.append(g)
modbyname = {m["name"]: m for m in mods}
for m in mods:
    m["calls"] = sorted((m["tokens"] & set(modbyname)) - {m["name"]})
# 間接の書き込み: 呼ぶ関数・プロシージャが書くテーブルを1段だけたどる
for m in mods:
    wi = {}
    for c in m["calls"]:
        cm = modbyname[c]
        if cm["kind"] not in ROUTINE: continue
        for t, ops in cm["w"].items():
            new = ops - m["w"].get(t, set())
            if new: wi.setdefault(t, {}).setdefault(c, set()).update(new)
    m["wi"] = wi
detail = lambda m: m["kind"] not in ("FUNCTION", "SET_FUNCTION", "PROCEDURE", "AGGREGATE", "WINDOW") or m["n"] > DETAIL

# トリガー: テーブル → [(トリガー, 関数)]、関数 → [(テーブル, トリガー)]
trig_of_fn = {}
for t, T in tables.items():
    for tr in T.get("triggers") or []:
        trig_of_fn.setdefault(tr.get("function"), []).append((t, tr))

callers = {}
for m in mods:
    for n in m["calls"]: callers.setdefault(n, []).append(m)

# 現行ソースの走査（--src）
src_w, src_refs = {}, {}
if SRCROOT:
    names_all = set(modbyname) | set(tables)
    short = {n.split(".")[-1]: n for n in names_all}
    wpat = re.compile(r"\b(UPDATE|INSERT\s+INTO|DELETE\s+FROM)\s+(?:ONLY\s+)?" + QN, re.I)
    for root, dirs, fs in os.walk(SRCROOT):
        dirs[:] = sorted(x for x in dirs if x not in (".git", "graphify-out", "node_modules", "vendor", "bin", "obj", "target", "build", "dist"))
        for f in sorted(fs):
            if not f.lower().endswith(SRC_EXT): continue
            q = os.path.join(root, f)
            try: txt = read_text(q)
            except Exception: continue
            rel = os.path.relpath(q)
            for no, line in enumerate(txt.splitlines(), 1):
                st = line.strip()
                if st.startswith(("//", "#", "--", "*", "'")): continue
                for tok in set(re.findall(r"\w+", line)):
                    if tok in short: src_refs.setdefault(short[tok], []).append((rel, no))
                for mm in wpat.finditer(line):
                    t = resolve(mm.group(2), mm.group(3))
                    if t: src_w.setdefault(t, []).append((rel, no, {"U": "U", "I": "C", "D": "D"}[mm.group(1)[0].upper()], "文字列に埋め込まれたSQL"))
            if WFUNCS:
                # 行コメントとブロックコメントを空白にしてから（行の数は変えない）、呼び出しと代入を探す
                code = re.sub(r"/\*.*?\*/", lambda m: re.sub(r"[^\n]", " ", m.group(0)), txt, flags=re.S)
                code = re.sub(r"(?m)^\s*(?://|#).*$", "", code)
                assigns = [(m.start(), m.group(1), m.group(2)) for m in re.finditer(r"(\$?\b[A-Za-z_]\w*)\s*=\s*['\"]([\w.]+)['\"]\s*;", code)]
                for mm in re.finditer(r"(?:->|::|\.)\s*(" + "|".join(map(re.escape, WFUNCS)) + r")\s*\(\s*(?:['\"]([\w.]+)['\"]|(\$?[A-Za-z_]\w*))\s*[,)]", code):
                    nm, how = mm.group(2), f"`{mm.group(1)}()`の呼び出し"
                    if not nm:
                        before = [v for pos, var, v in assigns if var == mm.group(3) and pos < mm.start()]
                        if not before: continue
                        nm, how = before[-1], how + f"。表は変数`{mm.group(3)}`の直前の代入による"
                    sch, _, base = nm.rpartition(".")
                    t = resolve(sch or None, base)
                    if t: src_w.setdefault(t, []).append((rel, code.count("\n", 0, mm.start()) + 1, WFUNCS[mm.group(1)], how))

REV = """## 改訂履歴

本書の変更の記録。「訂正」はテスト・レビューで見つかった記述の誤りを直したもの（現行システムは変わっていない）、
「改訂」は改修で現行システムの挙動が変わったのに合わせて直したもの。本文の該当箇所に
「（訂正 YYYY-MM-DD: TC-…で判明。旧: …）」「〔改修NNN〕」（NNN は下の表の変更IDの番号。日付と変更の名前は表で引く。改訂の旧い記述は本文に残さない。その変更の`spec.md`の「変更前」とgitに残る）と注記する
（改修の進め方は`docs/rules/modification_with_speckit.md`）。

| 日付 | 種類（初版/訂正/改訂） | 変更ID（改訂の場合。Spec Kitの`specs/NNN-<変更名>/`等） | 内容（章・項目） | 関連するテストケース | 記入者 |
|---|---|---|---|---|---|
| {d} | 初版 | | 骨格を`scripts/spec/gen_tables_pg.py`で生成 | | オーケストレーター |
"""

FKPAIRS = {tuple(sorted([(f["from"], a), (f["to"], b)])) for f in fks for a, b in zip(f["from_cols"].split(","), f["to_cols"].split(","))}
JOINS = {}
for m in mods:
    for ov in m["overloads"]:
        for k in joins(ov.get("definition") or ""):
            if k not in FKPAIRS: JOINS.setdefault(k, set()).add(m["name"])
mlink = lambda m: ("`docs/db_objects/" + ofile(m["name"]) + "`") if detail(m) else "`docs/db_objects/関数・プロシージャ一覧.md`"
opstr = lambda ops: "・".join(sorted(ops))
seq_of = {s["owned_by"]: s for s in seqs if s.get("owned_by")}


def seq_from_default(dft):
    m = re.search(r"nextval\('([^']+)'", dft or "")
    return m.group(1).replace('"', "") if m else None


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
    lg = logical(t)
    L = [f"# テーブル定義書: {t}（{lg or '<論理名>'}）", "",
         "- 作成: SKILL `spec-db`（骨格: `scripts/spec/gen_tables_pg.py`、読み取りの部分: `legacy-analyzer`）",
         f"- 作成日: {TODAY}",
         f"- 定義元: {SRC}。DDL: {where(t)}", "",
         "現行DBのテーブルの定義と使われ方を記述する。定義の正本は現行のDDL（または現行DB）であり、本書はその読み取りと、",
         "アプリ・DB内ロジックからの使われ方を加えたもの。DDLが無く、SQL・エンティティから推定した項目は「推定」と明記する。",
         "§2の型・NULL・PK・FK・デフォルト、§3、§4のFKの行、§5のトリガーと書き込むプログラムの一覧は、カタログから機械的に生成した。", "",
         "## 1. 概要", "",
         f"- 論理名・用途（業務上何を表すか）:{' DBのコメント「' + esc(T['comment']) + '」' if T.get('comment') else ''}",
         f"- 種類（業務/マスタ/履歴・ログ/システム）: {iv[2] if iv else ''}",
         f"- 主な利用単位（参照/更新。`docs/テーブル一覧.md`と同じ内容）: 参照 {iv[4] if iv and iv[4] else '（未記入）'}／更新 {iv[5] if iv and iv[5] else '（未記入）'}",
         f"- 件数の目安（分かれば）: テスト環境のDBで約{T.get('row_count')}件（統計の推定。{info['taken'][:10]}）" if T.get("row_count") is not None
         else "- 件数の目安（分かれば）: （統計なし。ANALYZE していない）",
         f"- PostgreSQLの表の種類: {T.get('kind')}{'。UNLOGGED（WALを書かない。クラッシュ時に空になる）' if T.get('unlogged') else ''}"
         + (f"。スキーマ `{T['schema']}`" if T.get("schema") != "public" else ""), "",
         "## 2. 列定義", "",
         "| No | 列物理名 | 論理名 | 型（現行の型のまま。長さ・精度・単位（BYTE/CHAR）を含む） | NULL | PK | FK（参照先） | デフォルト | コード種別（`docs/コード値一覧.md`） | 値の設定元（画面の入力/計算/採番/トリガー/バッチ） | 説明 |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for c in cols:
        note, setby = [], ""
        sq = seq_from_default(c.get("default_def"))
        if c.get("ident"):
            setby = f"採番（IDENTITY {c['ident']}）"
            if c["ident"] == "BY DEFAULT": note.append("値を指定して登録もできる（シーケンスは進まない）")
        elif sq:
            s = next((x for x in seqs if x["name"] == sq or x["name"].split(".")[-1] == sq.split(".")[-1]), None)
            setby = f"採番（シーケンス `{sq}`{'、増分' + str(s['increment']) if s and s['increment'] != 1 else ''}）"
        if c.get("generated"):
            setby = "生成列"; note.append(f"生成列 `{esc(c['generated'])}`（STORED。登録・更新で指定できない）")
        if c.get("collation"): note.append(f"照合順序 `{c['collation']}`（DBの既定 `{info['collation']}` と違う）")
        if c.get("comment"): note.append(f"DBのコメント「{esc(c['comment'])}」")
        dft = c.get("default_def")
        # 論理名に使うのは日本語を含むコメントだけ（英語の説明文は「説明」の欄にだけ出す）
        cname = esc(c.get("comment")) if re.search(r"[ぁ-んァ-ヶ一-龠]", c.get("comment") or "") else ""
        L.append(f"| {c['no']} | `{c['name']}` |{' ' + cname + '（コメントのまま）' if cname else ''} | `{c['type']}` | {'可' if c['nullable'] else '不可'} | {'○' if c['name'] in pkcols else ''} | "
                 f"{colfk.get(c['name'], '')} | {('`' + esc(dft) + '`') if dft else ''} | | {setby} | {'。'.join(note)} |")
    L += ["", "## 3. 制約・インデックス", "", "| 名前 | 種類（PK/UNIQUE/FK/CHECK/INDEX） | 対象列 | 内容（参照先・条件・ON DELETE等） |", "|---|---|---|---|"]
    for i in idx:
        k = "PK" if i.get("pk") else ("UNIQUE" if i.get("uniq") else "INDEX")
        det = [i.get("method") or ""]
        if i.get("uniq_con"): det.append("一意制約")
        elif i.get("uniq") and not i.get("pk"): det.append("一意索引")
        if i.get("include"): det.append(f"INCLUDE `{i['include']}`")
        if i.get("filter"): det.append(f"部分索引の条件 `{esc(i['filter'])}`（条件に合う行だけが対象）")
        if i.get("uniq") and not i.get("pk"):
            det.append("NULLS NOT DISTINCT（NULLも1件だけ）" if i.get("nulls_not_distinct") else "NULLは重複できる（NULLの行は何件でも登録できる）" if any(c["nullable"] for c in cols if c["name"] in re.split(r",\s*", i["cols"] or "")) or "(" in (i["cols"] or "") else "")
        if not i.get("valid", True): det.append("無効（作成に失敗した索引。使われない）")
        L.append(f"| `{i['name']}` | {k} | `{i.get('cols') or ''}` | {'。'.join(x for x in det if x)} |")
    for f in fk_out:
        st = []
        if f.get("deferrable"): st.append("DEFERRABLE" + (" INITIALLY DEFERRED（確認はコミットの時）" if f.get("deferred") else ""))
        if f.get("not_trusted"): st.append("NOT VALID（既存の行は確かめていない）")
        L.append(f"| `{f['name']}` | FK | `{f['from_cols']}` | `{f['to']}.{f['to_cols'].replace(',', '・')}`。ON DELETE {f['on_delete']}・ON UPDATE {f['on_update']}"
                 + ("。" + "。".join(st) if st else "") + " |")
    for c in T.get("checks") or []:
        kind = "EXCLUDE" if (c.get("definition") or "").upper().startswith("EXCLUDE") else "CHECK"
        L.append(f"| `{c['name']}` | {kind} | `{c.get('col') or '（表）'}` | `{esc(c['definition'])}`{'（NOT VALID）' if not c.get('validated', True) else ''} |")
    L += ["", "## 4. リレーション", "", "| 関連テーブル | 関係（1対多等） | 結合条件 | 備考（FK制約の有無。制約が無くアプリで結合しているだけの場合はその旨） |", "|---|---|---|---|"]
    for f in fk_out:
        L.append(f"| `{f['to']}` | 多対1（このテーブルが参照する側） | `{t}.{f['from_cols']}` = `{f['to']}.{f['to_cols']}` | FK制約あり（`{f['name']}`） |")
    for f in fk_in:
        L.append(f"| `{f['from']}` | 1対多（このテーブルが参照される側） | `{f['from']}.{f['from_cols']}` = `{t}.{f['to_cols']}` | FK制約あり（`{f['name']}`） |")
    nofk = 0
    for k, users in sorted(JOINS.items()):
        for a, b in (k, k[::-1]):
            if a[0] != t: continue
            if k[0][0] == k[1][0] and a is not k[0]: continue
            us = sorted(users)
            ex = "・".join(f"`{u}`" for u in us[:4]) + (f" ほか{len(us) - 4}件" if len(us) > 4 else "")
            L.append(f"| `{b[0]}` | （不明。候補） | `{t}.{a[1]}` = `{b[0]}.{b[1]}` | 候補（FK制約なし。機械的に抽出）: {ex} が結合している。業務上の関係は`legacy-analyzer`が確かめる |")
            nofk += 1
    if not fk_out and not fk_in and not nofk:
        L.append("| （DBのFK制約は無い） | | | |")
    L += ["", "## 5. DB内ロジック", "", "このテーブルに設定されたトリガー、このテーブルを更新する関数・プロシージャ。詳細は`docs/db_objects/`の",
          "各文書を参照する。", "", "| 種類 | 名前 | 処理内容の要約 | 詳細 |", "|---|---|---|---|"]
    own_fn = set()
    for tr in T.get("triggers") or []:
        fnm = modbyname.get(tr.get("function"), {})
        own_fn.add(tr.get("function"))
        notes = []
        if tr.get("level") == "STATEMENT": notes.append("機械的な注記: 文単位（FOR EACH STATEMENT）。1つの文で何行変わっても1回だけ動く")
        if tr.get("timing") == "BEFORE" and fnm.get("newset"): notes.append("機械的な注記: BEFOREで NEW を書き換える（保存される値がアプリの指定と変わる）")
        if fnm.get("w"): notes.append("この関数が書き込む: " + "・".join(f"`{x}`（{opstr(v)}）" for x, v in sorted(fnm["w"].items())))
        L.append(f"| トリガー（{tr.get('timing')} {tr.get('events')}・{'行' if tr.get('level') == 'ROW' else '文'}単位{'。無効' if not tr.get('enabled', True) else ''}） | "
                 f"`{tr['name']}`（関数 `{tr.get('function')}`） | {'。'.join(notes)} | `docs/db_objects/{ofile(tr.get('function') or tr['name'])}` |")
    for f in sorted((f for f in fks if f["from"] == t and f["on_delete"] in ("CASCADE", "SET NULL", "SET DEFAULT")), key=lambda f: f["name"]):
        eff = "この表の行も消える" if f["on_delete"] == "CASCADE" else f"この表の`{f['from_cols']}`が" + ("空になる" if f["on_delete"] == "SET NULL" else "既定値に変わる")
        L.append(f"| 外部キーの連動（ON DELETE {f['on_delete']}。{'D' if f['on_delete'] == 'CASCADE' else 'U'}） | `{f['name']}` | `{f['to']}`の行を消すと、{eff}（アプリのソースには出ない） | §3 |")
    wr = [m for m in mods if t in m["w"] and m["kind"] != "TRIGGER_FUNCTION"]
    for m in sorted(wr, key=lambda m: m["name"]):
        if detail(m):
            L.append(f"| {KIND.get(m['kind'], m['kind'])}（{opstr(m['w'][t])}） | `{m['name']}` | | `docs/db_objects/{ofile(m['name'])}` |")
    small = sorted(m["name"] for m in wr if not detail(m))
    if small:
        L.append(f"| 関数・プロシージャ（{DETAIL}行以下。{len(small)}本） | " + "・".join(f"`{n}`" for n in small) +
                 " | （一覧のみ） | `docs/db_objects/関数・プロシージャ一覧.md` |")
    for m in sorted((m for m in mods if m["kind"] == "TRIGGER_FUNCTION" and t in m["w"] and m["name"] not in own_fn), key=lambda m: m["name"]):
        on = "・".join(f"`{x}`" for x, _ in trig_of_fn.get(m["name"], [])) or "（トリガーに設定されていない）"
        L.append(f"| トリガー関数（{on} の変更で動く。{opstr(m['w'][t])}） | `{m['name']}` | | `docs/db_objects/{ofile(m['name'])}` |")
    ind = sorted((m for m in mods if t in m["wi"] and m["kind"] in ROUTINE), key=lambda m: m["name"])
    for m in ind:
        via = "・".join(f"`{c}`" for c in sorted(m["wi"][t]))
        L.append(f"| {KIND.get(m['kind'], m['kind'])}（間接 {opstr(set().union(*m['wi'][t].values()))}。呼ぶ先 {via} が書く） | `{m['name']}` | | {mlink(m)} |")
    for m in sorted((m for m in mods if m["dyn"] and (t in m["tokens"] or t.split('.')[-1] in m["tokens"]) and t not in m["w"] and t not in m["wi"]
                     and m["kind"] in ROUTINE), key=lambda m: m["name"]):
        L.append(f"| 動的SQL（対象は人が確かめる）。本文に `{t}` が出てくる（読むだけの可能性もある） | `{m['name']}` | | {mlink(m)} |")
    for rel, no, op, how in sorted(src_w.get(t, [])):
        L.append(f"| アプリのソース（{how}。{op}） | `{rel}:{no}` | | |")
    L += ["", "- 書き込むプログラムの判定はSQL文の正規表現による推定（C=INSERT、U=UPDATE・MERGE、D=DELETE・TRUNCATE）。動的SQL（`EXECUTE`）の中は判定できない。"
          "「間接」は呼ぶ関数・プロシージャ（`PERFORM`・`SELECT 関数()`・`CALL`）が書くもの（1段だけたどる）。"]
    dyn_all = sorted(m["name"] for m in mods if m["dyn"] and m["kind"] in ROUTINE)
    if dyn_all:
        L.append(f"- 動的SQLを使う関数・プロシージャ（{len(dyn_all)}本）は、書き込む対象を機械では判定できない（対象は人が確かめる）: " + "・".join(f"`{n}`" for n in dyn_all) + "。")
    if SRCROOT:
        L.append(f"- アプリのソースの行は `--src {SRCROOT}` の `{'`・`'.join(SRC_EXT)}` の文字列に埋め込まれた `UPDATE/INSERT INTO/DELETE FROM` を探したもの"
                 "（行コメントは除く。複数行に分けた文字列・テーブル名を組み立てるもの、ORM（JPA等）の保存は拾えない。行が無くても、書く処理が無いとは限らない）。"
                 + (f"書き込みの関数（`{'`・`'.join(WFUNCS)}`）の呼び出しも探した。" if WFUNCS else ""))
    else:
        L.append("- アプリのソースの文字列に埋め込まれたSQLは、`--src` を指定しなかったため調べていない。")
    L += ["", "## 6. データの特徴・注意点", "", "- 論理削除の列と扱い、履歴の持ち方（世代管理）:",
          "- 列の使われ方がDDLの定義と食い違うもの（文字型に数値・日付を入れている、使われていない列、用途が途中で変わった列）:",
          "- 現行DB固有の挙動への依存（ルールID。`docs/rules/db/postgresql.md`。例: `PG-01`大文字小文字の区別、`PG-10`timestampとtimestamptz）:"]
    unfixed = "- [ ]"
    if SIMPLE and sorted(c["name"] for c in cols) == sorted(SIMPLE):
        del L[L.index("## 6. データの特徴・注意点") + 2:]
        L += [f"- 選択肢のマスタ（列は`{'`・`'.join(SIMPLE)}`だけ。同じ形の表に共通の定型文）。論理削除の列・履歴は無い。",
              "- 値と表示名の一覧は`docs/コード値一覧.md`を参照する。"]
        unfixed = "- なし"
    L += ["", "## 7. 未確定事項", "", unfixed, "", REV.format(d=TODAY)]
    return "\n".join(L)


def gen_obj(m):
    k = KIND.get(m["kind"], m["kind"])
    ovs = m["overloads"]
    L = [f"# DBオブジェクト仕様書: {m['name']}（{k}）", "",
         "- 作成: SKILL `spec-db`（骨格: `scripts/spec/gen_tables_pg.py`、処理内容: `legacy-analyzer`）",
         f"- 作成日: {TODAY}", f"- 種類: {k}" + (f"（言語 `{m['language']}`）" if m["kind"] in ROUTINE else "")
         + (f"。同じ名前で引数の違うもの（オーバーロード）が{len(ovs)}つある" if len(ovs) > 1 else ""),
         f"- 定義元: {SRC}。DDL: {where(m['name'])}。{m['n']}行", "",
         "アプリのソースには現れない隠れ仕様になりやすい（`docs/rules/db/common.md` DB-09）。処理内容を、テストで確かめられる程度に",
         "具体的に書く。§2と§3の「参照・更新するテーブル」はカタログから機械的に生成した。", "",
         "## 1. 概要", "", f"- 目的:{' DBのコメント「' + esc(ovs[0]['comment']) + '」' if ovs[0].get('comment') else ''}",
         "- 呼び出し元・起動の契機（どの単位から呼ばれるか、どのテーブルの操作で動くか、DBジョブ（pg_cron等）の実行時刻）:"]
    if m["kind"] == "TRIGGER_FUNCTION":
        trs = trig_of_fn.get(m["name"], [])
        if trs:
            byk = {}
            for t, tr in trs:
                k = (tr["name"], tr.get("timing"), tr.get("events"), tr.get("level"), tr.get("enabled", True))
                byk.setdefault(k, []).append(t)
            for (nm, tm, ev, lv, en), ts in byk.items():
                tl = "・".join(f"`{x}`" for x in ts)
                L.append(f"  - トリガー `{nm}`: {'テーブル' + tl if len(ts) == 1 else f'{len(ts)}テーブル（{tl}）'}の{tm} {ev}"
                         f"（{'行' if lv == 'ROW' else '文'}単位{'。無効' if not en else ''}）")
        else:
            L.append("  - どのトリガーにも設定されていない（未使用の疑い）")
        if m["newset"]:
            L.append("- **機械的な注記**: NEW の列を書き換える文がある。BEFORE トリガーなら、保存される値がアプリの指定と変わる（`docs/rules/db/postgresql.md` PG-41）。")
    else:
        cm_ = sorted(callers.get(m["name"], []), key=lambda x: x["name"])
        sr = src_refs.get(m["name"], [])
        L.append("- 呼び出し元（機械的な逆引き。名前の一致による。コメントは除く。動的SQLの文字列・設定やテーブルの値の中のSQLは拾えない）:")
        L += ([f"  - DB内（{len(cm_)}件）:"] + [f"    - `{x['name']}`（{KIND.get(x['kind'], x['kind'])}）" for x in cm_]) if cm_ else ["  - DB内: なし"]
        if SRCROOT:
            if sr:
                L.append(f"  - アプリのソース（{len(sr)}件。識別子・文字列としての一致）:")
                L += [f"    - `{a}:{b}`" for a, b in sr[:30]]
                if len(sr) > 30: L.append(f"    - ほか{len(sr) - 30}件")
            else:
                L.append("  - アプリのソース: なし（`--src` のソースに名前が出てこない。未使用の疑い）")
        else:
            L.append("  - アプリのソース: 調べていない（`--src` を指定しなかった）")
    if m["secdef"]:
        L.append("- **機械的な注記**: SECURITY DEFINER（所有者の権限で動く。呼び出した利用者が直接は触れないテーブルも読み書きできる）。")
    if m["kind"] == "MATERIALIZED_VIEW":
        L.append("- **機械的な注記**: マテリアライズドビューは `REFRESH MATERIALIZED VIEW` を実行した時点の結果を保持する。いつ・誰が更新するかを確かめる。")
    L += ["", "## 2. インターフェース", "", "- 引数・戻り値（関数・プロシージャ）、列（ビュー）、対象テーブルとタイミング（トリガー: BEFORE/AFTER、INSERT/UPDATE/DELETE、行/文）:", "",
          "| 名前 | 型 | 入出力 | 説明 |", "|---|---|---|---|"]
    for i, ov in enumerate(ovs, 1):
        if len(ovs) > 1: L.append(f"| （{i}つ目: `{m['name']}({esc(ov.get('args'))})`） | | | |")
        for p in ov.get("params") or []:
            L.append(f"| `{p['name'] or '（名前なし）$' + str(p['no'])}` | `{p['type']}` | {p.get('mode')} | |")
        if ov.get("returns") and m["kind"] != "TRIGGER_FUNCTION":
            L.append(f"| （戻り値） | `{esc(ov['returns'])}` | 戻り値 | |")
        if ov.get("volatility") and m["kind"] in ROUTINE and m["kind"] != "PROCEDURE":
            L.append(f"| （揮発性） | {ov['volatility']} | | {'同じ引数なら同じ結果とみなされ、索引・最適化で呼ばれる回数が変わる' if ov['volatility'] != 'VOLATILE' else ''} |")
        for c in ov.get("columns") or []:
            L.append(f"| `{c['name']}` | `{c['type']}` | 列 | |")
    if not any((ov.get("params") or ov.get("columns") or ov.get("returns")) for ov in ovs):
        L.append("| （なし） | | | |")
    ent = lambda xs: [f"  - {x}" for x in xs] or ["  - なし"]
    L += ["", "## 3. 処理内容", "", "| No | 処理（条件 → 結果） | 定義箇所（ファイル:行） |", "|---|---|---|", "| | | |", ""]
    if m["dyn"]:
        L += ["- **動的SQL（`EXECUTE`）があるため、読み書きは機械では判定できない（対象は人が確かめる）。** 以下は動的でない文だけからの判定。"]
    src = "`pg_depend`による（正確）" if m["kind"] in ("VIEW", "MATERIALIZED_VIEW") else "本文の名前の出現による推定"
    L += [f"- 参照するテーブル（機械的な判定。{src}）:"] + ent(f"`{x}`" for x in m["refs_t"])
    L += ["- 更新するテーブル（機械的な判定。SQL文の正規表現による。C=INSERT、U=UPDATE・MERGE、D=DELETE・TRUNCATE）:"] + ent(f"`{x}`（{opstr(v)}）" for x, v in sorted(m["w"].items()))
    L += ["- 更新するテーブル（間接。呼ぶ関数・プロシージャが書くもの。1段だけたどる）:"] + ent(
        f"`{x}`（{opstr(set().union(*via.values()))}。経由: " + "・".join(f"`{c}`" for c in sorted(via)) + "）" for x, via in sorted(m["wi"].items()))
    L += ["- 呼び出す関数・プロシージャ・ビュー:"] + ent(f"`{x}`" for x in m["calls"])
    if m["kind"] in ROUTINE:
        L += [f"- トランザクション: {'プロシージャの中で COMMIT・ROLLBACK する（呼び出し側のトランザクションと分かれる）' if m['txc'] else '制御なし（呼び出し側のトランザクションに従う）'}。"
              f"例外の捕捉（`EXCEPTION WHEN`）: {'あり（捕捉したブロックの変更は取り消され、処理は続く）' if m['exc'] else 'なし'}。動的SQL: {'あり' if m['dyn'] else 'なし'}"]
    L += ["- 例外・エラー時の挙動（SQLSTATE・`RAISE`のメッセージ、ロールバックの範囲）:",
          "- 現行DB固有の構文・挙動への依存（ルールID。`docs/rules/db/postgresql.md`）:", "",
          "## 4. 特記事項・現行のバグ", "", "## 5. 未確定事項", "", "- [ ]", "", REV.format(d=TODAY)]
    return "\n".join(L)


def save(path, text):
    if os.path.exists(path) and not FORCE: return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write(text + ("" if text.endswith("\n") else "\n"))
    return True


ALLNAMES = set(tables) | set(modbyname)


def owner(f):
    best = None
    for n in ALLNAMES:
        if (f == n + ".md" or f.startswith(n + "_")) and (best is None or len(n) > len(best)): best = n
    return best


def existing(dirn, name):
    d0 = os.path.join(DOCS, dirn)
    if not os.path.isdir(d0): return None
    return next((f for f in sorted(os.listdir(d0)) if f.endswith(".md") and owner(f) == name), None)


if RENAME:
    moves = []
    for dirn, names, fn in (("tables", tables, tfile), ("db_objects", list(modbyname), ofile)):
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
    left = []
    olds = [(a.split("/", 1)[1], b.split("/", 1)[1]) for a, b in moves]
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

# 関数・プロシージャの一覧（毎回作り直す）
procs = sorted((m for m in mods if m["kind"] in ROUTINE + ("AGGREGATE", "WINDOW")), key=lambda m: m["name"])
C = ["# 関数・プロシージャ一覧", "",
     "- 作成: SKILL `spec-db`（`scripts/spec/gen_tables_pg.py`で生成。手で編集しない。再生成で上書きされる）",
     f"- 定義元: {SRC}", "",
     f"全{len(procs)}件（同じ名前の関数は1件に数える）。トリガー関数と、{DETAIL}行を超えるもの（{sum(1 for m in procs if detail(m))}件）は",
     "個別の仕様書（`docs/db_objects/<名前>_<日本語名>.md`）がある。それ以外は本表が仕様の索引で、処理内容は使う単位の仕様化で必要に応じて書く。",
     "書き込むテーブルはSQL文の正規表現による推定（C=INSERT、U=UPDATE・MERGE、D=DELETE・TRUNCATE）、読むテーブル・呼び出すものは本文の名前の出現による推定。",
     "動的SQL（`EXECUTE`）の中は判定できない。", "",
     "| 名前 | 種類 | 言語 | 行数 | 引数 | 戻り値 | 書き込むテーブル | 読むテーブル | 呼び出す関数等 | 揮発性 | SECURITY DEFINER | 例外の捕捉 | COMMIT・ROLLBACK | 動的SQL | 仕様書 | 定義箇所 |",
     "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
for m in procs:
    ovs = m["overloads"]
    ps = "<br>".join(f"`({esc(o.get('args'))})`" for o in ovs)
    rt = "<br>".join(f"`{esc(o.get('returns'))}`" for o in ovs if o.get("returns")) if m["kind"] not in ("PROCEDURE", "TRIGGER_FUNCTION") else ""
    wr = "・".join(f"`{x}`（{''.join(sorted(v))}）" for x, v in sorted(m["w"].items()))
    if m["dyn"]: wr = (wr + "・" if wr else "") + "動的SQL（対象は人が確かめる）"
    rd = "・".join(f"`{x}`" for x in m["refs_t"])
    ot = "・".join(f"`{x}`" for x in m["calls"])
    vol = "・".join(sorted({o.get("volatility") or "" for o in ovs})) if m["kind"] not in ("PROCEDURE",) else ""
    C.append(f"| `{m['name']}` | {KIND.get(m['kind'], m['kind'])} | {m['language']} | {m['n']} | {ps} | {rt} | {wr} | {rd} | {ot} | {vol} | "
             f"{'あり' if m['secdef'] else ''} | {'あり' if m['exc'] else ''} | {'あり' if m['txc'] else ''} | {'あり' if m['dyn'] else ''} | "
             f"{('`docs/db_objects/' + ofile(m['name']) + '`') if detail(m) else '（一覧のみ）'} | {where(m['name'])} |")
C += ["", "## シーケンス", "", "採番に使うシーケンス。「列」は所有する列（`serial`・IDENTITY・`OWNED BY`）。列に属さないものはアプリ・関数が `nextval` で使う。", "",
      "| 名前 | 型 | 開始 | 増分 | 最小 | 最大 | キャッシュ | 循環 | 列 | 種類 |", "|---|---|---|---|---|---|---|---|---|---|"]
for s in seqs:
    C.append(f"| `{s['name']}` | `{s['type']}` | {s['start']} | {s['increment']} | {s['min']} | {s['max']} | {s['cache']} | {'する' if s['cycle'] else ''} | "
             f"{('`' + s['owned_by'] + '`') if s.get('owned_by') else '（列に属さない）'} | {'IDENTITY' if s.get('identity') else ('serial・OWNED BY' if s.get('owned_by') else '独立')} |")
os.makedirs(os.path.join(DOCS, "db_objects"), exist_ok=True)
open(os.path.join(DOCS, "db_objects", "関数・プロシージャ一覧.md"), "w", encoding="utf-8").write("\n".join(C) + "\n")
print(f"テーブル定義書 {nt}件、DBオブジェクト仕様書 {no}件を生成（既存はスキップ）。関数・プロシージャ一覧 {len(procs)}件、シーケンス {len(seqs)}件")
