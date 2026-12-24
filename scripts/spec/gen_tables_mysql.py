#!/usr/bin/env python3
"""MySQL・MariaDBのカタログ（information_schemaの写しのJSON）から、テーブル定義書の骨格を作る（SKILL spec-db ステップ2a）。

使い方:
  mysql … -N -B --raw <DB名> < scripts/spec/mysql_catalog.sql > <DB名>.jsonl
  python3 -I scripts/spec/gen_tables_mysql.py <docs> --db <DB名>.jsonl[=<一覧での接頭辞>] … [--from "<定義の取り方の説明>"]
      [--rows <行.json>] [--migrations <DB名>.jsonl=<フォルダ>] … [--models <モデルのあるソースのルート>] [--force] [テーブル名…]
- --db は繰り返せる（DBが複数のシステム）。同じ名前の表が両方のDBにあるときは、一覧の側の名前に接頭辞を付ける（例: システムDB.USERS）。
- --from: 定義をどこから取ったか（例: "マイグレーションを使い捨てのDBで全件流した"。既定は「現行DB」）。文書の定義元の行に出る。
- --rows: 初期データの行。{"<DB名>.jsonlの名前から.jsonlを除いたもの>.<表>": [行, …]} のJSON。件数を§1・§5.5に出す。
- 論理名・種類・使用単位は docs/テーブル一覧.md から取る。接頭辞付きの名前が一覧にあればそちらを使う。
- --migrations: 表・列を定義したマイグレーションを出す（knex等。ファイル名と、引用符の中の名前の一致による推定）。
- --models: Objection.jsのモデルの relationMappings から、FK制約の無い結合を§4の候補に出す。
  また、ソースのどこにも名前が出てこない列と、モデルの宣言（tableName のあるファイル）にしか出てこない列を§6の候補に出す（キャメル形式・スネーク形式・大文字で探す）。
  結合の相手を決める種別の列（XXX_ID に対する XXX_TYPE）があるのに、関係の定義に条件が無い結合には「条件なし・要確認」の印を付ける。
- DBオブジェクト仕様書の骨格は作らない（トリガー・プロシージャ等は、本文に表の名前が出てくるものを§5に候補として出すだけ）。
- 既にある文書は上書きしない（--force で上書き）。候補は機械的な抽出なので、業務上の意味は legacy-analyzer が確かめる。"""
import json, os, re, sys, glob, datetime
A = sys.argv[1:]
if len(A) < 2: raise SystemExit(__doc__)
DOCS = A[0]; FROM, ROWS = "現行DB", None; DBS, MIG, MODELS, FORCE, ONLY = [], {}, None, False, set()
i = 1
while i < len(A):
    if A[i] == "--db": n, _, p = A[i + 1].partition("="); DBS.append((n, p)); i += 2
    elif A[i] == "--migrations": n, _, p = A[i + 1].partition("="); MIG[n] = p; i += 2
    elif A[i] == "--models": MODELS = A[i + 1]; i += 2
    elif A[i] == "--from": FROM = A[i + 1]; i += 2
    elif A[i] == "--rows": ROWS = A[i + 1]; i += 2
    elif A[i] == "--force": FORCE = True; i += 1
    elif A[i].startswith("--"): raise SystemExit(f"不明なオプション: {A[i]}")
    else: ONLY.add(A[i]); i += 1
TODAY = datetime.date.today().isoformat()
KINDS = ("schema", "tables", "columns", "stats", "fk", "triggers", "routines", "views", "events")
stem = lambda p: re.sub(r"\.jsonl$", "", os.path.basename(p))
def load(p):
    d = {k: [] for k in KINDS}
    for no, l in enumerate(open(p, encoding="utf-8"), 1):
        if not l.strip(): continue
        try: x = json.loads(l); d.setdefault(x["k"], []).append(x["r"])
        except (ValueError, KeyError) as e: raise SystemExit(f"{p}:{no} 行がJSONとして読めない（mysqlに -N -B --raw を付けたか確かめる）: {e}")
    if not d.get("server") or not d["tables"] or not d["columns"]: raise SystemExit(f"{p}: サーバの情報・表・列のどれかが無い（途中で止まった出力か、空のDB）")
    return d
