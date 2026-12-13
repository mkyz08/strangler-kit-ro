#!/usr/bin/env python3
"""改修の変更仕様（Spec Kit の spec.md）の「変更前 / 変更後」の表を、正本（現行仕様書）と照合し、正本に適用する。

改修では`docs/`の現行仕様書が正本で、`specs/NNN-<変更名>/spec.md`は差分である（`docs/rules/modification_with_speckit.md`）。
spec.md の「### 変更前 / 変更後」の表を、正本の文章の置き換えそのものとして書く。そうすれば、承認された差分と正本に入る文章が
食い違わない（Kartrisの検証 C-128。要約で書いた「変更後」は、改訂のときに作文し直すことになり、承認したものと一致しなかった）。

表の形（列の順は固定。セルの中の`|`は`\\|`と書く）:

  | No | 文書 | 変更前（正本の文章） | 変更後（書き換え後の文章） |
  |---|---|---|---|
  | 1 | `docs/screens/SCR-036_顧客一覧/01_current_spec.md` | 旧い文章 | 新しい文章（改訂 YYYY-MM-DD: NNN-<変更名>） |
  | 2 | `docs/課題台帳.md`（行: FND-SCR-036-01） | 旧い文章 | 新しい文章 |
  | 3 | `docs/screens/.../01_current_spec.md` | 消す文章 | （削除） |
  | 4 | `docs/screens/.../01_current_spec.md`（表の末尾: ## 改訂履歴） | （追加） | 足す行 |
  | 5 | `docs/screens/.../03_test_spec.md` | 見たが変えない文章 | （変更なし） |

- 文書の`（行: <語>）`: その語を含む行だけで探す（同じ文章が他の行にもある台帳・一覧に使う）。
- `（削除）`: 変更前の文章を消す。消した後の行が空（または箇条書きの`-`だけ）になれば、その行も消す。
- `（追加）`: 文書の`（表の末尾: <見出し>）`で、その見出しの後の最初の表の最後の行の次に、変更後を1行足す。
- `（変更なし）`: 影響を調べて、変えないと決めた箇所。`--search`で「未対応」に出さないために書く。
- 変更後に`<後で書く: …>`があれば、まだ書けない行（実機の結果・コミットID等）。`--apply`しない。`--after`では誤り。

使い方（プロジェクトのルートで）:

  python3 -I scripts/spec/check_change.py <spec.md> --before
      改訂の前: 変更前が正本にちょうど1回あり、変更後がまだ無いこと
  python3 -I scripts/spec/check_change.py <spec.md> --apply
      変更前を変更後に置き換える（`<後で書く: …>`の行は飛ばす）
  python3 -I scripts/spec/check_change.py <spec.md> --after
      改訂の後: 変更前が残っておらず、変更後がちょうど1回あること
  python3 -I scripts/spec/check_change.py <spec.md> --search 語 [語 ...]
      `docs/`の中で語を含む行のうち、表のどの行も触れていない行を「未対応」として出す。
      影響する現行仕様の洗い出しの漏れを見つける（語は台帳ID・旧い文言・直すバグの言い回し等）

終了コード: 問題なし 0、問題あり 1。
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

LATER = re.compile(r"<後で書く[:：][^>]*>")
ADD, DELETE, KEEP = "（追加）", "（削除）", "（変更なし）"


def split_cells(line: str) -> list[str]:
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|") and not body.endswith("\\|"):
        body = body[:-1]
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", body)]


def parse_rows(spec: Path) -> list[dict]:
    text = spec.read_text(encoding="utf-8")
    m = re.search(r"^###\s*変更前\s*/\s*変更後\s*$", text, re.M)
    if not m:
        sys.exit(f"{spec}: 「### 変更前 / 変更後」の節が無い")
    rows = []
    for line in text[m.end():].splitlines():
        if line.startswith("#"):
            break
        if not line.startswith("|"):
            continue
        cells = split_cells(line)
        if len(cells) < 4 or not cells[0].isdigit():
            continue
        pm = re.match(r"`([^`]+)`(?:（行:\s*(.+?)）)?(?:（表の末尾:\s*(.+?)）)?$", cells[1])
        if not pm:
            sys.exit(f"No.{cells[0]}: 文書の列は`パス`、`パス`（行: 語）、`パス`（表の末尾: 見出し）のどれか: {cells[1]}")
        rows.append({"no": cells[0], "path": pm.group(1), "scope": pm.group(2), "heading": pm.group(3),
                     "before": cells[2], "after": cells[3]})
    if not rows:
        sys.exit(f"{spec}: 変更前 / 変更後の表に行が無い")
    return rows


def scoped(text: str, scope: str | None) -> str:
    return text if scope is None else "\n".join(l for l in text.splitlines() if scope in l)


def apply_row(r: dict, text: str) -> tuple[str, str | None]:
    """1行を適用した本文と、誤りの説明（無ければNone）を返す。"""
    lines = text.split("\n")
    if r["before"] == ADD:
        if not r["heading"]:
            return text, "（追加）には文書の列に（表の末尾: 見出し）が要る"
        try:
            h = next(i for i, l in enumerate(lines) if l.strip() == r["heading"].strip())
        except StopIteration:
            return text, f"見出しが無い: {r['heading']}"
        i = h + 1
        while i < len(lines) and not lines[i].startswith("|"):
            if lines[i].startswith("#"):
                return text, f"見出しの後に表が無い: {r['heading']}"
            i += 1
        while i < len(lines) and lines[i].startswith("|"):
            i += 1
        lines.insert(i, r["after"])
        return "\n".join(lines), None
    for i, l in enumerate(lines):
        if r["before"] in l and (r["scope"] is None or r["scope"] in l):
            if r["after"] == DELETE:
                rest = l.replace(r["before"], "", 1)
                if rest.strip() in ("", "-", "*"):
                    del lines[i]
                else:
                    lines[i] = rest
            else:
                lines[i] = l.replace(r["before"], r["after"], 1)
            return "\n".join(lines), None
    return text, "変更前が見つからない（表のセルに改行は書けないので、1行の中の文章を指定する）"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec", type=Path)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--before", action="store_true")
    g.add_argument("--apply", action="store_true")
    g.add_argument("--after", action="store_true")
    g.add_argument("--search", nargs="+", metavar="語")
    ap.add_argument("--root", type=Path, default=Path("."), help="プロジェクトのルート（既定: 今のディレクトリ）")
    args = ap.parse_args()
    rows = parse_rows(args.spec)
    root = args.root
    errors: list[str] = []

    if args.search:
        by_path: dict[str, list[dict]] = {}
        for r in rows:
            by_path.setdefault(r["path"], []).append(r)
        hits = 0
        for f in sorted((root / "docs").rglob("*.md")):
            rel = f.relative_to(root).as_posix()
            if "/_work/" in rel or rel.startswith(("docs/templates/", "docs/rules/")) or rel == "docs/検証記録.md":
                continue
            for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
                if not any(w in line for w in args.search):
                    continue
                hits += 1
                covered = any((r["before"] != ADD and r["before"] in line
                               and (r["scope"] is None or r["scope"] in line))
                              or (r["after"] not in (DELETE, KEEP) and r["after"] in line)
                              for r in by_path.get(rel, []))
                if not covered:
                    errors.append(f"未対応 {rel}:{i}: {line.strip()[:120]}")
        print(f"語を含む行: {hits}、表のどの行も触れていない行: {len(errors)}")
    else:
        texts: dict[str, str] = {}
        later = []
        for r in rows:
            path = root / r["path"]
            if not path.exists():
                errors.append(f"No.{r['no']}: 文書が無い: {r['path']}")
                continue
            text = texts.setdefault(r["path"], path.read_text(encoding="utf-8"))
            if LATER.search(r["after"]):
                later.append(r["no"])
            hay = scoped(text, r["scope"])
            nb = hay.count(r["before"]) if r["before"] != ADD else 0
            na = hay.count(r["after"]) if r["after"] not in (DELETE, KEEP) else 0
            if args.before:
                if r["before"] != ADD and nb != 1:
                    errors.append(f"No.{r['no']}: 変更前が正本に{nb}回（1回であること）: {r['before'][:80]}")
                if na and r["after"] not in r["before"]:
                    errors.append(f"No.{r['no']}: 変更後がもう正本にある: {r['after'][:80]}")
            elif args.apply:
                if r["after"] == KEEP or LATER.search(r["after"]):
                    continue
                if r["before"] != ADD and nb != 1:
                    errors.append(f"No.{r['no']}: 変更前が{nb}回のため適用しない: {r['before'][:80]}")
                    continue
                new, err = apply_row(r, text)
                if err:
                    errors.append(f"No.{r['no']}: {err}")
                    continue
                texts[r["path"]] = new
                print(f"No.{r['no']}: 適用した: {r['path']}")
            elif args.after:
                if r["after"] == KEEP:
                    if nb != 1:
                        errors.append(f"No.{r['no']}: （変更なし）の文章が正本に{nb}回: {r['before'][:80]}")
                    continue
                if r["before"] != ADD and nb and r["before"] not in r["after"]:
                    errors.append(f"No.{r['no']}: 変更前が正本に残っている（{nb}回）: {r['before'][:80]}")
                if r["after"] != DELETE and na != 1:
                    errors.append(f"No.{r['no']}: 変更後が正本に{na}回（1回であること）: {r['after'][:80]}")
        if args.apply:
            for p, t in texts.items():
                if (root / p).read_text(encoding="utf-8") != t:
                    (root / p).write_text(t, encoding="utf-8")
        if later:
            msg = f"変更後が<後で書く: …>の行: No.{'・'.join(later)}"
            (errors.append if args.after else print)(msg)
        print(f"行の数: {len(rows)}")

    for e in errors:
        print(e)
    print("問題なし" if not errors else f"問題 {len(errors)} 件")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
