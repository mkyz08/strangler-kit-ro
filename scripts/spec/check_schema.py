#!/usr/bin/env python3
"""テーブル定義書（docs/tables/*.md の §2 列定義・§3 制約・インデックス）を、実際に作ったDB（PostgreSQL）と突き合わせる。

使い方: python3 -I scripts/spec/check_schema.py <docsディレクトリ> <出力md> [psqlの接続文字列] [--notes <読み方のmd>]
  接続文字列を省くと環境変数 TARGET_DB_URL（psqlの接続文字列）を使う。どちらも無ければ止まる（接続先をスクリプトに書かない）。
  --notes: プロジェクトで原因が分かった食い違いの説明（Markdownの箇条書き）を「0. 読み方」に入れる。
出力: 型の変換の対応表（定義書の型 → PostgreSQLの型。件数）、列の過不足、NULL可否の食い違い、定義書にあってDBに無い索引・制約。
DBへは psql（-A -F）で問い合わせるだけで、書き込まない。
使い道: (1) DDLが現行DB製品の構文でない場合（DolibarrはMySQLの構文のDDLを実行時にPostgreSQLへ変換する）に、骨格（gen_tables_dolibarr.py）の型と
実際の型を突き合わせる。(2) カタログから作った骨格（gen_tables_pg.py）と、別の環境のDB（本番と同じ版のテスト環境等）の定義の差を調べる。
テーブル定義書のファイル名は <テーブル物理名>[_<論理名>].md（public以外のスキーマは <スキーマ>.<テーブル>）。
"""
import collections
import glob
import os
import re
import subprocess
import sys


def psql(conn, sql):
    out = subprocess.run(["psql", conn, "-At", "-F", "\t", "-c", sql], check=True, capture_output=True, text=True).stdout
    return [l.split("\t") for l in out.splitlines() if l]


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def parse_doc(path):
    """§2 の列（名前・型・NULL）と §3 の索引・制約（名前・種類）を読む"""
    cols, idx, sec = [], [], None
    for line in open(path, encoding="utf-8"):
        if line.startswith("## "):
            sec = line[3:5]
            continue
        if not line.startswith("|") or line.startswith("|---") or line.startswith("| No ") or line.startswith("| 名前"):
            continue
        c = cells(line)
        if sec == "2." and len(c) >= 5 and c[1].startswith("`"):
            cols.append((c[1].strip("`"), c[3].strip("`"), c[4]))
        elif sec == "3." and len(c) >= 2 and c[0].startswith("`"):
            m = re.match(r"`([^`]+)`", c[0])
            if m:
                idx.append((m.group(1), c[1]))
    return cols, idx


QN = "case when n.nspname = 'public' then c.relname else n.nspname || '.' || c.relname end"
SCHEMAS = "n.nspname not in ('pg_catalog', 'information_schema', 'pg_toast') and n.nspname not like 'pg_temp%' and n.nspname not like 'pg_toast_temp%'"


