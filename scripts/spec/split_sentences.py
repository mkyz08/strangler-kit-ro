#!/usr/bin/env python3
"""文の区切りに改行（<br>）を入れ、表示（GitHub・VS Codeのプレビュー）で文ごとに読めるようにする（docs/rules/writing_style.md §4）。

使い方: python3 -I scripts/spec/split_sentences.py [--fix] [--min-len N] <ファイルまたはディレクトリ...>
  既定は点検だけ（直すべき行を「ファイル:行番号」で出し、1件でもあれば終了コード1）。--fix で書き換える。
  ディレクトリを渡すと、その下の *.md をすべて対象にする（docs/templates・docs/rules はキットの部品なので除く）。
文の区切り: 括弧（（）「」『』()[]【】）とバッククォートの外にある「。」の後ろ。
直すところ:
  - 段落・箇条書き・引用の行: 1行に詰まった文を文ごとの行に分け、行末に <br> を付ける
    （箇条書きの続きの行は項目の本文の位置に字下げする）。「。」で終わる行の次に同じ段落・項目の行が続くときも、行末に <br> を付ける。
  - 表のセル（見出し行・区切り行を除く）: 文の区切りに <br> を入れる。
直さないところ: 見出し、コードブロック、HTMLコメント、文が1つだけの行・セル、
  合わせて --min-len 字（既定60）以下の短い行・セル（例: 「承認: A。完了: B」）、既に <br> で区切ってある箇所。
"""
import os
import re
import sys

OPEN = "（「『([［【"
CLOSE = "）」』)]］】"
LIST = re.compile(r"^(\s*(?:>\s*)*)((?:[-*+]|\d+[.)])\s+(?:\[[ xX]\]\s+)?)?")
BR = re.compile(r"<br\s*/?>", re.I)
SEP = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$")
ITEM = re.compile(r"^\s*(?:>\s*)*(?:[-*+]|\d+[.)])\s")


def br_split(text):
    """バッククォートの外の <br> で分ける（コードの中の `<br>` は区切りにしない）。"""
    out, start, code = [], 0, False
    i = 0
    while i < len(text):
        if text[i] == "`":
            code = not code
        elif not code:
            m = BR.match(text, i)
            if m:
                out.append(text[start:i])
                start = i = m.end()
                continue
        i += 1
    out.append(text[start:])
    return out


def strip_br(text):
    return "".join(br_split(text))


def sentences(text):
    """括弧・バッククォートの外の「。」で分けた文のリスト（区切りの「。」は前の文に残す）。"""
    out, buf, depth, code, skip = [], "", 0, False, 0
    for i, ch in enumerate(text):
        if skip:
            skip -= 1
            continue
        buf += ch
        if ch == "`":
            code = not code
        elif code:
            continue
        elif ch in OPEN:
            depth += 1
        elif ch in CLOSE:
            depth = max(0, depth - 1)
        elif ch == "。" and depth == 0:
            rest = text[i + 1:]
            if rest.startswith("**") and buf.count("**") % 2:
                # 太字の終わりの「。**」は、閉じる記号の後ろを文の区切りにする
                buf, rest, skip = buf + "**", rest[2:], 2
            if rest.strip() and rest.lstrip()[0] not in CLOSE:
                out.append(buf)
                buf = ""
    if buf.strip():
        out.append(buf)
    return [s.strip() for s in out]


def ends_sentence(text):
    t = strip_br(text).rstrip()
    return t.endswith(("。", "。**")) and not text.rstrip().endswith(("<br>", "<br/>", "<br />", "\\"))


def split_line(line, min_len):
    """1行に詰まった文を分けた行のリスト（分けないときは None）。最後の行以外は行末に <br> を付ける。"""
    m = LIST.match(line)
    prefix, marker = m.group(1), m.group(2) or ""
    body = line[m.end():]
    if not body.strip() or len(strip_br(body)) <= min_len:
        return None
    parts = []
    for seg in br_split(body):
        parts += sentences(seg)
    if len(parts) < 2 or len(parts) == len(br_split(body)):
        return None
    indent = prefix + " " * len(marker) if marker else prefix
    lines = [prefix + marker + parts[0]] + [indent + p for p in parts[1:]]
    return [l + "<br>" for l in lines[:-1]] + [lines[-1]]


