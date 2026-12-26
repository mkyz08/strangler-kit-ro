#!/usr/bin/env python3
"""テーブル定義書§1の「主な利用単位」を、docs/テーブル一覧.md の使用単位（参照・更新）に合わせる。

使用単位の正本はテーブル一覧。各単位の仕様化で一覧を直した後に流す（定義書を1つずつ手で直さない）。
使い方: python3 -I scripts/spec/sync_table_units.py docs [--check]
--check は書かずに、食い違う文書を出す（1件でもあれば終了コード1）。照合した文書が0件でも1。
定義書は見出しの物理名（# テーブル定義書: <物理名>）で一覧の行と対応付ける。"""
import glob
import os
import re
import sys

if len(sys.argv) < 2: raise SystemExit(__doc__)
docs, check = sys.argv[1], "--check" in sys.argv
units, head = {}, None
for l in open(os.path.join(docs, "テーブル一覧.md"), encoding="utf-8"):
    if not l.startswith("|"): head = None; continue
    c = [x.strip() for x in re.split(r"(?<!\\)\|", l.strip()[1:].rstrip("|"))]
    if head is None: head = c; continue
    r = next((i for i, h in enumerate(head) if h.startswith("使用単位（参照")), None)
    u = next((i for i, h in enumerate(head) if h.startswith("使用単位（更新")), None)
    if r is None or u is None or len(c) <= max(r, u) or not c[0].startswith("`"): continue
    units[c[0].strip("`")] = f"参照 {c[r] or '未調査'}／更新 {c[u] or '未調査'}"
seen, diff, miss = 0, [], []
for p in sorted(glob.glob(os.path.join(docs, "tables", "*.md"))):
    s = open(p, encoding="utf-8").read()
    m = re.match(r"# テーブル定義書: ([\w.$]+)", s)
    if not m or m[1] not in units: miss.append(p); continue
    t, n = re.subn(r"^(- 主な利用単位[^:：\n]*[:：]).*$", lambda x: f"{x[1]} {units[m[1]]}", s, count=1, flags=re.M)
    if not n: miss.append(p); continue
    seen += 1
    if t != s:
        diff.append(p)
        if not check: open(p, "w", encoding="utf-8").write(t)
print(f"照合した定義書 {seen}件、{'食い違い' if check else '直した'} {len(diff)}件、対応する行が無い {len(miss)}件")
for p in (diff if check else []) + miss: print("  " + p)
sys.exit(1 if not seen or (check and (diff or miss)) else 0)
