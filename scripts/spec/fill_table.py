#!/usr/bin/env python3
"""TSVの行から、テンプレートの表を埋めた一覧（仕様単位一覧・画面一覧・帳票一覧・テーブル一覧等）を作る。

棚卸しの結果（サブエージェントのTSV、棚卸しスクリプトの出力）を、件数の多い一覧へ写し間違えずに移すためのもの。

使い方:
  python3 -I scripts/spec/fill_table.py --tsv <行.tsv> --heading "## 仕様単位一覧" --out docs/仕様単位一覧.md \\
      [--template docs/templates/units_inventory_template.md] [--default ステータス=未着手] [--number] [--force] [--dry-run]

- TSVの1行目は列名。表の見出しの「（…）」より前と一致させる（例: 「種類（業務/マスタ…）」は「種類」）。並びは表と違ってよい。
  「（…）」の前が同じ列が2つある表（テーブル一覧の「使用単位（参照）」「使用単位（更新）」）では、「（…）」まで書く。
  表に無い列名・表の中で重なる列名・列の数が合わない行・IDの重複は、書かずに行番号を出して止まる（終了コード1）。TSVに無い列は空欄か`--default`の値にする。
- --out のファイルが無ければ --template から作る。あれば、その見出しの表の行だけを入れ替える（ほかの節は変えない）。
  表に既に中身のある行があるときは止まる（人が書き足した列を消さないため。作り直すなら --force）。
- 同じファイルに表が複数ある場合（画面一覧の§1・§2等）は、見出しを変えて繰り返し流す。
- --number: 列「ID」が空の行に、「種類」から番号を振る（画面=SCR、バッチ=BAT、帳票=RPT、外部連携=IF。書いてある番号の次から）。
- 値の中の縦棒は`\\|`にする。改行はTSVに書けないので`<br>`と書く。
"""
import argparse
import os
import re
import sys

KINDS = {"画面": "SCR", "バッチ": "BAT", "帳票": "RPT", "外部連携": "IF"}


def cells(line):
    s = line.strip()
    s = s[1:] if s.startswith("|") else s
    s = s[:-1] if s.endswith("|") and not s.endswith("\\|") else s
    return [c.strip() for c in re.split(r"(?<!\\)\|", s)]


def short(name):
    return re.split(r"[（(]", name, maxsplit=1)[0].strip() or name.strip()


def columns(row):
    """列名の一覧。括弧の前だけの名前にする。重なる列（「使用単位（参照）」「使用単位（更新）」等）は、括弧まで含めた名前にする。"""
    full = [re.sub(r"\s+", "", c) for c in row]
    s = [short(c) for c in row]
    return [f if s.count(c) > 1 else c for f, c in zip(full, s)]


def find_table(lines, heading):
    """見出しの節の最初の表の（見出し行, 行の始まり, 行の終わり）。"""
    try:
        i = next(n for n, l in enumerate(lines) if l.strip() == heading.strip())
    except StopIteration:
        sys.exit(f"見出しが無い: {heading}")
    level = len(heading) - len(heading.lstrip("#"))
    for n in range(i + 1, len(lines) - 1):
        m = re.match(r"(#+) ", lines[n])
        if m and len(m.group(1)) <= level:
            break
        if lines[n].lstrip().startswith("|") and re.fullmatch(r"\s*\|[-| :]+\|\s*", lines[n + 1]):
            end = n + 2
            while end < len(lines) and lines[end].lstrip().startswith("|"):
                end += 1
            return n, n + 2, end
    sys.exit(f"見出し「{heading}」の節に表が無い")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--tsv", required=True)
    ap.add_argument("--heading", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--template")
    ap.add_argument("--default", action="append", default=[], metavar="列=値")
    ap.add_argument("--number", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    src = a.out if os.path.exists(a.out) else a.template
    if not src:
        sys.exit(f"{a.out} が無い。--template を指定する")
    lines = open(src, encoding="utf-8").read().split("\n")
    head, start, end = find_table(lines, a.heading)
    cols = columns(cells(lines[head]))
    norm = lambda c: re.sub(r"\s+", "", c) if re.sub(r"\s+", "", c) in cols else short(c)
    old = [l for l in lines[start:end] if any(cells(l))]
    # テンプレートの例の行（<…>の仮の値だけ・ステータスの既定だけ）は中身とみなさない
    old = [l for l in old if [c for c in cells(l) if c and "<" not in c and c != "未着手"]]
    if old and not a.force:
        sys.exit(f"{a.out} の表に既に{len(old)}行ある。作り直すなら --force（人が書き足した内容は消える）")

    errors, rows = [], []
    text = open(a.tsv, encoding="utf-8-sig").read().splitlines()
    if not text:
        sys.exit("TSVが空")
    names = [norm(c) for c in text[0].split("\t")]
    for c in names:
        if c not in cols:
            errors.append(f"1行目: 表に無い列「{c}」（表の列: {'・'.join(cols)}）")
        elif cols.count(c) > 1:
            errors.append(f"1行目: 列「{c}」は表に2つ以上あり、どちらか決められない（表の見出しの「（」より前を変える）")
    if len(set(names)) != len(names):
        errors.append("1行目: 同じ列名が2つある")
    defaults = {}
    for d in a.default:
        k, sep, v = d.partition("=")
        if not sep or norm(k) not in cols:
            errors.append(f"--default {d}: 「列=値」の形でないか、表に無い列")
        defaults[norm(k)] = v
    for no, line in enumerate(text[1:], 2):
        if not line.strip():
            continue
        v = line.split("\t")
        if len(v) != len(names):
            errors.append(f"{no}行目: 列が{len(v)}個（見出しは{len(names)}個）")
            continue
        r = {c: re.sub(r"(?<!\\)\|", r"\\|", x.strip()) for c, x in zip(names, v)}
        for k, d in defaults.items():
            if not r.get(k):
                r[k] = d
        rows.append((no, r))

    idcol = cols[0]
    if a.number and not errors:
        if "ID" not in cols or "種類" not in cols:
            sys.exit("--number は「ID」「種類」の列がある表だけ")
        idcol, last = "ID", {}
        for _, r in rows:
            m = re.fullmatch(r"([A-Z]+)-(\d+)", r.get("ID", ""))
            if m:
                last[m[1]] = max(last.get(m[1], 0), int(m[2]))
        for no, r in rows:
            if r.get("ID"):
                continue
            p = KINDS.get(short(r.get("種類", "")))
            if not p:
                errors.append(f"{no}行目: 種類「{r.get('種類', '')}」から番号の種類を決められない")
                continue
            last[p] = last.get(p, 0) + 1
            r["ID"] = f"{p}-{last[p]:03d}"
    seen = {}
    unique = idcol in ("ID", "SCR-ID", "RPT-ID", "テーブル", "名前")
    for no, r in rows if unique else []:
        k = r.get(idcol, "")
        if not k:
            errors.append(f"{no}行目: 「{idcol}」が空")
        elif k in seen:
            errors.append(f"{no}行目: 「{idcol}」の {k} が{seen[k]}行目と重なる")
        seen.setdefault(k, no)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        sys.exit(1)

    lines[start:end] = ["| " + " | ".join(r.get(c, "") for c in cols) + " |" for _, r in rows]
    if a.dry_run:
        print("\n".join(lines[head:start + len(rows)]))
    else:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
    print(f"{'（試行）' if a.dry_run else ''}{a.out} 「{a.heading}」: {len(rows)}行", file=sys.stderr)


if __name__ == "__main__":
    main()
