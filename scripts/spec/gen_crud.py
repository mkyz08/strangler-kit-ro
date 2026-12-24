#!/usr/bin/env python3
"""CRUD図（テーブル×単位）を docs/テーブル一覧.md と docs/仕様単位一覧.md から生成する。
使い方: python3 -I scripts/spec/gen_crud.py [docsのディレクトリ（既定: docs）]
出力:   <docs>/crud/00_全体.md（テーブル×まとまり）、<docs>/crud/<まとまりID>.md（テーブル×単位）
まとまり: <docs>/crud/groups.tsv（任意。「まとまりID<TAB>名前<TAB>単位ID（空白区切り）」）。無ければサブシステムごと。
正本は テーブル一覧.md の「使用単位（参照）」「使用単位（更新）」の2列。CRUD図は手で編集しない（docs/rules/crud_matrix.md）。"""
import re, sys, os, datetime
D = sys.argv[1] if len(sys.argv) > 1 else "docs"
OUT = os.path.join(D, "crud")
ID = re.compile(r"(SCR|BAT|RPT|IF)-(\d{3})(?:\(([CUD]+)\))?")
def cells(line): return [c.strip() for c in line.strip().strip("|").split("|")]

def parse_ids(text, default_ops):
    """'SCR-088・069・084' や 'SCR-067(C)・SCR-082(CU)' を {ID: ops} にする。ID以外の記述は残りとして返す。"""
    res, rest, prefix = {}, [], None
    for part in re.split(r"[・、,，]\s*", text):
        part = part.strip()
        if not part: continue
        rg = re.fullmatch(r"(?:(SCR|BAT|RPT|IF)-)?(\d{3})[〜~～-](?:(?:SCR|BAT|RPT|IF)-)?(\d{3})(?:\(([CUD]+)\))?", part.split("（")[0].strip())
        if rg and (rg.group(1) or prefix):
            prefix = rg.group(1) or prefix; ops = rg.group(4) or default_ops
            for n in range(int(rg.group(2)), int(rg.group(3)) + 1):
                uid = f"{prefix}-{n:03d}"
                res[uid] = "".join(sorted(set(res.get(uid, "") + ops), key="CRUD".index))
            continue
        m = ID.fullmatch(part.split("（")[0].strip())
        if m:
            prefix = m.group(1); uid = f"{m.group(1)}-{m.group(2)}"; ops = m.group(3) or default_ops
        else:
            m2 = re.fullmatch(r"(\d{3})(?:\(([CUD]+)\))?", part)
            if m2 and prefix:
                uid = f"{prefix}-{m2.group(1)}"; ops = m2.group(2) or default_ops
            else:
                rest.append(part); continue
        res[uid] = "".join(sorted(set(res.get(uid, "") + ops), key="CRUD".index))
    return res, rest

# 単位
units, order = {}, []
for line in open(os.path.join(D, "仕様単位一覧.md"), encoding="utf-8"):
    c = cells(line)
    if len(c) > 9 and ID.fullmatch(c[0]) and c[1] in ("画面", "バッチ", "帳票", "外部連携"):
        units[c[0]] = {"name": c[2], "sub": c[3], "status": c[9]}; order.append(c[0])
    elif len(c) > 3 and c[0].startswith("IF-") and ID.fullmatch(c[0]) and c[0] not in units:
        units[c[0]] = {"name": c[1], "sub": "", "status": ""}  # 外部連携一覧（まとまりには入れない）

# テーブル
tables, notes, common = {}, {}, {}
hdr = None
for line in open(os.path.join(D, "テーブル一覧.md"), encoding="utf-8"):
    c = cells(line)
    if c and c[0] == "テーブル" and "使用単位（参照）" in c:
        hdr = {k: i for i, k in enumerate(c)}; continue
    if line.startswith("## ") and hdr: 
        if "テーブル一覧" not in line: hdr = None
        continue
    if not hdr or not line.startswith("|") or not c or not c[0].strip("`") or set(c[0]) <= set("-: "): continue
    t = c[0].strip("`"); m = {}
    r, rr = parse_ids(c[hdr["使用単位（参照）"]], "R")
    u, ru = parse_ids(c[hdr["使用単位（更新）"]], "U")
    for k, v in list(r.items()) + list(u.items()):
        m[k] = "".join(sorted(set(m.get(k, "") + v), key="CRUD".index))
    if m: tables[t] = (c[1], m)
    # 「全体」「全体(CUD)」: 全画面・全単位で使うテーブル（単位を並べない。docs/rules/crud_matrix.md §2）
    ops = {o for part, d in [(p, "R") for p in rr] + [(p, "U") for p in ru]
           if (g := re.match(r"全体(?:\(([CRUD]+)\))?", part)) for o in (g.group(1) or d)}
    if ops: common[t] = (c[1], "".join(sorted(ops, key="CRUD".index)))
    if rr or ru: notes[t] = "・".join(rr + ru)