def fix_cells(line, min_len):
    """表の行の各セルで、文の区切りに <br> を入れた行（変えないときは None）。"""
    cells = re.split(r"(?<!\\)\|", line)
    changed = False
    for i in range(1, len(cells) - 1):
        c = cells[i]
        text = c.strip()
        if len(strip_br(text)) <= min_len:
            continue
        segs = br_split(text)
        parts = []
        for seg in segs:
            parts += sentences(seg)
        if len(parts) > len(segs):
            cells[i] = " " + "<br>".join(parts) + " "
            changed = True
    return "|".join(cells) if changed else None


def is_block_line(s):
    return not s or s.startswith(("#", "|", "```", "~~~", "<!--")) or SEP.match(s) or s in ("---", "***")


def process(path, fix, min_len):
    lines = open(path, encoding="utf-8").read().split("\n")
    out, found, fence, comment = [], [], False, False
    for no, line in enumerate(lines, 1):
        s = line.strip()
        nxt = lines[no].strip() if no < len(lines) else ""
        if s.startswith("```") or s.startswith("~~~"):
            fence = not fence
            out.append(line)
            continue
        if "<!--" in s and "-->" not in s:
            comment = True
        if fence or comment or s.startswith("#") or s.startswith("<!--"):
            if comment and "-->" in s:
                comment = False
            out.append(line)
            continue
        if s.startswith("|"):
            new = None if SEP.match(s) or SEP.match(nxt) else fix_cells(line, min_len)
            if new:
                found.append(f"{path}:{no}: 表のセルの文の区切りに<br>が無い")
            out.append(new if new and fix else line)
            continue
        new = split_line(line, min_len) or [line]
        # 「。」で終わる行の次に同じ段落・項目の続きの行があれば、行末に <br> を付ける
        if s and ends_sentence(new[-1]) and not is_block_line(nxt) and not ITEM.match(lines[no]):
            new[-1] += "<br>"
        if new != [line]:
            found.append(f"{path}:{no}: 文の区切りに<br>が無い（{len(new)}行に分ける）" if len(new) > 1
                         else f"{path}:{no}: 次の行に続く文の行末に<br>が無い")
            out.extend(new if fix else [line])
        else:
            out.append(line)
    if fix and out != lines:
        open(path, "w", encoding="utf-8").write("\n".join(out))
    return found


def main(argv):
    fix = "--fix" in argv
    min_len = 60
    args = [a for a in argv if a != "--fix"]
    if "--min-len" in args:
        i = args.index("--min-len")
        min_len = int(args[i + 1])
        del args[i:i + 2]
    if not args or args[0].startswith("-"):
        print(__doc__)
        return 2
    files = []
    for a in args:
        if os.path.isdir(a):
            for root, dirs, names in os.walk(a):
                # キットの部品（テンプレート・ルール集）は成果物ではないので、ディレクトリ指定では対象にしない
                dirs[:] = [d for d in dirs if not (os.path.basename(root.rstrip("/")) == "docs" and d in ("templates", "rules"))]
                files += [os.path.join(root, n) for n in sorted(names) if n.endswith(".md")]
        elif os.path.isfile(a):
            files.append(a)
        else:
            print(f"見つからない: {a}", file=sys.stderr)
            return 2
    found = []
    for f in sorted(files):
        found += process(f, fix, min_len)
    for f in found:
        print(f)
    cell = sum(1 for f in found if "表のセル" in f)
    print(f"{'直した' if fix else '直すべき'}箇所: 本文の行 {len(found) - cell}件、表の行 {cell}件")
    return 1 if found and not fix else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
