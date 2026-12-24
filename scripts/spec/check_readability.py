#!/usr/bin/env python3
"""仕様書の読みやすさを点検する（docs/rules/writing_style.md §2。読みやすい様式が改修・訂正で崩れないように）。

使い方: python3 -I scripts/spec/check_readability.py [--cell N] [--list] [--all] <ファイルまたはディレクトリ...>
  ディレクトリを渡すと、その下の 01_current_spec.md・02_request_spec.md・03_test_spec.md を対象にする（03 は下の「テスト仕様書」の点検だけ）。
  「警告」は様式が崩れている箇所（1件でもあれば終了コード1）、「参考」は人が見て直すか決める箇所（終了コードに数えない）。
  --list で長い表のセルの位置も1か所ずつ出す。
  --all を付けると、ディレクトリの下のすべての .md を対象にする（棚卸しの一覧類・テーブル定義書等。括弧・長いセル・古い注記の点検。
    templates・rules・_work・crud は除く。仕様書だけの点検は仕様書にだけ働く）。

警告（画面・バッチ・帳票の 01_current_spec.md。様式は docs/templates/current_spec_template.md）:
  - §0 要点に折りたたみ（<details>）が無い。折りたたみの外の短い要点が長い（30行・2,000字を超える）。
  - 画面仕様書の §2 に番号入りの画面イメージ（images/<ID>_numbered.png）が無い。§5 に画面遷移の図（mermaid）が無い。
  - 本文に古い形の改訂の注記「（改訂 YYYY-MM-DD: …）」が残っている（今の形は「〔改修NNN〕」。全文書）。
  - テスト仕様書（03_test_spec.md）のテストケースの表で、「前提条件」「操作」の列が全行同じ文（5行以上。ケースごとの前提・手順を
    書かずに定型文で埋めている。Dolibarrの検証 SCR-057 でレビューまで気づかなかった）。
  - 全角の括弧（（）・「」・『』）の開きと閉じの数が、段落・箇条書きの1項目・表の1行の中で合わない（全文書。バッククォートの中は除く）。
参考:
  - リクエスト仕様書で、チェックと処理の表の行が合わせて --branches 行（既定12）以上あるのに、処理の流れの図（mermaid）が無いリクエスト
    （分岐が多ければ図にする。表の行が多くても一本道なら図は要らない）。
  - 表のセルが --cell 字（既定200。<br>・バッククォートを除いた字数）を超える。文書ごとの件数と最長を出す。
対象外: 改訂履歴の節、コードブロックの中。
"""
import argparse
import os
import re
import sys

SKIP_DIRS = ("templates", "rules", "_work", "crud")
OLD_NOTE = re.compile(r"[（〈(]改訂[ 　]?\d{4}-\d{2}-\d{2}")
SEP = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$")


def targets(paths, everything=False):
    for p in paths:
        if os.path.isdir(p):
            for root, dirs, files in os.walk(p):
                if everything:
                    dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
                for f in sorted(files):
                    if (everything and f.endswith(".md")) or f in ("01_current_spec.md", "02_request_spec.md", "03_test_spec.md"):
                        yield os.path.join(root, f)
        else:
            yield p


def body_lines(text):
    """改訂履歴より前の行を、コードブロックの中かどうかと一緒に返す。"""
    out, code = [], False
    for i, line in enumerate(text.split("\n"), 1):
        if line.startswith("## 改訂履歴"):
            break
        if line.lstrip().startswith("```"):
            code = not code
            out.append((i, line, True))
            continue
        out.append((i, line, code))
    return out


def section(lines, start_pat, level="## "):
    """見出しが start_pat に合う節の行（見出しを除く）を返す。"""
    res, inside = [], False
    for i, line, code in lines:
        if not code and line.startswith(level):
            if inside:
                break
            inside = bool(re.match(start_pat, line))
            continue
        if inside:
            res.append((i, line, code))
    return res


def cells(line):
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return re.split(r"(?<!\\)\|", s)


def visible_len(cell):
    return len(re.sub(r"<br\s*/?>|`", "", cell).strip())


def same_text_columns(lines, names=("前提", "操作"), min_rows=5):
    """表のうち、見出しが names で始まる列が全行同じ文のものを返す（テスト仕様書の定型文の埋め草）。"""
    out, i = [], 0
    rows = [(n, l) for n, l, code in lines if not code]
    while i < len(rows):
        n, line = rows[i]
        if line.lstrip().startswith("|") and i + 1 < len(rows) and SEP.match(rows[i + 1][1]):
            head = [c.strip() for c in cells(line)]
            body, j = [], i + 2
            while j < len(rows) and rows[j][1].lstrip().startswith("|"):
                body.append(cells(rows[j][1]))
                j += 1
            for k, h in enumerate(head):
                if not h.startswith(names) or len(body) < min_rows:
                    continue
                vals = {re.sub(r"\s+", "", b[k]) for b in body if k < len(b)}
                if len(vals) == 1 and next(iter(vals)):
                    out.append(f"テスト仕様書の表（{n}行目から）の「{h}」列が全{len(body)}行同じ文（ケースごとの前提・手順を書く）")
            i = j
            continue
        i += 1
    return out


