#!/usr/bin/env python3
"""テーブル定義書の骨格（DDLから機械的に書ける部分）を生成する。Dolibarr型（install/mysql/tables/llx_*.sql と *.key.sql、
install/pgsql/functions/*.sql）向け。
使い方: python3 -I scripts/spec/gen_tables_dolibarr.py <installのディレクトリ> <docsのディレクトリ> [--force] [テーブル名…]
- 既にある定義書は上書きしない（--force で上書き）。サブエージェントが書いた部分を消さないため。
- 機械的に書くもの: §1の論理名・種類・利用単位（docs/テーブル一覧.md から）、§2の列名・型・NULL・PK・FK・既定値・DDLのコメント、
  §3の制約・索引、§4のFKによるリレーション（参照する側・される側）、§5のPostgreSQLのトリガー。
- 書かないもの（サブエージェント）: 論理名（列）、コード種別、値の設定元、§5の処理内容の確認、§6、FKの無い結合。"""
import re, sys, os, glob, datetime
INST, DOCS = sys.argv[1], sys.argv[2]
args = sys.argv[3:]; FORCE = "--force" in args; ONLY = {a for a in args if not a.startswith("--")}
TDIR = os.path.join(INST, "mysql", "tables"); OUT = os.path.join(DOCS, "tables"); os.makedirs(OUT, exist_ok=True)
rel = lambda p: "htdocs/" + os.path.relpath(p, os.path.dirname(INST)).replace(os.sep, "/")
esc = lambda s: s.replace("|", "\\|").strip()

def split_cols(body):
    out, depth, cur = [], 0, ""
    for ch in body:
        if ch == "(": depth += 1
        if ch == ")": depth -= 1
        if ch == "," and depth == 0: out.append(cur); cur = ""
        else: cur += ch
    out.append(cur); return out

tables, keys, fks_in, trig = {}, {}, {}, {}
for p in sorted(glob.glob(os.path.join(TDIR, "llx_*.sql"))):
    if p.endswith(".key.sql"): continue
    raw = open(p, encoding="utf-8", errors="replace").read()
    m = re.search(r"create\s+table\s+(?:if\s+not\s+exists\s+)?(\w+)\s*\((.*)\)\s*(ENGINE[^;]*)?;", raw, re.I | re.S)
    if not m: continue
    t = m.group(1); start_line = raw[:m.start()].count("\n") + 1
    # 行ごとのコメントを列に対応させる
    lines = m.group(2).split("\n"); body, comments = "", {}
    for ln in lines:
        code, _, cm = ln.partition("--")
        body += code + "\n"
        cname = re.match(r"\s*(\w+)\s", code)
        if cname and cm.strip(): comments[cname.group(1).lower()] = cm.strip()
    cols, pks, inline = [], [], []
    for c in split_cols(body):
        c = " ".join(c.split())
        if not c: continue
        mm = re.match(r"(\w+)\s+(.*)", c)
        if not mm: continue
        name, rest = mm.group(1), mm.group(2)
        if name.upper() in ("PRIMARY", "UNIQUE", "KEY", "INDEX", "CONSTRAINT", "FOREIGN"):
            inline.append(c); 
            pk = re.match(r"PRIMARY KEY\s*\(([^)]*)\)", c, re.I)
            if pk: pks += [x.strip() for x in pk.group(1).split(",")]
            continue
        tm = re.match(r"((?:\w+)(?:\s*\([^)]*\))?(?:\s+unsigned)?)", rest, re.I); typ = tm.group(1) if tm else rest
        nn = "NOT NULL" if re.search(r"\bNOT NULL\b", rest, re.I) else ("PK" if re.search(r"PRIMARY KEY", rest, re.I) else "可")
        dm = re.search(r"\bdefault\s+('(?:[^']*)'|\S+)", rest, re.I); dflt = dm.group(1) if dm else ""
        if re.search(r"ON UPDATE CURRENT_TIMESTAMP", rest, re.I): dflt += "（更新時 CURRENT_TIMESTAMP）"
        if re.search(r"AUTO_INCREMENT", rest, re.I): dflt = "AUTO_INCREMENT"
        if re.search(r"PRIMARY KEY", rest, re.I): pks.append(name); nn = "NOT NULL"
        cols.append([name, typ, nn, dflt, comments.get(name.lower(), "")])
    tables[t] = {"file": p, "line": start_line, "cols": cols, "pks": pks, "inline": inline}

