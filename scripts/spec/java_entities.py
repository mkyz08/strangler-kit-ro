#!/usr/bin/env python3
"""JPAのエンティティ（Java）とDBの列を突き合わせ、列ごとに「Javaの項目・型・値を設定している行」を出す（読むだけ）。

JPAのアプリは書き込みのSQLがソースに出ないため、gen_tables_pg.py 等の骨格の§5（書き込む側）が空になる。その代わりに、
テーブル定義書の「値の設定元」「コード種別」を調べる手掛かりとして `legacy-analyzer` に渡す。

使い方: python3 -I scripts/spec/java_entities.py <catalog.json> <Javaのソースのルート> <出力先のディレクトリ>
出力:
- entity_columns.tsv: 表・列・DBの型・エンティティ・項目・Javaの型・列挙型か・定義箇所・値を設定している行（最大12件。超えたら「ほかn件」）
- entity_mismatch.tsv: 食い違いの候補（DBにだけある列・エンティティにだけある列・エンティティの無い表・長さ・NULLの可否の違い）
- entity_updates.tsv: @Query の更新・削除と、nativeQuery・JdbcTemplate 等のSQL（ソースの行）
限界: 設定の行は `.set項目名(` の名前の一致だけで探す（同じ名前の項目を持つ別のクラスの行も混ざる。受け手の変数の型は見ない。
同じファイルにエンティティの名前が出る行だけに絞る）。画面のフォームを直接エンティティに受ける処理（th:field・@ModelAttribute）、
コンストラクター・ビルダー・リフレクションによる設定、フィールドへの直接の代入（`this.x = `はエンティティの中だけ見る）は出ない。"""
import json
import os
import re
import sys

if len(sys.argv) != 4: raise SystemExit(__doc__)
cat, root, out = sys.argv[1:]
os.makedirs(out, exist_ok=True)
SRC = {}
for d, _, fs in os.walk(root):
    for f in fs:
        if f.endswith(".java"):
            p = os.path.join(d, f)
            SRC[os.path.relpath(p, root).replace(os.sep, "/")] = open(p, encoding="utf-8", errors="replace").read()


def blank(t):
    """コメントを同じ長さの空白にする（行番号を保つ。文字列は残す）。"""
    return re.sub(r'"""(?:.*?)"""|"(?:[^"\\\n]|\\.)*"|//[^\n]*|/\*.*?\*/', lambda m: m[0] if m[0][0] == '"' else re.sub(r"[^\n]", " ", m[0]), t, flags=re.S)


SRC = {k: blank(v) for k, v in SRC.items()}
line = lambda t, i: t.count("\n", 0, i) + 1
snake = lambda s: re.sub(r"(?<=[a-z0-9])([A-Z])", r"_\1", s).lower()
FIELD = re.compile(r"((?:^[ \t]*@\w+(?:\s*\((?:[^()\"]|\"(?:[^\"\\]|\\.)*\"|\((?:[^()\"]|\"(?:[^\"\\]|\\.)*\")*\))*\))?\s*)*)^[ \t]*(?:private|protected)\s+(?!static)(?:final\s+)?([\w.<>?, \[\]]+?)\s+(\w+)\s*(=[^;]*)?;", re.M)
CLS = re.compile(r"\b(?:class|enum)\s+(\w+)(?:<[^{]*?>)?(?:\s+extends\s+([\w.]+))?")
enums = {m[1] for t in SRC.values() for m in re.finditer(r"\benum\s+(\w+)", t)}
classes = {}
for f, t in SRC.items():
    if not re.search(r"@(Entity|MappedSuperclass|Embeddable)\b", t): continue
    m = CLS.search(t)
    fs = []
    for x in FIELD.finditer(t):
        ann, typ, name = x[1], x[2].strip(), x[3]
        if "@Transient" in ann or re.search(r"mappedBy\s*=", ann) or "@ManyToMany" in ann or "@OneToMany" in ann or (re.match(r"(?:java\.util\.)?(?:List|Set|Map|Collection)<", typ) and "@Column" not in ann): continue
        join = re.search(r"@JoinColumn\s*\(([^)]*)\)", ann)
        col = re.search(r"@Column\s*\(((?:[^()\"]|\"[^\"]*\")*)\)", ann)
        a = (join or col)[1] if (join or col) else ""
        n = re.search(r'\bname\s*=\s*"(\w+)"', a)
        fs.append(dict(col=n[1] if n else snake(name) + ("_id" if re.search(r"@(ManyToOne|OneToOne)", ann) and not n else ""), field=name, type=typ,
                       length=(re.search(r"\blength\s*=\s*([\d_]+)", a) or [0, ""])[1], notnull="nullable = false" in a or "nullable=false" in a,
                       at=f"{f}:{line(t, x.start(3))}", enum=typ.split(".")[-1] in enums, conv="@Convert" in ann))
    tb = re.search(r'@Table\s*\(\s*(?:name\s*=\s*)?"(\w+)"|@Table\s*\([^)]*?name\s*=\s*"(\w+)"', t)
    classes[m[1]] = dict(file=f, ext=(m[2] or "").split(".")[-1], fields=fs, entity="@Entity" in t, table=(tb[1] or tb[2]) if tb else snake(m[1]))


