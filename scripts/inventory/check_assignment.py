#!/usr/bin/env python3
"""棚卸しの候補の1件ずつに、仕様単位のID・範囲外・除外が割り当てられているかを点検する（件数の比較では、中身の漏れが分からないため）。

使い方: python3 -I scripts/inventory/check_assignment.py --candidates <候補のファイル> [--candidates …] --assign <割り当て.tsv>
          --units docs/仕様単位一覧.md [--col 1] [--header]
  --candidates: 1行1候補。タブ区切りなら --col 番目の列（既定1）を候補の名前にする。--header で1行目を読み飛ばす
  --assign: 見出しの行「候補<TAB>割り当て<TAB>理由」のTSV。割り当ては、単位・共通部品のID（複数は「・」区切り）・`範囲外`・`除外`のどれか。
            範囲外（対象範囲の外の業務）と除外（仕様単位でない・重複）は理由が要る
拾うもの: 未割当の候補、候補に無い割り当て、二重の割り当て、一覧に無いID、IDでも範囲外・除外でもない値、理由の無い範囲外・除外。
1件でもあるか、候補が0件なら終了コード1。"""
import argparse
import re
import sys

ID = re.compile(r"(?:SCR|BAT|RPT|IF|CMN)-\d{3,4}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--candidates", action="append", required=True)
    ap.add_argument("--assign", required=True)
    ap.add_argument("--units", required=True)
    ap.add_argument("--col", type=int, default=1)
    ap.add_argument("--header", action="store_true")
    a = ap.parse_args()
    bad, cand = [], []
    for f in a.candidates:
        with open(f, encoding="utf-8") as h: lines = h.read().splitlines()
        for no, l in list(enumerate(lines, 1))[1 if a.header else 0:]:
            if not l.strip(): continue
            c = l.split("\t")
            if len(c) < a.col or not c[a.col - 1].strip(): bad.append(f"候補の名前が無い: {f}:{no}"); continue
            cand.append(c[a.col - 1].strip())
    with open(a.units, encoding="utf-8") as h:
        units = {m[1] for m in re.finditer(r"^\|\s*`?((?:SCR|BAT|RPT|IF|CMN)-\d{3,4})`?\s*\|", h.read(), re.M)}
    with open(a.assign, encoding="utf-8") as h: rows = h.read().splitlines()
    if not rows or [x.strip() for x in rows[0].split("\t")][:3] != ["候補", "割り当て", "理由"]:
        raise SystemExit("割り当てのTSVの1行目は「候補<TAB>割り当て<TAB>理由」にする")
    got, kinds = {}, {"単位": 0, "範囲外": 0, "除外": 0}
    for no, l in enumerate(rows[1:], 2):
        if not l.strip(): continue
        c = [x.strip() for x in l.split("\t")] + ["", ""]
        name, to, why = c[:3]
        if name in got: bad.append(f"二重の割り当て: {name}（{got[name]}行目と{no}行目）"); continue
        got[name] = no
        if name not in cand: bad.append(f"候補に無い割り当て: {name}（{no}行目）")
        if to in ("範囲外", "除外"):
            kinds[to] += 1
            if not why: bad.append(f"理由が無い{to}: {name}（{no}行目）")
            continue
        ids = [x.strip() for x in re.split(r"[・,、]", to) if x.strip()]
        if not ids or any(not ID.fullmatch(x) for x in ids): bad.append(f"ID・範囲外・除外のどれでもない: {name} → 「{to}」（{no}行目）"); continue
        kinds["単位"] += 1
        bad += [f"一覧に無いID: {x}（{name}。{no}行目）" for x in ids if x not in units]
    bad += [f"未割当: {x}" for x in dict.fromkeys(cand) if x not in got]
    print(f"候補 {len(cand)}件（重複を除いて {len(set(cand))}）、割り当て: 単位 {kinds['単位']}・範囲外 {kinds['範囲外']}・除外 {kinds['除外']}、問題 {len(bad)}件")
    for b in bad: print("  " + b)
    if not cand: print("  候補が1件も無い（ファイルと --col を確かめる）")
    return 1 if bad or not cand else 0


if __name__ == "__main__":
    sys.exit(main())