for p in sorted(glob.glob(os.path.join(TDIR, "llx_*.key.sql"))):
    for i, ln in enumerate(open(p, encoding="utf-8", errors="replace"), 1):
        ln = ln.split("--")[0].strip()
        m = re.match(r"ALTER TABLE\s+(\w+)\s+ADD\s+(.*?);?$", ln, re.I)
        if not m: continue
        t, rest = m.group(1), m.group(2)
        ref = f"`{rel(p)}:{i}`"
        fk = re.match(r"CONSTRAINT\s+(\w+)\s+FOREIGN KEY\s*\(([^)]*)\)\s*REFERENCES\s+(\w+)\s*\(([^)]*)\)(.*)", rest, re.I)
        if fk:
            name, c, rt, rc, opt = fk.groups()
            keys.setdefault(t, []).append((name, "FK", c.strip(), f"{rt}({rc.strip()}){(' ' + opt.strip()) if opt.strip() else ''}", ref))
            fks_in.setdefault(rt, []).append((t, c.strip(), rc.strip(), name))
            continue
        ix = re.match(r"(UNIQUE INDEX|UNIQUE KEY|UNIQUE|INDEX|KEY|PRIMARY KEY)\s*(\w+)?\s*\(([^)]*)\)", rest, re.I)
        if ix:
            kind = {"PRIMARY KEY": "PK"}.get(ix.group(1).upper(), "UNIQUE" if "UNIQUE" in ix.group(1).upper() else "INDEX")
            keys.setdefault(t, []).append((ix.group(2) or "", kind, ix.group(3).strip(), "", ref))
            if kind == "PK": tables.get(t, {}).setdefault("pks", []).extend(x.strip() for x in ix.group(3).split(","))

for p in sorted(glob.glob(os.path.join(INST, "pgsql", "functions", "*.sql"))):
    for i, ln in enumerate(open(p, encoding="utf-8", errors="replace"), 1):
        m = re.match(r"\s*CREATE TRIGGER\s+(\w+)\s+(.*?)\s+ON\s+(\w+)\s+(.*?)EXECUTE PROCEDURE\s+(\w+)", ln, re.I)
        if m: trig.setdefault(m.group(3), []).append((m.group(1), m.group(2), m.group(5), f"`{rel(p)}:{i}`"))

# テーブル一覧から論理名・種類・使用単位
inv = {}
ip = os.path.join(DOCS, "テーブル一覧.md")
if os.path.exists(ip):
    for ln in open(ip, encoding="utf-8"):
        if ln.startswith("| `llx_"):
            c = [x.strip() for x in ln.strip().strip("|").split("|")]
            inv[c[0].strip("`")] = c