def fields(c):
    k = classes.get(c)
    return (fields(k["ext"]) + k["fields"]) if k else []


SET = {}
for f, t in SRC.items():
    for m in re.finditer(r"\.set([A-Z]\w*)\s*\(", t): SET.setdefault(m[1], []).append((f, line(t, m.start())))
db = json.load(open(cat, encoding="utf-8"))
tables = {t.get("table") or t["name"]: t for t in db["tables"]}
rows, bad, seen = [], [], set()
for c, k in sorted(classes.items(), key=lambda x: x[1]["table"]):
    if not k["entity"]: continue
    t = tables.get(k["table"])
    if not t: bad.append((k["table"], "", "エンティティはあるがDBに表が無い", k["file"])); continue
    seen.add(k["table"]); have = set()
    cols = {x["name"]: x for x in t["columns"]}
    for x in fields(c):
        d = cols.get(x["col"]); have.add(x["col"])
        if not d: bad.append((k["table"], x["col"], "エンティティにだけある列", x["at"])); continue
        typ = str(d.get("type", ""))
        n = re.search(r"\((\d+)\)", typ)
        if x["length"] and n and "char" in typ and int(x["length"].replace("_", "")) != int(n[1]): bad.append((k["table"], x["col"], f"長さの違い（エンティティ {x['length']}、DB {typ}）", x["at"]))
        nn = d.get("nullable", d.get("null"))
        if nn is not None and x["notnull"] and nn in (True, "YES"): bad.append((k["table"], x["col"], "エンティティはNULL不可、DBは可", x["at"]))
        up = x["field"][0].upper() + x["field"][1:]
        own = re.compile(r"\b" + c + r"\b")
        hit = [f"{f}:{l}" for f, l in SET.get(up, []) if own.search(SRC[f])]
        own_f = SRC[k["file"]]
        hit += [f"{k['file']}:{line(own_f, m.start())}" for m in re.finditer(r"\bthis\." + x["field"] + r"\s*=(?!=)", own_f)]
        rows.append((k["table"], x["col"], typ, c, x["field"], x["type"], "列挙型" if x["enum"] else "変換あり" if x["conv"] else "", x["at"],
                     "、".join(hit[:12]) + (f"、ほか{len(hit) - 12}件" if len(hit) > 12 else "") or "見つからない"))
    for n in cols:
        if n not in have: bad.append((k["table"], n, "DBにだけある列", k["file"]))
for n in sorted(set(tables) - seen): bad.append((n, "", "エンティティの無い表", ""))
upd = []
for f, t in sorted(SRC.items()):
    for m in re.finditer(r'"""(.*?)"""|"((?:[^"\\\n]|\\.)*)"', t, re.S):
        s = re.sub(r"\s+", " ", m[1] or m[2] or "").strip()
        if re.match(r"(?i)(update\s+\w+\s+(\w+\s+)?set\b|delete\s+from\s|insert\s+into\s|truncate\s)", s): upd.append((f"{f}:{line(t, m.start())}", s[:200]))
for name, head, data in (("entity_columns", "表\t列\tDBの型\tエンティティ\t項目\tJavaの型\t種別\t定義箇所\t値を設定している行（名前の一致による候補）", rows),
                         ("entity_mismatch", "表\t列\t内容\t場所", bad), ("entity_updates", "場所\tSQL", upd)):
    with open(os.path.join(out, name + ".tsv"), "w", encoding="utf-8") as o: o.write(head + "\n" + "".join("\t".join(r) + "\n" for r in data))
print(f"エンティティ {sum(k['entity'] for k in classes.values())}、対応した列 {len(rows)}、DBの列 {sum(len(t['columns']) for t in tables.values())}、食い違いの候補 {len(bad)}、更新のSQL {len(upd)}")
