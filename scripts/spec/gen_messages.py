#!/usr/bin/env python3
"""docs/messages.md の機械抽出部分（言語ファイルのメッセージ系キー）を生成する（Dolibarr型。他の製品は定義元に合わせて書き換える）。
使い方: python3 -I scripts/spec/gen_messages.py <htdocs/langs> [表示言語（既定: ja_JP）] [原文の言語（既定: en_US）] > 出力
対象: 中核業務の範囲で読み込まれる言語ファイルのうち、メッセージ系のキー（キー名の接頭辞・接尾辞で判定）。
文言は表示言語（画面に実際に出る文言）を先に書く。表示言語に訳が無いキーは、画面には原文がそのまま出るので「（未翻訳。原文で表示）」と書く。
種類（エラー・警告・確認・完了・情報）はキー名から推定した仮の分類（キー名は英語なので英語の語で判定する。文言の言語には依存しない）。"""
import re, sys, os
LANGS = sys.argv[1]
MAIN = sys.argv[2] if len(sys.argv) > 2 else "ja_JP"
SRC = sys.argv[3] if len(sys.argv) > 3 else "en_US"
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
    if re.match(r"^No[A-Z]", k): return "情報"
    if k.startswith("Error") or k.endswith(("Failed","NotFound","Forbidden","Denied")): return "エラー"
    if k.startswith("Warning"): return "警告"
    if k.startswith(("Confirm","Are")): return "確認"
    if k.endswith(("Success","Deleted","Saved","Created","Modified","Validated")): return "完了"
    return "情報"
esc = lambda s: s.replace("|", "\\|")
rows = 0
for f in FILES:
    src, main = load(SRC, f), load(MAIN, f)
    keys = [k for k in src if PAT.match(k)]
    print(f"\n### `{f}.lang`（{len(keys)}件）\n")
    print(f"| メッセージID（翻訳キー） | 種類 | 文言（{MAIN}。画面の表示） | 原文（{SRC}） | 埋め込み文字 | 表示される条件 | 使用単位 | 定義箇所 |")
    print("|---|---|---|---|---|---|---|---|")
    for k in keys:
        t, ln = src[k]
        j, jl = main.get(k, ("（未翻訳。原文で表示）", None))
        ph = " ".join(sorted(set(re.findall(r"%[0-9]*\$?[sd]", t)))) or ""
        where = f"`langs/{MAIN}/{f}.lang:{jl}`" if jl else f"`langs/{SRC}/{f}.lang:{ln}`"
        print(f"| `{k}` | {kind(k)} | {esc(j)} | {esc(t)} | {ph} | | | {where} |")
        rows += 1
print(f"\n<!-- generated rows: {rows} -->")