today = datetime.date.today().isoformat(); made = skipped = 0
for t, d in sorted(tables.items()):
    if ONLY and t not in ONLY: continue
    path = os.path.join(OUT, f"{t}.md")
    if os.path.exists(path) and not FORCE: skipped += 1; continue
    iv = inv.get(t, ["", "", "", "", "", ""]); lname = iv[1] or "（未記入）"
    fkcol = {}
    for name, kind, c, target, ref in keys.get(t, []):
        if kind == "FK": fkcol[c] = target
    L = [f"# テーブル定義書: {t}（{lname}）", "",
         f"- 作成: SKILL `spec-db`（骨格: `scripts/spec/gen_tables_dolibarr.py`、{today}。値の設定元・コード種別・§5の確認・§6: `legacy-analyzer`）",
         f"- 作成日: {today}",
         f"- 定義元: `{rel(d['file'])}:{d['line']}`（MySQLの構文のDDL）、索引・制約は`*.key.sql`、トリガーは`htdocs/install/pgsql/functions/`",
         "", "現行DBのテーブルの定義と使われ方を記述する。定義の正本は現行のDDL（または現行DB）であり、本書はその読み取りと、",
         "アプリ・DB内ロジックからの使われ方を加えたもの。DDLが無く、SQL・エンティティから推定した項目は「推定」と明記する。", "",
         "> **型の注記**: 型はDDL（MySQLの構文）のまま。PostgreSQLではドライバが実行時に変換して作る（`docs/02_共通機能仕様書.md` §14）。",
         "> 実際のPostgreSQLの型は、`setup-test-env`で作る環境の`pg_dump --schema-only`と突き合わせて確かめる（§7）。", "",
         "## 1. 概要", "",
         f"- 論理名・用途（業務上何を表すか）: {lname}",
         f"- 種類（業務/マスタ/履歴・ログ/システム）: {iv[2] or '（未記入）'}",
         f"- 主な利用単位（参照/更新。`docs/テーブル一覧.md`と同じ内容）: 参照 {iv[4] or 'なし'} / 更新 {iv[5] or 'なし'}",
         "- 件数の目安（分かれば）: 未調査", "",
         "## 2. 列定義", "",
         "| No | 列物理名 | 論理名 | 型（現行の型のまま。長さ・精度・単位（BYTE/CHAR）を含む） | NULL | PK | FK（参照先） | デフォルト | コード種別（`docs/コード値一覧.md`） | 値の設定元（画面の入力/計算/採番/トリガー/バッチ） | 説明 |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for i, (n, typ, nn, dflt, cm) in enumerate(d["cols"], 1):
        pk = "○" if n in d["pks"] else ""
        L.append(f"| {i} | `{n}` | | `{esc(typ)}` | {'不可' if nn=='NOT NULL' else '可'} | {pk} | {esc(fkcol.get(n, ''))} | {esc(dflt)} | | 未調査 | {('DDLのコメント: ' + esc(cm)) if cm else ''} |")
    L += ["", "## 3. 制約・インデックス", "", "| 名前 | 種類（PK/UNIQUE/FK/CHECK/INDEX） | 対象列 | 内容（参照先・条件・ON DELETE等） |", "|---|---|---|---|"]
    if d["pks"] and not any(k[1] == "PK" for k in keys.get(t, [])):
        L.append(f"| （主キー） | PK | {', '.join(d['pks'])} | `{rel(d['file'])}:{d['line']}` |")
    for c in d["inline"]:
        if not c.upper().startswith("PRIMARY"): L.append(f"| （表の定義内） | {c.split()[0].upper()} | | `{esc(c)}` |")
    for name, kind, c, target, ref in keys.get(t, []):
        L.append(f"| `{name}` | {kind} | {c} | {esc(target)}{'。' if target else ''}{ref} |")
    L += ["", "## 4. リレーション", "", "| 関連テーブル | 関係（1対多等） | 結合条件 | 備考（FK制約の有無。制約が無くアプリで結合しているだけの場合はその旨） |", "|---|---|---|---|"]
    for name, kind, c, target, ref in keys.get(t, []):
        if kind == "FK":
            rt = target.split("(")[0]; rc = target.split("(")[1].split(")")[0]
            L.append(f"| `{rt}` | 多対1（本表が参照する） | `{t}.{c}` = `{rt}.{rc}` | FK制約あり（`{name}`） |")
    for st, c, rc, name in sorted(fks_in.get(t, [])):
        L.append(f"| `{st}` | 1対多（本表が参照される） | `{st}.{c}` = `{t}.{rc}` | FK制約あり（`{name}`） |")
    L.append("| （FK制約の無い結合） | | | 未調査（アプリのSQLから`legacy-analyzer`が補う） |")
    L += ["", "## 5. DB内ロジック", "", "このテーブルに設定されたトリガー、このテーブルを更新するストアドプロシージャ・DBジョブ。詳細は`docs/db_objects/`の", "各文書を参照する。", "",
          "| 種類 | 名前 | 処理内容の要約 | 詳細 |", "|---|---|---|---|"]
    for name, when, fn, ref in trig.get(t, []):
        L.append(f"| トリガー（PostgreSQL） | `{name}`（{when}、関数`{fn}`） | " + ("更新時に`tms`を現在時刻にする" if fn == "update_modified_column_tms" else "未調査") + f" | {ref}、`docs/db_objects/{fn}.md` |")
    if not trig.get(t): L.append("| （なし） | | DDL・`install/pgsql/functions/`にこの表のトリガーは無い | |")
    L += ["", "## 6. データの特徴・注意点", "", "- 論理削除の列と扱い、履歴の持ち方（世代管理）: 未調査",
          "- 列の使われ方がDDLの定義と食い違うもの（文字型に数値・日付を入れている、使われていない列、用途が途中で変わった列）: 未調査",
          "- 現行DB固有の挙動への依存（ルールID。例: `ORA-01`空文字=NULL、`ORA-10`DATE型の時刻部分）: 未調査", "",
          "## 7. 未確定事項", "", "- [ ] PostgreSQLでの実際の型・既定値・索引（`pg_dump --schema-only`との突き合わせ。`setup-test-env`の後）", "",
          "## 改訂履歴", "",
          "本書の変更の記録。「訂正」はテスト・レビューで見つかった記述の誤りを直したもの（現行システムは変わっていない）、",
          "「改訂」は改修で現行システムの挙動が変わったのに合わせて直したもの。どちらも本文の該当箇所に",
          "「（訂正 YYYY-MM-DD: TC-…で判明。旧: …）」「〔改修NNN〕」（NNN は下の表の変更IDの番号。日付と変更の名前は表で引く。改訂の旧い記述は本文に残さない。その変更の`spec.md`の「変更前」とgitに残る）と注記する",
          "（改修の進め方は`docs/rules/modification_with_speckit.md`）。", "",
          "| 日付 | 種類（初版/訂正/改訂） | 変更ID（改訂の場合。Spec Kitの`specs/NNN-<変更名>/`等） | 内容（章・項目） | 関連するテストケース | 記入者 |",
          "|---|---|---|---|---|---|", f"| {today} | 初版 | | 骨格（DDLから生成） | | `scripts/spec/gen_tables_dolibarr.py` |", ""]
    open(path, "w", encoding="utf-8").write("\n".join(L)); made += 1
print(f"tables={len(tables)} made={made} skipped={skipped} out={OUT}")