def unbalanced(lines):
    """全角の括弧の開きと閉じの数が合わない段落・項目・表の行。"""
    out, para = [], []

    def flush():
        if para:
            t = re.sub(r"`[^`]*`", "", "".join(l for _, l in para))
            for a, b in ("（）", "「」", "『』"):
                if t.count(a) != t.count(b):
                    out.append(f"{para[0][0]}行目から: 括弧「{a}{b}」の数が合わない（開き{t.count(a)}・閉じ{t.count(b)}）: {t.strip()[:40]}…")
            para.clear()

    for i, line, code in lines:
        if code or not line.strip():
            flush()
            continue
        if re.match(r"\s*(\||[-*] |#|\d+\. )", line):
            flush()
        para.append((i, line))
        if line.lstrip().startswith(("|", "#")):
            flush()
    flush()
    return out


def check(path, args):
    text = open(path, encoding="utf-8").read()
    lines = body_lines(text)
    name = os.path.basename(path)
    warns = [] if name == "03_test_spec.md" else unbalanced(lines)
    if name == "03_test_spec.md":
        return same_text_columns(lines) + unbalanced(lines)

    unit01 = name == "01_current_spec.md" and re.search(r"/(screens|batches|reports)/", path.replace(os.sep, "/"))
    zero = section(lines, r"## 0\.") if unit01 else []
    if zero:
        short = []
        for i, line, code in zero:
            if line.strip() == "<details>":
                break
            short.append(line)
        if not any(l.strip() == "<details>" for _, l, _ in zero):
            warns.append("§0 要点に折りたたみ（<details>）が無い（短い要点と、詳細の折りたたみに分ける）")
        else:
            n_lines = sum(1 for l in short if l.strip())
            n_chars = sum(len(l) for l in short)
            if n_lines > 30 or n_chars > 2000:
                warns.append(f"§0 の折りたたみの外が長い（{n_lines}行・{n_chars}字。目安30行・2,000字）")

    if name == "01_current_spec.md" and "/screens/" in path.replace(os.sep, "/"):
        s2 = section(lines, r"## 2\.")
        if not any("_numbered.png" in l for _, l, _ in s2):
            warns.append("§2 に番号入りの画面イメージ（images/<ID>_numbered.png）が無い（scripts/spec/numbered_screenshot.cjs）")
        s5 = section(lines, r"## 5\.")
        if not any(l.strip().startswith("```mermaid") for _, l, _ in s5):
            warns.append("§5 に画面遷移の図（mermaid）が無い")

    if name == "02_request_spec.md":
        req, rows, has_fig = None, 0, False
        sub = None

        def flush():
            if req and rows >= args.branches and not has_fig:
                warns.append(f"参考: {req}: チェックと処理の表が{rows}行あるが、処理の流れの図（mermaid）が無い")

        for i, line, code in lines:
            if not code and line.startswith("## "):
                flush()
                m = re.match(r"## (REQ-[A-Z]+-\d+-\d+)", line)
                req, rows, has_fig, sub = (m.group(1) if m else None), 0, False, None
                continue
            if req is None:
                continue
            if line.strip().startswith("```mermaid"):
                has_fig = True
            if not code and line.startswith("### "):
                sub = line
                continue
            if sub and re.match(r"### [34]\.", sub) and line.startswith("|") and not SEP.match(line):
                rows += 1
        flush()
        # 見出し行を数えないよう、表ごとに1行引く代わりに目安を高めにしている（--branches）。

    long_cells = []
    for i, line, code in lines:
        if code or not line.lstrip().startswith("|") or SEP.match(line):
            continue
        for c in cells(line):
            n = visible_len(c)
            if n > args.cell:
                long_cells.append((i, n))
    if long_cells:
        top = max(long_cells, key=lambda x: x[1])
        warns.append(f"参考: 表のセルが{args.cell}字を超える: {len(long_cells)}か所（最長 {top[1]}字・{top[0]}行。表の下の注に出すか、行を分ける）")
        if args.list:
            for i, n in long_cells:
                warns.append(f"  {i}行: {n}字")

    old = [i for i, line, code in lines if not code and OLD_NOTE.search(line)]
    if old:
        warns.append(f"古い形の改訂の注記: {len(old)}行（{', '.join(map(str, old[:5]))}{' …' if len(old) > 5 else ''}。今の形は「〔改修NNN〕」）")
    return warns


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--cell", type=int, default=200, help="表のセルの字数の目安（既定200）")
    ap.add_argument("--branches", type=int, default=12, help="図を求めるチェックと処理の表の行数（既定12）")
    ap.add_argument("--list", action="store_true", help="長い表のセルを1か所ずつ出す")
    ap.add_argument("--all", action="store_true", help="ディレクトリの下のすべての .md を対象にする（棚卸しの一覧類も）")
    args = ap.parse_args()
    total = notes = files = seen = 0
    for path in targets(args.paths, args.all):
        seen += 1
        w = check(path, args)
        if w:
            files += 1
            for x in w:
                if x.startswith("  "):
                    print(f"    {x.strip()}")
                    continue
                if x.startswith("参考: "):
                    notes += 1
                else:
                    total += 1
                    x = "警告: " + x
                print(f"{path}: {x}")
    skipped = sum(f.endswith(".md") for p in args.paths if os.path.isdir(p) for _, _, fs in os.walk(p) for f in fs
                  if not args.all and f not in ("01_current_spec.md", "02_request_spec.md", "03_test_spec.md"))
    print(f"警告: {total}件、参考: {notes}件（指摘のある文書 {files} / 点検した文書 {seen}。対象外で飛ばした.md {skipped}）")
    if not seen:
        print("点検した文書がありません（フォルダの指定を確かめてください）")
        return 2
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
