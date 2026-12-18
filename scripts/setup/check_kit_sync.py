#!/usr/bin/env python3
"""導入したプロジェクトのキットの部品が、キットの今の版とそろっているかを確かめる（確かめるだけで、何も書き換えない）。

使い方（プロジェクトのルートで）:
  python3 -I <キット>/scripts/setup/check_kit_sync.py --kit <キットのディレクトリ> [--project .] [--show-same]

キットの部品: キットの git が管理する .claude/・docs/rules/・docs/templates/・scripts/ のファイル。
ファイルごとに次のどれかを出す。
  同じ          キットの今の版と同じ
  取り込み漏れ  キットの過去の版のどれかと同じ（その版の日付とコミットを出す。今の版をコピーすればよい）
  写しで変えた  キットのどの版とも違う（プロジェクトで直した。キットに戻すか、残すかを人が決める）
  写しに無い    プロジェクトに無い（新しい部品。コピーする）
プロジェクトにだけある部品（.claude/agents/implementer.md、speckit-* 等）は数えない。
キットの VERSION と、プロジェクトの CLAUDE.md の「導入したキットの版」も並べて出す。
「取り込み漏れ」「写しで変えた」「写しに無い」が1件でもあれば終了コード1。
キットの版を書き換える前（改善を取り込んだ後）に流し、取り込みの漏れを見つける（Kartrisの検証で、1.2.0 の取り込みの後に
キットの2つのコミットが写しに入っていなかった）。
"""
import argparse
import os
import re
import subprocess
import sys

PARTS = (".claude/", "docs/rules/", "docs/templates/", "scripts/")


def git(kit, *args, binary=False):
    out = subprocess.run(["git", "-C", kit, *args], capture_output=True, check=True)
    return out.stdout if binary else out.stdout.decode("utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--kit", required=True, help="キットのディレクトリ（git の作業ツリー）")
    ap.add_argument("--project", default=".", help="プロジェクトのルート（既定: 今のディレクトリ）")
    ap.add_argument("--show-same", action="store_true", help="同じファイルも1件ずつ出す")
    args = ap.parse_args()
    kit, proj = os.path.abspath(args.kit), os.path.abspath(args.project)
    if kit == proj:
        sys.exit("--kit とプロジェクトが同じディレクトリ")

    files = [f for f in git(kit, "ls-files", "-z").split("\0")
             if f.startswith(PARTS) and "__pycache__" not in f]
    result = {"同じ": [], "取り込み漏れ": [], "写しで変えた": [], "写しに無い": []}
    for f in files:
        p = os.path.join(proj, f)
        if not os.path.exists(p):
            result["写しに無い"].append((f, ""))
            continue
        mine = open(p, "rb").read()
        if mine == open(os.path.join(kit, f), "rb").read():
            result["同じ"].append((f, ""))
            continue
        note = ""
        for line in git(kit, "log", "--format=%h %cs", "--", f).splitlines():
            h, d = line.split()
            try:
                old = git(kit, "show", f"{h}:{f}", binary=True)
            except subprocess.CalledProcessError:
                continue
            if old == mine:
                note = f"キットの {h}（{d}）の版のまま"
                break
        if note:
            result["取り込み漏れ"].append((f, note))
        else:
            result["写しで変えた"].append((f, "キットのどの版とも違う"))

    kv = open(os.path.join(kit, "VERSION"), encoding="utf-8").read().strip() if os.path.exists(os.path.join(kit, "VERSION")) else "?"
    pv = "?"
    cm = os.path.join(proj, "CLAUDE.md")
    if os.path.exists(cm):
        m = re.search(r"導入したキットの版[:：]\s*\**\s*([0-9]+\.[0-9]+\.[0-9]+)", open(cm, encoding="utf-8").read())
        pv = m.group(1) if m else "?"
    print(f"キットの版: {kv}（未リリースの変更は CHANGELOG.md の「未リリース」）、プロジェクトの CLAUDE.md の版: {pv}")

    for k in ("取り込み漏れ", "写しで変えた", "写しに無い"):
        for f, note in result[k]:
            print(f"{k}: {f}{'  ' + note if note else ''}")
    if args.show_same:
        for f, _ in result["同じ"]:
            print(f"同じ: {f}")
    bad = sum(len(result[k]) for k in ("取り込み漏れ", "写しで変えた", "写しに無い"))
    print("、".join(f"{k} {len(v)}" for k, v in result.items()))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