ROW = json.load(open(ROWS, encoding="utf-8")) if ROWS else {}
nz = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
esc = lambda s: str(s).replace("|", "\\|").replace("\n", " ")
read = lambda p: open(p, encoding="utf-8", errors="replace").read()

inv = {}
for l in read(f"{DOCS}/テーブル一覧.md").split("\n"):
    c = [x.strip() for x in l.split("|")]
    if len(c) > 8 and re.fullmatch(r"`[^`]+`", c[1]): inv[c[1].strip("`").upper()] = c
def key(t, pre): return f"{pre}.{t}" if pre and f"{pre}.{t}".upper() in inv else t
safe = lambda s: re.sub(r'[\\/:*?"<>|\s]', "", s)
def fname(t, pre):
    k = key(t, pre); iv = inv.get(k.upper()); return f"{k}_{safe(iv[2])}.md" if iv and iv[2] else f"{k}.md"

# ソース・モデルの関係
SRC, REL, words, mwords = {}, [], set(), set()
if MODELS:
    for d, ds, fs in os.walk(MODELS):
        ds[:] = [x for x in ds if x not in ("node_modules", "database", "dist")]
        for f in fs:
            if f.endswith((".ts", ".js", ".tsx")) and ".spec." not in f and ".test." not in f:
                p = os.path.join(d, f); s = read(p); SRC[p] = s
                (mwords if re.search(r"\btableName\b", s) else words).update(nz(w) for w in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", s))
    for p, s in SRC.items():
        # コメントアウトされた関係を拾わない（行番号は変えない）
        s = re.sub(r"(?m)^\s*//.*$", "", re.sub(r"/\*.*?\*/", lambda m: "\n" * m[0].count("\n"), s, flags=re.S))
        for m in re.finditer(r"(\w+):\s*\{\s*relation:\s*(?:Model\.)?(\w+)", s):
            # この関係の終わり（次の関係の始まり）まで
            nx = re.search(r"\n\s*\w+:\s*\{\s*relation:", s[m.end():]); blk = s[m.start(): m.end() + (nx.start() if nx else 1500)]
            blk = re.split(r"\n  \}\n", blk)[0]
            ends = re.findall(r"\b(from|to):\s*[`'\"]([\w]+)\.([\w]+)[`'\"]", blk)
            wh = re.findall(r"where\(\s*['\"]([\w.]+)['\"]\s*,\s*['\"]([\w ]+)['\"]", blk)
            if ends: REL.append((os.path.relpath(p, MODELS), s[:m.start()].count("\n") + 1, m[1], m[2], ends, wh))
out = f"{DOCS}/tables"; os.makedirs(out, exist_ok=True); made = kept = 0; BADREL = set()
# 既にある文書は見出しの物理名で見分ける（ファイル名の前方一致では、ITEMS と ITEMS_ENTRIES のような名前を取り違える）
HAVE = {m[1] for p in glob.glob(glob.escape(out) + "/*.md") for m in [re.match(r"# テーブル定義書: ([\w.]+)", read(p))] if m}
for db, pre in DBS:
    D = load(db); SV = D["server"][0]
    names = {nz(t["table_name"]): t["table_name"] for t in D["tables"]}
    mig = []
    if db in MIG:
        for p in sorted(glob.glob(MIG[db] + "/*")):
            s = read(p); s = re.split(r"exports\.down|export (?:async )?function down|export const down", s)[0]
            # 表ごとに区切る（1つのファイルで複数の表を扱うとき、別の表の列を混ぜない）。区切れない書き方（生SQL等）はファイル全体で見る
            q = lambda x: {nz(y) for y in re.findall(r"['\"`]([\w]+)['\"`]", x)}
            hd = list(re.finditer(r"\.(createTable|alterTable|table|createTableIfNotExists)\(\s*['\"`](\w+)['\"`]", s))
            blk = {}
            for j, m in enumerate(hd):
                blk.setdefault(nz(m[2]), set()).update(q(s[m.end(): hd[j + 1].start() if j + 1 < len(hd) else len(s)]))
            mig.append((os.path.basename(p), blk, q(s)))
    colsof = {}
    for c in D["columns"]: colsof.setdefault(c["table_name"], []).append(c)
    def used(t):
        w = re.compile(rf"(?<![A-Za-z0-9_]){re.escape(t)}(?![A-Za-z0-9_])", re.I)
        return [(lb, sorted(x[n] for x in D[k] if w.search(x.get(b) or ""))) for lb, k, n, b in (("トリガー", "triggers", "trigger_name", "action_statement"), ("プロシージャ・関数", "routines", "routine_name", "routine_definition"),
                                                                                              ("ビュー", "views", "table_name", "view_definition"), ("イベント", "events", "event_name", "event_definition"))]
    for T in D["tables"]:
        t = T["table_name"]
        if re.match(r"knex_|migrations?$", t, re.I) or (ONLY and t not in ONLY and key(t, pre) not in ONLY): continue
        path = f"{out}/{fname(t, pre)}"
        if not FORCE and key(t, pre) in HAVE: kept += 1; continue
        iv = inv.get(key(t, pre).upper(), [""] * 9); cols = colsof[t]; cset = {nz(c["column_name"]): c["column_name"] for c in cols}
        fo = [f for f in D["fk"] if f["table_name"] == t]; fi = [f for f in D["fk"] if f["referenced_table_name"] == t]
        idx = {}
        for s in D["stats"]:
            if s["table_name"] == t: idx.setdefault(s["index_name"], []).append(s)
        ms = [(f, b.get(nz(t), a if not b else set())) for f, b, a in mig if nz(t) in b or (not b and nz(t) in a)]; rows = ROW.get(f"{stem(db)}.{t}", [])
        L = [f"# テーブル定義書: {key(t, pre)}（{iv[2] or '<論理名>'}）", "",
             "- 作成: SKILL `spec-db`（骨格: `scripts/spec/gen_tables_mysql.py`、読み取りの部分: `legacy-analyzer`）", f"- 作成日: {TODAY}",
             f"- 定義元: {FROM}（`{SV['db']}`、{SV['v']}）のカタログ（`scripts/spec/mysql_catalog.sql`、{SV['taken'][:10]}取得）",
             *(["- 定義したマイグレーション: " + ("・".join(f"`{f}`" for f, _ in ms) if ms else "（見つからず）")] if db in MIG else []), "",
             "§2の型・NULL・PK・FK・デフォルト、§3、§4のFKの行は、カタログから機械的に生成した。", "", "## 1. 概要", "",
             f"- 論理名・用途（業務上何を表すか）: {iv[2]}", f"- 種類（業務/マスタ/履歴・ログ/システム）: {iv[3]}",
             f"- 主な利用単位（参照/更新。`docs/テーブル一覧.md`と同じ内容）: 参照 {iv[5] or '（未記入）'}／更新 {iv[6] or '（未記入）'}",
             "- 件数の目安（分かれば）: " + (f"初期データ{len(rows)}件" if rows else f"約{T['table_rows']}件（統計の推定）" if T.get("table_rows") else "不明"),
             f"- 文字の照合順序: `{T['table_collation']}`" + (f"。エンジン {T['engine']}" if T.get("engine") != "InnoDB" else "") + (f"。DBのコメント「{esc(T['table_comment'])}」" if T.get("table_comment") else ""), "", "## 2. 列定義", "",
             "| No | 列物理名 | 論理名 | 型（現行の型のまま） | NULL | PK | FK（参照先） | デフォルト | コード種別（`docs/コード値一覧.md`） | 値の設定元（画面の入力/計算/採番/トリガー/バッチ） | 説明 |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
        for c in cols:
            n = c["column_name"]; note = []; setby = ""
            if "auto_increment" in (c["extra"] or ""): setby = "採番（AUTO_INCREMENT）"
            if "on update" in (c["extra"] or "").lower(): note.append("更新のたびにDBが現在日時を入れる")
            if c.get("generation_expression"): setby = "生成列"; note.append(f"生成列 `{esc(c['generation_expression'])}`")
            if c.get("collation_name") and c["collation_name"] != T["table_collation"]: note.append(f"照合順序 `{c['collation_name']}`（表と違う）")
            if c.get("column_comment"): note.append(f"DBのコメント「{esc(c['column_comment'])}」")
            if ms and len(ms) > 1:
                f1 = next((f for f, w in ms if nz(n) in w), None)
                if f1 and f1 != ms[0][0]: note.append(f"後から追加・変更: `{f1[:14]}`")
            dv = c["column_default"]; dv = "" if dv in (None, "NULL") else f"`{esc(dv)}`"
            fk = "・".join(f"`{f['referenced_table_name']}.{f['referenced_column_name']}`" for f in fo if f["column_name"] == n)
            L.append(f"| {c['ordinal_position']} | `{n}` | | `{c['column_type']}` | {'可' if c['is_nullable'] == 'YES' else '不可'} | {'○' if c['column_key'] == 'PRI' else ''} | {fk} | {dv} | | {setby} | {'。'.join(note)} |")
        L += ["", "## 3. 制約・インデックス", "", "| 名前 | 種類（PK/UNIQUE/FK/CHECK/INDEX） | 対象列 | 内容（参照先・条件・ON DELETE等） |", "|---|---|---|---|"]
        for n, ss in idx.items():
            uq = not int(ss[0]["non_unique"]); k = "PK" if n == "PRIMARY" else "UNIQUE" if uq else "INDEX"
            L.append(f"| `{n}` | {k} | `{', '.join((s['column_name'] or '（式）') + (f"({s['sub_part']})" if s.get('sub_part') else '') for s in ss)}` | {'NULLは何件でも登録できる' if k == 'UNIQUE' and any(s['nullable'] == 'YES' for s in ss) else ''} |")
        for f in fo: L.append(f"| `{f['constraint_name']}` | FK | `{f['column_name']}` | `{f['referenced_table_name']}.{f['referenced_column_name']}`。ON DELETE {f['delete_rule']}・ON UPDATE {f['update_rule']} |")
        L += ["", "## 4. リレーション", "", "| 関連テーブル | 関係（1対多等） | 結合条件 | 備考（FK制約の有無。制約が無くアプリで結合しているだけの場合はその旨） |", "|---|---|---|---|"]
        seen = set()
        for f in fo:
            a, b = (t, f["column_name"]), (f["referenced_table_name"], f["referenced_column_name"]); seen.add(frozenset([(nz(a[0]), nz(a[1])), (nz(b[0]), nz(b[1]))]))
            L.append(f"| `{b[0]}` | 多対1 | `{a[0]}.{a[1]}` = `{b[0]}.{b[1]}` | FK制約あり |")
        for f in fi:
            seen.add(frozenset([(nz(f["table_name"]), nz(f["column_name"])), (nz(t), nz(f["referenced_column_name"]))]))
            L.append(f"| `{f['table_name']}` | 1対多 | `{f['table_name']}.{f['column_name']}` = `{t}.{f['referenced_column_name']}` | FK制約あり |")
        cand = {}
        for p, no, rn, kind, ends, wh in REL:
            pts = [(tb, co) for _, tb, co in ends]
            # from/to を順に2つずつ組にする（through は join.from–through.from、through.to–join.to）
            if len(pts) == 4 and ends[1][0] == "from": pairs = [(pts[0], pts[1]), (pts[2], pts[3])]
            else: pairs = [(pts[j], pts[j + 1]) for j in range(0, len(pts) - 1, 2)]
            for a, b in pairs:
                if nz(t) not in (nz(a[0]), nz(b[0])) or nz(a[0]) not in names or nz(b[0]) not in names: continue
                ng = [f"{x[0]}.{x[1]}" for x in (a, b) if nz(x[1]) not in {nz(c["column_name"]) for c in colsof[names[nz(x[0])]]}]
                if ng: BADREL.add(f"{p}:{no} {rn} … {'・'.join(ng)}"); continue
                k = frozenset([(nz(a[0]), nz(a[1])), (nz(b[0]), nz(b[1]))])
                if k in seen: continue
                me, ot = (a, b) if nz(a[0]) == nz(t) else (b, a)
                cand.setdefault((nz(ot[0]), nz(me[1]), nz(ot[1])), []).append((ot, me, p, no, rn, kind, wh))
        colreal = lambda tb, co: next((c["column_name"] for c in colsof[names[nz(tb)]] if nz(c["column_name"]) == nz(co)), co + "（列なし）")
        # XXX_ID に対する XXX_TYPE（種別の列）。あれば、参照先は種別で変わる
        kindcol = lambda tb, co: next((c["column_name"] for c in colsof[names[nz(tb)]] if re.search(r".id$", nz(co)) and nz(c["column_name"]) == nz(co)[:-2] + "type"), None)
        for _, us in sorted(cand.items()):
            ot, me = us[0][0], us[0][1]; conds = sorted({f"`{x}`=`{y}`" for u in us for x, y in u[6]})
            kc = [f"`{names[nz(x[0])]}.{k}`" for x in (me, ot) for k in [kindcol(*x)] if k]; nocond = [u for u in us if not u[6]] if kc else []
            L.append(f"| `{names[nz(ot[0])]}` | （候補） | `{t}.{colreal(t, me[1])}` = `{names[nz(ot[0])]}.{colreal(*ot)}`" + (f"、条件 {'・'.join(conds[:6])}" if conds else "")
                     + " | 候補（FK制約なし）: " + "・".join(f"`{u[2]}:{u[3]}`（{u[4]}、{u[5]}）" for u in us[:4]) + (f" ほか{len(us) - 4}件" if len(us) > 4 else "") + (f"。条件なし・要確認（種別の列 {'・'.join(kc)} があるのに、関係の定義{len(nocond)}件に条件が無い）" if nocond else "") + " |")
        if not fo and not fi and not cand: L.append("| （なし） | | | FK制約もモデルの関係も見つからない |")
        trg = [x for x in D["triggers"] if x["event_object_table"] == t]
        L += ["", "## 5. DB内ロジック", "", "なし（このDBのカタログに、トリガー・ビュー・ストアドプロシージャ・関数・イベントは1つも無い）。" if not any(D[k] for k in ("triggers", "routines", "views", "events"))
              else "\n".join(f"- トリガー `{x['trigger_name']}`（{x['action_timing']} {x['event_manipulation']}）" for x in trg) + "\n".join(["", *(f"- 候補（本文にこの表の名前が出てくる{lb}）: " + "・".join(f"`{x}`" for x in ns) for lb, ns in used(t) if ns)]) or "このテーブルのトリガーは無い。", "",
              "## 5.5 初期データ（固定の行）", "", f"{len(rows)}件（`{ROWS}`）。行の値と意味は`legacy-analyzer`が書く。" if rows else "なし", "", "## 6. データの特徴・注意点", ""]
        un = [c["column_name"] for c in cols if MODELS and nz(c["column_name"]) not in words | mwords]
        mo = [c["column_name"] for c in cols if MODELS and nz(c["column_name"]) in mwords - words]
        nofk = [c["column_name"] for c in cols if re.search(r"(^|_)ID$", c["column_name"], re.I) and c["column_key"] != "PRI" and c["column_name"] not in {f["column_name"] for f in fo}]
        if un: L.append("- 候補（ソースに名前が出てこない列）: " + "・".join(f"`{x}`" for x in un))
        if mo: L.append("- 候補（モデルの宣言にしか名前が出てこない列。使われているかを確かめる）: " + "・".join(f"`{x}`" for x in mo))
        if nofk: L.append("- 候補（番号の列だがFK制約が無い）: " + "・".join(f"`{x}`" for x in nofk))
        L += ["- 論理削除の列と扱い、履歴の持ち方（世代管理）:", "- 列の使われ方が定義と食い違うもの:", "- 現行DB固有の挙動への依存（ルールID。`docs/rules/db/mysql.md`）:", "",
              "## 7. 未確定事項", "", "- [ ]", "", "## 改訂履歴", "", "| 日付 | 種類（初版/訂正/改訂） | 変更ID | 内容（章・項目） | 記入者 |", "|---|---|---|---|---|", f"| {TODAY} | 骨格 | — | カタログから生成 | `gen_tables_mysql.py` |", ""]
        open(path, "w", encoding="utf-8").write("\n".join(L)); made += 1
print(f"作成 {made}件、既にあるので残した {kept}件")
if BADREL: print("警告: モデルの関係が、DBに無い列を指している（候補に出していない。使われているかを確かめる）:\n  " + "\n  ".join(sorted(BADREL)))
