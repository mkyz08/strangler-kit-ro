#!/usr/bin/env python3
"""棚卸し: PHP（入口ファイル＋ページクラス＋テンプレート。EC-CUBE 2型）の規模と仕様単位の候補を数える。

使い方: python3 -I scripts/inventory/php_pageclass.py <legacyのルート（html/とdata/の親）> <出力ディレクトリ>
ガイド: docs/rules/inventory/php_pageclass.md
出力（TSV・テキスト）: entries.tsv（URLの入口）・tables.tsv（テーブル×ファイル）・outputs.txt（帳票の候補）・
external.txt（外部連携の候補）・summary.txt（件数）
"""
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

if len(sys.argv) != 3:
    sys.exit(__doc__)
ROOT, OUT = Path(sys.argv[1]), Path(sys.argv[2])
HTML, CLS = ROOT / "html", ROOT / "data/class"
if not HTML.is_dir() or not CLS.is_dir():
    sys.exit(f"html/ と data/class/ が見つからない: {ROOT}")
OUT.mkdir(parents=True, exist_ok=True)


def read(p):
    return p.read_text(encoding="utf-8", errors="replace")


def strip_comments(t):
    # 行数を保ったまま、ブロックコメントと行頭の // を消す（使用テーブル等の誤検出を防ぐ）
    t = re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group().count("\n"), t, flags=re.S)
    return re.sub(r"(?m)^\s*(//|#).*$", "", t)


SRC = {p: strip_comments(read(p)) for p in CLS.rglob("*.php")}
BY_CLASS = {p.stem: p for p in SRC}
EXT = ROOT / "data/class_extends"

# DDLからテーブル名（実在するテーブルだけを数える）
DDL = {}
for p in sorted((HTML / "install/sql").glob("create_table_*.sql")):
    DDL[p.stem.replace("create_table_", "")] = {
        m.lower() for m in re.findall(r"(?im)^\s*create table (?:if not exists )?[`\"]?(\w+)", read(p))}
TABLES = set().union(*DDL.values()) if DDL else set()

# 公開側の画面名はDBの初期データ（ページレイアウト）にある
PAGE_NAME = {}
for p in (HTML / "install/sql").glob("insert_data.sql"):
    for m in re.finditer(r"INSERT INTO dtb_pagelayout [^\n]*VALUES \((\d+), \d+, '([^']*)', '([^']*)'", read(p)):
        if m.group(1) == "10":  # PC
            PAGE_NAME[m.group(3)] = m.group(2)


def tables_in(t):
    return sorted(set(re.findall(r"\b[dm]tb_\w+", t)) & TABLES)


def writes_in(t):
    """クエリクラスの insert/update/delete の第1引数が文字列か、直前に代入した変数のものだけを拾う"""
    r = defaultdict(set)
    var = dict(re.findall(r"\$(\w+)\s*=\s*['\"]([dm]tb_\w+)['\"]", t))
    for op, mark in (("insert", "C"), ("update", "U"), ("delete", "D")):
        for a, b in re.findall(r"->" + op + r"\(\s*(?:['\"]([dm]tb_\w+)['\"]|\$(\w+))", t):
            name = a or var.get(b)
            if name in TABLES:
                r[name].add(mark)
    for op, name in re.findall(r"(?i)\b(insert into|update|delete from)\s+([dm]tb_\w+)", t):
        if name in TABLES:
            r[name].add({"i": "C", "u": "U", "d": "D"}[op[0].lower()])
    return r