def main():
    args = sys.argv[1:]
    notes = None
    if "--notes" in args:
        i = args.index("--notes"); notes = args[i + 1]; del args[i:i + 2]
    if len(args) < 2: raise SystemExit(__doc__)
    docs, outp = args[0], args[1]
    conn = args[2] if len(args) > 2 else os.environ.get("TARGET_DB_URL")
    if not conn: raise SystemExit("接続文字列を引数か環境変数 TARGET_DB_URL で指定してください（テスト用のDBに限る）")
    dbcols = collections.defaultdict(dict)
    for t, c, typ, nullable in psql(conn, f"""
        select {QN}, a.attname, format_type(a.atttypid, a.atttypmod), case when a.attnotnull then 'NO' else 'YES' end
        from pg_attribute a join pg_class c on c.oid = a.attrelid join pg_namespace n on n.oid = c.relnamespace
        where {SCHEMAS} and c.relkind in ('r', 'p', 'f') and a.attnum > 0 and not a.attisdropped"""):
        dbcols[t][c] = (typ, nullable)
    dbidx = collections.defaultdict(set)
    for t, name in psql(conn, f"""select {QN}, i.relname from pg_index x join pg_class c on c.oid = x.indrelid
                                 join pg_class i on i.oid = x.indexrelid join pg_namespace n on n.oid = c.relnamespace where {SCHEMAS}"""):
        dbidx[t].add(name)
    for t, name in psql(conn, f"""select {QN}, k.conname from pg_constraint k join pg_class c on c.oid = k.conrelid
                                 join pg_namespace n on n.oid = c.relnamespace where {SCHEMAS}"""):
        dbidx[t].add(name)
    owner = {}
    for t, names in dbidx.items():
        for n in names:
            owner.setdefault(n, t)

    typemap = collections.Counter()
    missing_tbl, col_diff, null_diff, idx_missing = [], [], [], []
    files = sorted(glob.glob(os.path.join(docs, "tables", "*.md")))

    def table_of(f):
        """ファイル名から物理名を取る。<物理名>_<論理名> の論理名は、ASCIIでない文字で始まる最初の「_」以降とみなす
        （物理名自体が _ を含むため。DBにある名前との前方一致は、DBに無い表を別の表と取り違えるので使わない）。"""
        b = os.path.basename(f)[:-3]
        return re.split(r"_(?=[^\x00-\x7f])", b, maxsplit=1)[0]

    for f in files:
        t = table_of(f)
        cols, idx = parse_doc(f)
        if t not in dbcols:
            missing_tbl.append(t)
            continue
        db = dbcols[t]
        names = {c[0] for c in cols}
        for n, typ, nl in cols:
            if n not in db:
                col_diff.append((t, n, "定義書にあってDBに無い"))
                continue
            pgtyp, pgnull = db[n]
            typemap[(re.sub(r"\s+", " ", typ.lower()), pgtyp)] += 1
            if (nl == "不可") != (pgnull == "NO"):
                null_diff.append((t, n, nl, "不可" if pgnull == "NO" else "可"))
        for n in db:
            if n not in names:
                col_diff.append((t, n, "DBにあって定義書に無い"))
        for name, kind in idx:
            if kind.startswith("PK") or name.startswith("（"):
                continue
            if name not in dbidx[t]:
                other = owner.get(name)
                idx_missing.append((t, name, kind, f"同名の索引が`{other}`にある（名前の重複で作成に失敗）" if other else "DBに無い"))

    L = ["# テーブル定義書とPostgreSQLの突き合わせ", "",
         f"- 生成: `scripts/spec/check_schema.py`（テスト環境のDB。定義書{len(files)}件）",
         f"- 再生成: `python3 -I scripts/spec/check_schema.py {docs} {outp}{' --notes ' + notes if notes else ''}`（接続先は TARGET_DB_URL）", "",
         "## 0. 読み方", ""]
    if notes:
        L += open(notes, encoding="utf-8").read().rstrip("\n").splitlines()
    else:
        L += ["- 食い違いの原因が分かったら、説明を箇条書きのファイルにして `--notes` で渡す（再生成で消えないように）。",
              "- §1 DBに無いテーブル: テスト環境で作られていない表（有効にしていない機能の表等）か、定義書のファイル名が物理名で始まっていないもの。",
              "- §2 索引の欠落: PostgreSQLは索引名がスキーマ内で一意のため、別の表と同じ名前の索引は作成に失敗する（作成のエラーを無視する導入手順に注意）。"]
    L += ["", "## 1. 定義書にあってDBに無いテーブル", ""]
    L += [f"- `{t}`" for t in missing_tbl] or ["（なし）"]
    L += ["", "## 2. 索引・制約で、定義書にあってDBに無いもの", "", "| テーブル | 名前 | 種類 | 状況 |", "|---|---|---|---|"]
    L += [f"| `{a}` | `{b}` | {c} | {d} |" for a, b, c, d in idx_missing] or ["| （なし） | | | |"]
    L += ["", "## 3. 列の過不足", "", "| テーブル | 列 | 状況 |", "|---|---|---|"]
    L += [f"| `{a}` | `{b}` | {c} |" for a, b, c in col_diff] or ["| （なし） | | |"]
    L += ["", "## 4. NULL可否の食い違い", "", "| テーブル | 列 | 定義書 | DB |", "|---|---|---|---|"]
    L += [f"| `{a}` | `{b}` | {c} | {d} |" for a, b, c, d in null_diff] or ["| （なし） | | | |"]
    L += ["", "## 5. 型の変換（定義書の型 → PostgreSQLで作られた型）", "",
          "定義書の型がDDL（他のDB製品の構文）のままの場合、PostgreSQLでの実際の型はこの表で引く。左右が同じ組は差が無い。", "",
          "| 定義書の型 | PostgreSQLの型 | 列数 |", "|---|---|---|"]
    L += [f"| `{a}` | `{b}` | {n} |" for (a, b), n in sorted(typemap.items())]
    open(outp, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print(f"テーブル{len(files)}件: DBに無いテーブル{len(missing_tbl)}・索引の欠落{len(idx_missing)}・列の過不足{len(col_diff)}・NULLの食い違い{len(null_diff)}・型の組{len(typemap)}")


if __name__ == "__main__":
    main()
