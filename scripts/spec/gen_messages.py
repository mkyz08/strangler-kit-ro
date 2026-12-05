#!/usr/bin/env python3
"""docs/messages.md の機械抽出部分（言語ファイルのメッセージ系キー）を生成する。
使い方: python3 -I scripts/spec/gen_messages.py <htdocs/langs> > 出力
対象: 中核業務の範囲で読み込まれる言語ファイルのうち、メッセージ系のキー（接頭辞・接尾辞で判定）。"""
import re, sys, os
LANGS = sys.argv[1]
FILES = ["main","errors","companies","products","propal","orders","bills","banks","suppliers","sendings","compta","other","admin","users"]
PAT = re.compile(r"^(Error|Warning|Confirm|Are|Record|.*(Success|Deleted|Saved|Created|Modified|Validated|Failed|NotFound|Required|Forbidden|Exists|Denied))[A-Za-z0-9_]*$")
def load(lang, f):
    d = {}
    p = os.path.join(LANGS, lang, f + ".lang")
    if not os.path.exists(p): return d
    for i, line in enumerate(open(p, encoding="utf-8"), 1):
        m = re.match(r"^([A-Za-z][A-Za-z0-9_.\-]*)\s*=(.*)$", line.rstrip("\n"))
        if m: d.setdefault(m.group(1), (m.group(2).strip(), i))
    return d
def kind(k):
    if k.startswith("No"): return "情報"
    if k.startswith("Error") or k.endswith(("Failed","NotFound","Forbidden","Denied")): return "エラー"
    if k.startswith("Warning"): return "警告"
    if k.startswith(("Confirm","Are")): return "確認"
    if k.endswith(("Success","Deleted","Saved","Created","Modified","Validated")): return "完了"
    return "情報"
esc = lambda s: s.replace("|", "\\|")
rows = 0
for f in FILES:
    en, ja = load("en_US", f), load("ja_JP", f)
    keys = [k for k in en if PAT.match(k)]
    print(f"\n### `{f}.lang`（{len(keys)}件）\n")
    print("| メッセージID（翻訳キー） | 種類 | 文言（en_US） | 文言（ja_JP） | 埋め込み文字 | 表示される条件 | 使用単位 | 定義箇所 |")
    print("|---|---|---|---|---|---|---|---|")
    for k in keys:
        t, ln = en[k]; j = ja.get(k, ("（未翻訳）", None))[0]
        ph = " ".join(sorted(set(re.findall(r"%[0-9]*\$?[sd]", t)))) or ""
        print(f"| `{k}` | {kind(k)} | {esc(t)} | {esc(j)} | {ph} | | | `langs/en_US/{f}.lang:{ln}` |")
        rows += 1
print(f"\n<!-- generated rows: {rows} -->")
