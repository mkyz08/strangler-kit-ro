#!/usr/bin/env python3
"""サブエージェントの最終報告を、実行の記録（JSON Lines）から取り出してファイルに保存する。

棚卸しに使う`Explore`はファイルを書けず、報告を会話から書き写すと、長いTSVで写し間違いが起きる。記録からそのまま取り出すためのもの。

使い方: python3 -I scripts/inventory/save_report.py <記録（完了通知のoutput-file）> <保存先> --must "割り当て" [--must "範囲外との関係" …]

- --must: 報告に必ず含まれる語（依頼文で決めた見出し等）。全部を含む文字列のうち、記録の最後に出たものを保存する。
  依頼文も同じ語を含むので、依頼文にだけある語を --not で除く（例: --not "担当の外"）。
- 見つからないとき・保存先が既にあるときは、何も書かずに終了コード1（上書きは --force）。
"""
import argparse
import json
import os
import sys


def strings(o):
    if isinstance(o, dict):
        for v in o.values():
            yield from strings(v)
    elif isinstance(o, list):
        for v in o:
            yield from strings(v)
    elif isinstance(o, str):
        yield o


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("log")
    ap.add_argument("out")
    ap.add_argument("--must", action="append", required=True)
    ap.add_argument("--not", dest="without", action="append", default=[])
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    if os.path.exists(a.out) and not a.force:
        sys.exit(f"{a.out} は既にある（上書きは --force）")
    hit = None
    with open(a.log, encoding="utf-8") as f:
        for line in f:
            try:
                o = json.loads(line)
            except ValueError:
                continue
            for s in strings(o):
                if all(m in s for m in a.must) and not any(n in s for n in a.without):
                    hit = s
    if hit is None:
        sys.exit("条件に合う報告が見つからない（--must と --not を見直す）")
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(hit.rstrip("\n") + "\n")
    print(f"{a.out}: {len(hit)}字、先頭: {hit[:50]!r}")


if __name__ == "__main__":
    main()