rows, kinds = [], Counter()
for f in sorted(HTML.rglob("*.php")):
    rel = f.relative_to(HTML).as_posix()
    if rel.startswith("install/") and rel != "install/index.php":
        continue
    t = strip_comments(read(f))
    news = re.findall(r"new\s+(\w+)", t)
    cls = next((c for c in news if c.startswith("LC_Page")), next((c for c in news if c.startswith("SC_Batch")), ""))
    base = cls[:-3] if cls.endswith("_Ex") else cls
    body = SRC.get(BY_CLASS.get(base), "")
    kind = ("batch" if base.startswith("SC_Batch") else "admin" if rel.startswith("admin/") else "front") if cls else "other"
    if cls and rel.startswith("frontparts/bloc/"):
        kind = "bloc"
    if cls and rel.startswith("api/"):
        kind = "api"
    kinds[kind] += 1
    get = lambda k: next(iter(re.findall(r"\$this->" + k + r"\s*=\s*'([^']+)'", body)), "")
    title = get("tpl_subtitle") or get("tpl_title") or PAGE_NAME.get(rel, "")
    modes = [m for m in dict.fromkeys(re.findall(r"case\s+'([\w-]+)'\s*:", body))]
    if not modes:
        modes = list(dict.fromkeys(re.findall(r"getMode\(\)\s*===?\s*'([\w-]+)'", body)))
    w = writes_in(body)
    rows.append([kind, rel, base, str(body.count("\n")), title, get("tpl_mainpage"), ",".join(modes),
                 ",".join(tables_in(body)), ",".join(f"{k}({''.join(sorted(v, key='CUD'.index))})" for k, v in sorted(w.items()))])
hdr = ["kind", "url", "class", "lines", "title", "template", "modes", "tables", "writes"]
(OUT / "entries.tsv").write_text("\n".join("\t".join(r) for r in [hdr] + rows) + "\n", encoding="utf-8")

used = {r[2] for r in rows}
noentry = sorted(c for c in BY_CLASS if c.startswith("LC_Page") and c not in used)

tab = defaultdict(list)
for p, t in SRC.items():
    w = writes_in(t)
    for n in tables_in(t):
        tab[n].append(p.stem + (f"({''.join(sorted(w[n], key='CUD'.index))})" if n in w else ""))
(OUT / "tables.tsv").write_text("".join(f"{n}\t{', '.join(sorted(tab[n]))}\n" for n in sorted(TABLES)), encoding="utf-8")


def grep(pat, dst):
    hits = [f"{p.relative_to(ROOT)}:{i}: {l.strip()[:160]}" for p, t in sorted(SRC.items())
            for i, l in enumerate(t.split("\n"), 1) if re.search(pat, l)]
    (OUT / dst).write_text("\n".join(hits) + "\n", encoding="utf-8")
    return len(hits)


n_out = grep(r"Content-Disposition|fputcsv\(|->sfDownloadCsv|new SC_Fpdf|->sfDownloadCsvFromSql", "outputs.txt")
n_ext = grep(r"new HTTP_Request|curl_init|fsockopen|new Client\(|GuzzleHttp|SoapClient|stream_context|ftp_connect|Mail::factory|https?://(?!www\.w3|www\.sitemaps)", "external.txt")
untitled = [r[1] for r in rows if r[0] in ("admin", "front") and not r[4]]
S = [f"URLの入口: {len(rows)}（" + "・".join(f"{k} {v}" for k, v in sorted(kinds.items())) + "）",
     f"ページクラス: {sum(c.startswith('LC_Page') for c in BY_CLASS)}（入口から直接使われない: {len(noentry)}）",
     *("  " + c for c in noentry),
     f"バッチのクラス: {sum(c.startswith('SC_Batch') for c in BY_CLASS)}",
     "テーブル（DDL）: " + "・".join(f"{k} {len(v)}" for k, v in DDL.items()),
     "  製品により有無が違うテーブル: " + (", ".join(sorted(TABLES - set.intersection(*DDL.values()))) if DDL else ""),
     f"クラスから使われないテーブル: {', '.join(n for n in sorted(TABLES) if n not in tab) or 'なし'}",
     f"出力の候補（行）: {n_out} / 外部呼び出しの候補（行）: {n_ext}",
     f"題名を機械で取れなかった入口: {', '.join(untitled) or 'なし'}"]
(OUT / "summary.txt").write_text("\n".join(S) + "\n", encoding="utf-8")
print("\n".join(S))
