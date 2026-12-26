#!/usr/bin/env python3
"""仕様書・台帳等のIDと物理名に意味を添える（docs/rules/writing_style.md §1）。

使い方: python3 -I scripts/spec/annotate_names.py <docsディレクトリ> [--dry-run] [対象ファイル...]
  対象ファイルを省略すると、単位・共通部品の仕様書、共通機能仕様書、パターンガイド、台帳、テスト基盤設計書、アーキテクチャ概要を対象にする。
添えるもの（段落・表の行ごとに最初の出現だけ。既に添えてあるものは飛ばす）:
  - テーブル  `llx_propal` → `llx_propal`（見積）              … docs/テーブル一覧.md の論理名（バッククォートで囲んだ物理名だけ）
  - 台帳ID    FND-SCR-052-02 → FND-SCR-052-02（件名）          … docs/課題台帳.md の「件名」列
  - メッセージ MSG-SCR-052-01 → MSG-SCR-052-01「文言」          … docs/メッセージ一覧.md の文言列（文言の中の「」は『』にし、40字を超えるものは切って…を付ける）
  - 単位ID    SCR-057 → SCR-057（受注詳細・登録編集）           … docs/仕様単位一覧.md（その文書自身の単位は添えない）
添えないところ: 見出し、表の見出し行・区切り行、表の先頭のセルがIDだけの行のそのID（IDを定義している行）、コードブロック、IDの範囲（`〜`）、ファイルパスの中、他のIDの一部（TC-SCR-052-01等）。
"""
import glob
import os
import re
import sys


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def shorten(t, limit=40):
    """文言を「」の中に入れられる形にする。文言の中の「」は『』にし、切るときは開いた括弧の途中で切らない。"""
    t = t.replace("「", "『").replace("」", "』")
    if len(t) <= limit:
        return t
    cut = t[:limit - 2]
    if cut.count("『") > cut.count("』"):
        head = cut[:cut.rindex("『")]
        cut = head if len(head) >= 8 else cut + "…』"
    return cut if cut.endswith("…』") else cut + "…"


def load_maps(docs):
    tables, fnd, msg, units = {}, {}, {}, {}
    for line in open(os.path.join(docs, "テーブル一覧.md"), encoding="utf-8"):
        m = re.match(r"\| `([A-Za-z0-9_.\[\]]+)` \| ([^|]+?) \|", line)  # テーブル一覧の1列目（物理名）・2列目（論理名）
        if m and m.group(2).strip():
            tables[m.group(1)] = m.group(2).strip()
    head = None
    for line in open(os.path.join(docs, "課題台帳.md"), encoding="utf-8"):
        if line.startswith("| ID |"):
            head = cells(line)
        elif head and line.startswith("| FND-") and "件名" in head:
            c = cells(line)
            t = c[head.index("件名")] if len(c) > head.index("件名") else ""
            if t:
                fnd[c[0]] = t
    for line in open(os.path.join(docs, "メッセージ一覧.md"), encoding="utf-8"):
        if line.startswith("| MSG-"):
            c = cells(line)
            t = re.sub(r"（[^）]*）", "", c[2]).replace("`", "").strip()
            if t:
                msg[c[0]] = shorten(t)
    for line in open(os.path.join(docs, "仕様単位一覧.md"), encoding="utf-8"):
        m = re.match(r"\| ((?:SCR|BAT|RPT|IF|CMN)-\d{3}) \| [^|]+ \| ([^|]+?) \|", line)
        if m:
            units[m.group(1)] = m.group(2).strip()
    return tables, fnd, msg, units


def annotate_line(line, maps, own):
    tables, fnd, msg, units = maps
    seen = set()

    def once(key, after="", meaning=""):
        # 既に添えてある（直後が括弧）、または表の同じ行の別の列に意味が書いてある場合は、その名前を「添え済み」として扱う
        if key in seen:
            return False
        seen.add(key)
        if line.startswith(f"| {key} |"):  # 表の先頭のセルがそのIDだけ＝そのIDを定義している行（台帳・メッセージ一覧の表）
            return False
        return (not after or after not in "（(「〜~_") and not (meaning and f"| {meaning} |" in line)

    def tab(m):
        name, after = m.group(1), line[m.end():m.end() + 1]
        if name in tables and once(name, after, tables[name]):
            return f"`{name}`（{tables[name]}）"
        return m.group(0)

    def idrep(table, open_, close_):
        def f(m):
            key = m.group(0)
            after = line[m.end():].lstrip("`")[:1]  # `ID`（件名）のように、閉じの ` の外に添えてあるものも見る
            if key in table and once(key, after, table[key]):
                return f"{key}{open_}{table[key]}{close_}"
            return key
        return f

    def unit(m):
        key = m.group(0)
        after = line[m.end():].lstrip("`")[:1]
        if key in units and key != own and once(key, after, units[key]):
            return f"{key}（{units[key]}）"
        return key

    line = re.sub(r"`([A-Za-z0-9_.\[\]]+)`", tab, line)
    line = re.sub(r"(?<![\w\-〜])FND-[A-Z]+(?:-\d{3})?-\d{2}(?![\d\-])", idrep(fnd, "（", "）"), line)
    line = re.sub(r"(?<![\w\-〜])MSG-[A-Z]+-\d{3}-\d{2}(?![\d\-])", idrep(msg, "「", "」"), line)
    line = re.sub(r"(?<![\w\-/〜])(?:SCR|BAT|RPT|IF)-\d{3}(?![\d\-_])", unit, line)
    return line


def process(path, maps, dry):
    own = None
    m = re.search(r"/((?:SCR|BAT|RPT|IF|CMN)-\d{3})_", path)
    if m:
        own = m.group(1)
    lines = open(path, encoding="utf-8").read().split("\n")
    out, code, n = [], False, 0
    for i, line in enumerate(lines):
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        if line.lstrip().startswith("```"):
            code = not code
        skip = code or line.startswith("#") or line.startswith("|---") or re.match(r"\|[-| :]+\|$", nxt.strip() or "x")
        new = line if skip else annotate_line(line, maps, own)
        n += new != line
        out.append(new)
    if n and not dry:
        open(path, "w", encoding="utf-8").write("\n".join(out))
    return n


def main():
    args = [a for a in sys.argv[1:] if a != "--dry-run"]
    dry = "--dry-run" in sys.argv
    if not args or args[0].startswith("-"):
        print(__doc__)
        return 0 if args and args[0] in ("-h", "--help") else 2
    docs = args[0]
    files = args[1:] or sorted(
        glob.glob(os.path.join(docs, "screens", "*", "0*.md")) + glob.glob(os.path.join(docs, "batches", "*", "0*.md"))
        + glob.glob(os.path.join(docs, "reports", "*", "0*.md")) + glob.glob(os.path.join(docs, "interfaces", "*", "*.md"))
        + glob.glob(os.path.join(docs, "common", "*", "*.md")) + glob.glob(os.path.join(docs, "patterns", "*.md"))
        + [os.path.join(docs, f) for f in ("02_共通機能仕様書.md", "課題台帳.md", "03_テスト基盤設計書.md",
                                           "01_現行アーキテクチャ概要.md") if os.path.exists(os.path.join(docs, f))])
    maps = load_maps(docs)
    total = 0
    for f in files:
        n = process(f, maps, dry)
        total += n
        if n:
            print(f"{n:5d} 行  {f}")
    print(f"{'（試行）' if dry else ''}合計 {total} 行  （テーブル{len(maps[0])}・台帳の件名{len(maps[1])}・メッセージ{len(maps[2])}・単位{len(maps[3])}）")


if __name__ == "__main__":
    sys.exit(main())