# まとまり
groups = []
gp = os.path.join(OUT, "groups.tsv")
if os.path.exists(gp):
    for line in open(gp, encoding="utf-8"):
        if line.strip() and not line.startswith("#"):
            gid, name, ids = (line.rstrip("\n").split("\t") + ["", ""])[:3]
            groups.append((gid, name, ids.split()))
else:
    subs = sorted({u["sub"] for u in units.values() if u["sub"]})
    groups = [(s, s, [k for k in order if units[k]["sub"] == s]) for s in subs]
grouped = {k for _, _, ids in groups for k in ids}
missing = [k for k in order if k not in grouped and units[k]["sub"]]

os.makedirs(OUT, exist_ok=True)
today = datetime.date.today().isoformat()
done = lambda k: units.get(k, {}).get("status") == "完了"
HEAD = (f"<!-- 生成: scripts/spec/gen_crud.py（{today}）。手で編集しない。正本は docs/テーブル一覧.md の使用単位の2列 -->\n")
LEGEND = ("C=登録、R=参照、U=更新、D=削除。<br>\n単位のIDの後の`*`は、その単位がまだ「完了」でない（棚卸し・共通部品の調査からの"
          "**仮の値**で、単位の仕様化で変わりうる）ことを示す。\n")

summary = []
for gid, name, ids in groups:
    rows = []
    for t in sorted(tables):
        lname, m = tables[t]
        hit = [k for k in ids if k in m]
        if hit: rows.append((t, lname, hit, m))
    cols = [k for k in ids if any(k in m for _, _, _, m in rows)]
    with open(os.path.join(OUT, f"{gid}.md"), "w", encoding="utf-8") as f:
        f.write(HEAD + f"# CRUD図: {gid} {name}\n\n" + LEGEND)
        f.write(f"\n- 単位: {len(ids)}件（うちテーブルの使用が記録されているもの{len(cols)}件、完了{sum(done(k) for k in ids)}件）。テーブル: {len(rows)}件\n")
        nouse = [k for k in ids if k not in cols]
        if nouse: f.write(f"- テーブルの使用が未記録の単位: {'、'.join(nouse)}\n")
        if common: f.write("- 全体で使うテーブル（単位ごとの列には出さない）: " + "、".join(f"`{t}`（{n}。{o}）" for t, (n, o) in sorted(common.items())) + "\n")
        f.write("\n| テーブル | 論理名 | " + " | ".join(k + ("" if done(k) else "*") for k in cols) + " |\n")
        f.write("|---|---|" + "---|" * len(cols) + "\n")
        for t, lname, hit, m in rows:
            f.write(f"| `{t}` | {lname} | " + " | ".join(m.get(k, "") for k in cols) + " |\n")
        f.write("\n単位の名前: " + "、".join(f"{k} {units.get(k, {}).get('name', '（一覧に無い）')}" for k in cols) + "\n")
    summary.append((gid, name, ids))

with open(os.path.join(OUT, "00_全体.md"), "w", encoding="utf-8") as f:
    f.write(HEAD + "# CRUD図: 全体のまとめ（テーブル×まとまり）\n\n" + LEGEND.replace("単位のIDの後の`*`は、その単位", "まとまりの値の後の`*`は、まとまりの中に「完了」でない単位があり、その単位") )
    f.write("\n各まとまりの値は、まとまりの中の単位のC/R/U/Dを合わせたもの。単位ごとの内訳は各まとまりのファイル。\n\n")
    f.write("| テーブル | 論理名 | " + " | ".join(f"[{g}]({g}.md)" for g, _, _ in summary) + " | 備考（単位のID以外の記述） |\n")
    f.write("|---|---|" + "---|" * len(summary) + "---|\n")
    for t in sorted(tables):
        lname, m = tables[t]; vals = []
        for g, _, ids in summary:
            ops = "".join(sorted({o for k in ids if k in m for o in m[k]}, key="CRUD".index))
            vals.append(ops + ("*" if ops and not all(done(k) for k in ids if k in m) else ""))
        f.write(f"| `{t}` | {lname} | " + " | ".join(vals) + f" | {notes.get(t, '')} |\n")
    if common: f.write("\n全体で使うテーブル（単位を並べていないもの）: " + "、".join(f"`{t}`（{n}。{o}）" for t, (n, o) in sorted(common.items())) + "\n")
    f.write("\n## まとまり\n\n| ID | 名前 | 単位 |\n|---|---|---|\n")
    for g, n, ids in summary: f.write(f"| {g} | {n} | {len(ids)}件 |\n")
    if missing: f.write(f"\n- どのまとまりにも入っていない単位: {'、'.join(missing)}\n")
    unknown = sorted({k for _, m in tables.values() for k in m if k not in units})
    if unknown: f.write(f"- テーブル一覧に書かれているが単位一覧に無いID: {'、'.join(unknown)}\n")
print(f"tables={len(tables)} groups={len(groups)} missing={len(missing)} out={OUT}")
