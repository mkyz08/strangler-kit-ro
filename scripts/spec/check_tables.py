#!/usr/bin/env python3
"""書き終えたテーブル定義書の機械的な欄が、骨格と同じかを照合する（書き直しの途中の写し間違いを拾う。読むだけ）。

使い方:
  # 1. 骨格を一時フォルダに作り直す（論理名を取るため、テーブル一覧だけを写す。gen_tables_mysql・pg・mssql・dolibarr のどれでもよい）
  mkdir -p <一時>/tables && cp docs/テーブル一覧.md <一時>/ && python3 -I scripts/spec/gen_tables_mysql.py <一時> --db …
  # 2. 照合
  python3 -I scripts/spec/check_tables.py --docs docs --skeleton <一時>
比べる欄: §2 列物理名（と並び）・型・NULL・PK・FK・デフォルト、§3 名前・種類・対象列、§4 「FK制約あり」の結合条件。
論理名・説明・値の設定元等の読み取りの欄は比べない。文書は見出しの物理名（# テーブル定義書: <物理名>）で対応付ける。
食い違い・足りない文書が1件でもあるか、照合した文書が0件なら終了コード1。"""
import argparse
import glob
import os
import re
import sys

SEP = re.compile(r"\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?")
norm = lambda s: re.sub(r"[`\s]|<br\s*/?>", "", s)


def tables(text):
    """文書の中の表を [(見出し, [行の辞書])] で返す。"""
    out, L, i = [], text.split("\n"), 0
    cut = lambda l: [c.strip() for c in re.split(r"(?<!\\)\|", re.sub(r"^\||(?<!\\)\|$", "", l.strip()))]
    while i < len(L) - 1:
        if L[i].startswith("|") and SEP.fullmatch(L[i + 1].strip()):
            head, rows, i = [re.split(r"[（(]", h)[0].strip() for h in cut(L[i])], [], i + 2
            while i < len(L) and L[i].startswith("|"): rows.append(dict(zip(head, cut(L[i])))); i += 1
            out.append((head, rows))
        else: i += 1
    return out


def parse(path):
    with open(path, encoding="utf-8") as h: t = h.read()
    m = re.search(r"^# テーブル定義書: ([^\s（(]+)", t, re.M)
    if not m: return None, None
    ts = tables(t.split("\n## 改訂履歴")[0]); cols, cons, rel = [], {}, set()
    for head, rows in ts:
        if "列物理名" in head:
            cols = [(norm(r.get("列物理名", "")), {k: norm(r.get(k, "")) for k in ("型", "NULL", "PK", "FK", "デフォルト")}) for r in rows]
        elif "対象列" in head and "名前" in head:
            for r in rows: cons[(norm(r["名前"]), norm(r.get("種類", "")))] = norm(r["対象列"])
        elif "結合条件" in head:
            rel |= {norm(r["結合条件"]) for r in rows if "FK制約あり" in norm(r.get("備考", ""))}
    return m[1], (cols, cons, rel)


def load(d):
    out = {}
    for p in sorted(glob.glob(os.path.join(glob.escape(d), "tables", "*.md"))):
        k, v = parse(p)
        if k: out[k] = v
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--docs", default="docs"); ap.add_argument("--skeleton", required=True)
    a = ap.parse_args()
    docs, sk = load(a.docs), load(a.skeleton); bad = []
    for t, (cols, cons, rel) in sk.items():
        if t not in docs: bad.append(f"{t}: 定義書が無い"); continue
        dc, dk, dr = docs[t]; a_, b_ = [c for c, _ in cols], [c for c, _ in dc]
        if a_ != b_:
            miss, extra = [c for c in a_ if c not in b_], [c for c in b_ if c not in a_]
            bad.append(f"{t} §2: " + ("、".join(x for x in (f"足りない列 {'・'.join(miss)}" if miss else "", f"余分な列 {'・'.join(extra)}" if extra else "") if x) or "列の並び・重複が違う"))
        have = dict(dc)
        for c, v in cols:
            for k, x in v.items():
                if c in have and have[c][k] != x: bad.append(f"{t} §2 {c}: {k} 骨格「{x}」・定義書「{have[c][k]}」")
        for k, x in cons.items():
            if k not in dk: bad.append(f"{t} §3: {k[0]}（{k[1]}）が無い")
            elif dk[k] != x: bad.append(f"{t} §3 {k[0]}: 対象列 骨格「{x}」・定義書「{dk[k]}」")
        bad += [f"{t} §3: 骨格に無い {k[0]}（{k[1]}）" for k in dk if k not in cons and k[0] and "なし" not in k[0]]
        bad += [f"{t} §4: FKの結合が無い {x}" for x in sorted(rel - dr)]
    only = sorted(set(docs) - set(sk))
    print(f"照合した定義書 {len(set(docs) & set(sk))}件、食い違い {len(bad)}件" + (f"、骨格に無い定義書 {len(only)}件（{'・'.join(only[:5])}）" if only else ""))
    for b in bad: print("  " + b)
    if not set(docs) & set(sk): print("  照合できる文書が無い（--docs と --skeleton の下の tables/ を確かめる）")
    return 1 if bad or only or not set(docs) & set(sk) else 0


if __name__ == "__main__":
    sys.exit(main())
