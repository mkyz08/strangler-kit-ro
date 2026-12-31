#!/usr/bin/env python3
"""改修の正本の書き換え（`specs/NNN-<変更名>/正本の書き換え.md`）の「変更前 / 変更後」の表を、正本（現行仕様書）と照合し、正本に適用する。

改修では`docs/`の現行仕様書が正本である（`docs/rules/modification_with_speckit.md`）。同じフォルダの spec.md は人が承認する
「何をどう変えるか」（振る舞いの変更前と変更後 B-xx）で、正本の書き換え.md はそれを正本の文章に落とした差分である
（Kartrisの改修010 K-010-6。差分の表を spec.md に書いていたころは、人が正本と見比べないと spec.md を読めなかった）。
正本の書き換え.md の「### 変更前 / 変更後」の表を、正本の文章の置き換えそのものとして書く。そうすれば、承認された変化と正本に入る文章が
食い違わない（Kartrisの検証 C-128。要約で書いた「変更後」は、改訂のときに作文し直すことになり、承認したものと一致しなかった）。
表を spec.md に書いた古い形の変更（Kartrisの001〜009）も、spec.md を渡せばそのまま扱える。

表の形（列の順は固定。セルの中の`|`は`\\|`と書く。正本の中の`\\|`（エスケープした縦棒）そのものは`\\\\|`と書く）:

  | No | 文書 | 変更前（正本の文章） | 変更後（書き換え後の文章） |
  |---|---|---|---|
  | 1 | `docs/screens/SCR-001_<画面名>/01_current_spec.md` | 旧い文章 | 新しい文章〔改修NNN〕 |
  | 2 | `docs/課題台帳.md`（行: FND-SCR-001-01） | 旧い文章 | 新しい文章 |
  | 3 | `docs/screens/.../01_current_spec.md` | 消す文章 | （削除） |
  | 4 | `docs/screens/.../01_current_spec.md`（表の末尾: ## 改訂履歴） | （追加） | 足す行 |
  | 5 | `docs/screens/.../03_test_spec.md` | 見たが変えない文章 | （変更なし） |
  | 6 | `docs/screens/.../02_request_spec.md`（節: ## REQ-SCR-001-03: 登録） | （節の全文） | （削除） |

- 文書の`（行: <語>）`: その語を含む行だけで探す（同じ文章が他の行にもある台帳・一覧に使う）。
- 文書の`（節: <見出し>）`と変更前の`（節の全文）`: 見出しの行から次の同じか上の階層の見出しの前までを、`（削除）`で消すか`（下の文章）`に置き換える
  （受け口・機能を丸ごと無くすとき。1行ずつの置き換えでは、同じ行が何度もある節を消せない。balakaの改修002）。見出しは文書に1つだけあること。
- `（削除）`: 変更前の文章を消す。消した後の行が空（または箇条書きの`-`だけ）になれば、その行も消す。
- `（追加）`: 文書の`（表の末尾: <見出し>）`で、その見出しの後の最初の表の最後の行の次に、変更後を1行足す。
- `（変更なし）`: 影響を調べて、変えないと決めた箇所。`--search`で「未対応」に出さないために書く。
  文章そのものを確かめたい箇所（改修後に誤読されないかを見た箇所等）に使い、それ以外は下の「調べて変えない箇所」に短く書く。

「変更前 / 変更後」の表とは別に、`### 調べて変えない箇所`（`##`でもよい）の表に、検索で当たったが変えないと決めた行を
文書と行の目印（その行に含まれる語）で書ける。`--search`はこの行を「未対応」に出さない。目印が`*`なら文書全体
（他の単位のテーブル定義書のように、文書ごと関係が無いとき）。`--before`・`--after`は、目印が文書にまだあるかを確かめる。

  | 文書 | 行の目印（その行に含まれる語。`*`は文書全体） | 変えない理由 |
  |---|---|---|
  | `docs/screens/SCR-002_<画面名>/01_current_spec.md` | §0 未確定事項の件数 | 件数は変わらない |
  | `docs/tables/<テーブル物理名>_<論理名>.md` | * | 別のテーブルの切り詰め |
- 変更後に`<後で書く: …>`があれば、まだ書けない行（実機の結果・コミットID等）。`--apply`しない。`--after`では誤り。

複数行の文章・新しい節（Kartrisの改修007 K-007-1。表のセルは1行に限られる）:
変更後のセルに`（下の文章）`と書き、表の後の`### 変更後の文章（複数行）`の節に、`#### No.<番号>`の見出しと
コードブロック（```` ``` ````または`~~~`。中は正本に入る文章そのもの）を置く。
  - 文書の`（節の末尾: <見出し>）`と`（追加）`: その見出しの節の終わり（次の同じか上の階層の見出しの前）に足す。新しい節（見出しごと）を足すときに使う。
  - 文書の`（表の末尾: <見出し>）`と`（追加）`: 表の最後に複数の行を足す。
  - 変更前が文章: その文章を複数行の文章に置き換える。`（行: 語）`とは一緒に使えない。

後の行で前の行の変更後をさらに書き換えたとき（K-007-9）: 前の行の変更後に後の行の変更前が含まれていれば、
`--after`は前の行を「No.<後の行> で上書き」と表示して問題に数えず、`--before`は後の行を「No.<前の行> の適用後に現れる」と表示して問題に数えない。

使い方（プロジェクトのルートで）:

  python3 -I scripts/spec/check_change.py <正本の書き換え.md> --before
      改訂の前: 変更前が正本にちょうど1回あり、変更後がまだ無いこと
  python3 -I scripts/spec/check_change.py <正本の書き換え.md> --apply
      変更前を変更後に置き換える（`<後で書く: …>`の行は飛ばす）
  python3 -I scripts/spec/check_change.py <正本の書き換え.md> --after
      改訂の後: 変更前が残っておらず、変更後がちょうど1回あること（適用の後に入れた文の区切りの`<br>`は無いものとして比べる）
  python3 -I scripts/spec/check_change.py <正本の書き換え.md> --search 語 [語 ...] [--scope affected]
      `docs/`の中で語を含む行のうち、表のどの行も触れていない行を「未対応」として出す。
      影響する現行仕様の洗い出しの漏れを見つける（語は台帳ID・旧い文言・変わる前の値・直すバグの言い回し等）。
      `--scope affected`は、表（と「調べて変えない箇所」）の「文書」の列に挙がった文書だけを調べ、その文書の行がすべて`（行: 語）`のとき（台帳・一覧）は
      その語を含む行だけを調べる（一般的な語で他の単位の行が大量に出るとき。
      まず範囲を絞らずに流し、他の単位の行を見てから絞る）
  --only 1,5,12 または 50-78（--before・--apply・--after と一緒に。範囲とカンマを混ぜてよい）
      指定した行だけを扱う。適用の後で表の行を直したとき、直した行だけを適用する
      （`--apply`は適用済みの行〈変更後がもうあり、変更前が無い・`（追加）`の行が既にある〉を「適用済みのため飛ばす」と出して飛ばすので、
      もう一度全体に流しても二重には入らない。Dolibarrの改修001で`（追加）`の24行が二重に入った）
  python3 -I scripts/spec/check_change.py <正本の書き換え.md> --citations --src <改修するソースのディレクトリ> [--base main]
      正本の出典の行番号（`<ファイル名>:<行>`・`:<行>-<行>`）のうち、改修で行がずれた・変わった行を指すものを出す（K-007-4）。
      `--base`（既定: main（無ければ master）と今のブランチの分かれ目）から作業中のファイルまでの`git diff`で、改修したファイルの行の対応を作る。
      表のどれかの行の変更後に書いた出典（改修後の行番号）と、変更前で置き換える行にある出典は出さない。
      ずれた出典は「改修後は :<行>」、変わった行の出典は「改修で変わった行（読み直す）」と出すので、変更表に訂正の行を足す。
      実装の後、変更表を`--before`で確かめる前に流す（`--after`の前にももう一度流す）。
      同じファイルの2つ目以降の範囲（`:265,1584-1607`・`` `:1133`・`:1145` ``）も調べる。
      正本で略した名前で書いた出典（`cyan:812`）は`--alias cyan=pdf_cyan.modules.php`で調べる（何度でも指定できる。
      Dolibarrの改修001で、略した出典とカンマの後の範囲を見ず、ずれた出典を手で洗い出した）
      `--default SCR-057_=htdocs/commande/card.php`（何度でも）を付けると、パスにその語を含む文書の、ファイル名を略した出典（`:45`・
      作成フォーム:1050-2151）も調べる。同じ語で何度も書くと候補が増える（最初のものを優先）。同じ行のファイル名と候補のうち、
      改修前の該当行と文書の行に共通する語が多いものを指すとみなし、決め手が無いものは「どのソースか確かめる」と出す。
      ファイルの総行数（`card.php`（4,105行））も調べる。みなした先が違うことがあるので、抜き取りでソースと照らす。
      `--emit <正本の書き換え_行番号.md>`を付けると、行がずれただけの出典の訂正を変更表の形で書き出す（「読み直す」「どのソースか確かめる」と出たものは
      書かないので、ソースを読んで手で足す）。もうあるファイルを指すと、続きの番号で足す。ずれた出典が多いときに使う（Dolibarrの改修002では1,157行）

--before は、`（追加）`の行について、見出しが文書にあり、その後に表があり、足す行のセルの数が表の見出しの列の数と
同じことも確かめる（無い・合わないときは、書式の準備として節・表を足すか、行を直す）。
--before は、「影響する現行仕様」の表（最後の列が「変更前 / 変更後」のNo。`1・7`・`17〜30`）の No が変更表にあって文書が合うこと、
変更表のどの行もどこかの影響の行から引かれていることも確かめる（Kartrisの改修008 K-008-1。変更表に行を足したときにずれた）。
--search は、複数行の変更後（`（下の文章）`）の中の行と同じ行を、適用の後は表が触れた行とみなす（K-008-2）。
--citations は、「調べて変えない箇所」の目印に書いた出典（`ProductsBLL.vb:184-201`）を、読み直して変えないと決めたものとして出さない（K-008-3）。
--before は、「影響する現行仕様」の表に「振る舞い（spec.md）」の列があり、同じフォルダの spec.md に「振る舞いの変更前と変更後」の表があれば、
各行の振る舞い（`B-01・B-03`・`B-03〜B-06`。記録だけの行は`—（記録）`、改修の途中で見つけた正本の訂正は`—（訂正）`〈K-012-2〉）が
spec.md の B-xx を指すこと（エラー）と、spec.md のどの B-xx もどこかの行から指されていること（警告）も確かめる（K-010-6）。
正本を変えない振る舞い（「変えないこと」の B-xx）は、「調べて変えない箇所」の理由に B-xx を書けば指されたとみなす（K-012-1）。

終了コード: 問題なし 0、問題あり 1。
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

LATER = re.compile(r"<後で書く[:：][^>]*>")
ADD, DELETE, KEEP = "（追加）", "（削除）", "（変更なし）"
BLOCK = "（下の文章）"
SECTION = "（節の全文）"
EMIT_HEAD = """# 正本の書き換え: 行がずれた出典の訂正

改修でソースの行が増減し、正本が引く出典の行番号がずれたものの訂正だけを集めた表（振る舞いの変化は含まない。振る舞いの変化は`正本の書き換え.md`）。<br>
`check_change.py --citations --emit`で作った。`正本の書き換え.md`より先に`--before`→`--apply`→`--after`する。

### 変更前 / 変更後

| No | 文書 | 変更前（正本の文章） | 変更後（書き換え後の文章） |
|---|---|---|---|
"""


def split_cells(line: str) -> list[str]:
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|") and not body.endswith("\\|"):
        body = body[:-1]
    body = body.replace("\\\\|", "\0")  # `\\|` は正本の`\|`そのもの
    return [c.strip().replace("\\|", "|").replace("\0", "\\|") for c in re.split(r"(?<!\\)\|", body)]


def parse_blocks(text: str) -> dict[str, str]:
    """「### 変更後の文章（複数行）」の節の`#### No.<番号>`ごとのコードブロックの中身を読む。"""
    m = re.search(r"^###\s*変更後の文章.*$", text, re.M)
    if not m:
        return {}
    blocks: dict[str, str] = {}
    lines = text[m.end():].split("\n")
    i, no = 0, None
    while i < len(lines):
        l = lines[i]
        if re.match(r"^#{1,3}\s", l):
            break
        hm = re.match(r"^####\s*No\.?\s*(\d+)", l)
        if hm:
            no = hm.group(1)
        fm = re.match(r"^(`{3,}|~{3,})", l)
        if fm and no is not None:
            fence, body = fm.group(1), []
            i += 1
            while i < len(lines) and not lines[i].startswith(fence):
                body.append(lines[i])
                i += 1
            if no in blocks:
                sys.exit(f"変更後の文章: No.{no} が2つある")
            blocks[no] = "\n".join(body)
            no = None
        i += 1
    return blocks


def parse_rows(spec: Path) -> list[dict]:
    text = spec.read_text(encoding="utf-8")
    blocks = parse_blocks(text)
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
        pm = re.match(r"`([^`]+)`(?:（行:\s*(.+?)）)?(?:（(表の末尾|節の末尾|節):\s*(.+?)）)?$", cells[1])
        if not pm:
            sys.exit(f"No.{cells[0]}: 文書の列は`パス`、`パス`（行: 語）、`パス`（表の末尾: 見出し）、`パス`（節の末尾: 見出し）のどれか: {cells[1]}")
        after = cells[3]
        if after == BLOCK:
            if cells[0] not in blocks:
                sys.exit(f"No.{cells[0]}: 変更後が（下の文章）だが、「### 変更後の文章（複数行）」に #### No.{cells[0]} のコードブロックが無い")
            if pm.group(2):
                sys.exit(f"No.{cells[0]}: （下の文章）は（行: 語）と一緒に使えない")
            after = blocks[cells[0]]
        if pm.group(3) == "節の末尾" and cells[2] != ADD:
            sys.exit(f"No.{cells[0]}: （節の末尾: 見出し）は変更前が（追加）のときだけ使える")
        rows.append({"no": cells[0], "path": pm.group(1), "scope": pm.group(2), "heading": pm.group(4),
                     "where": (pm.group(3) or "").replace("の末尾", "") or None,
                     "section": pm.group(3) == "節", "before": cells[2], "after": after})
        if (pm.group(3) == "節") != (cells[2] == SECTION):
            sys.exit(f"No.{cells[0]}: （節: 見出し）と変更前の（節の全文）は組で使う")
    if not rows:
        sys.exit(f"{spec}: 変更前 / 変更後の表に行が無い")
    return rows


def parse_keeps(spec: Path) -> list[dict]:
    """「調べて変えない箇所」の表（文書・行の目印・理由）を読む。無ければ空。"""
    text = spec.read_text(encoding="utf-8")
    m = re.search(r"^#{2,3}\s*調べて変えない箇所\s*$", text, re.M)
    if not m:
        return []
    keeps = []
    for line in text[m.end():].splitlines():
        if line.startswith("#"):
            break
        if not line.startswith("|") or re.fullmatch(r"\|[\s|:-]*", line.strip()):
            continue
        cells = split_cells(line)
        pm = re.fullmatch(r"`([^`]+)`", cells[0]) if cells else None
        if not pm or len(cells) < 2 or not cells[1]:
            continue  # 見出しの行・空の行
        keeps.append({"path": pm.group(1), "mark": cells[1], "reason": cells[2] if len(cells) > 2 else ""})
    return keeps


def parse_affected(spec: Path) -> list[dict] | None:
    """「影響する現行仕様」の表（文書・箇所・種類・「変更前 / 変更後」のNo）を読む。節が無ければ None。
    No の列は`1・7`・`17〜30`・`10-15`の組み合わせ。`—`・空は「変更表の行が無い」（撮り直しだけ等）。文書の`同上`は前の行の文書。
    文書の列に複数の文書を書いてよい（`docs/x/01_current_spec.md`・`02_request_spec.md`。名前だけのものは1つ目と同じフォルダ）。"""
    text = spec.read_text(encoding="utf-8")
    m = re.search(r"^#{2,3}\s*影響する現行仕様\s*$", text, re.M)
    if not m:
        return None
    out, prev, beh_col = [], None, None
    for line in text[m.end():].splitlines():
        if line.startswith("#"):
            break
        if not line.startswith("|") or re.fullmatch(r"\|[\s|:-]*", line.strip()):
            continue
        cells = split_cells(line)
        if cells and cells[0] == "文書":
            beh_col = next((i for i, c in enumerate(cells) if c.startswith("振る舞い")), None)
            continue
        if len(cells) < 4:
            continue
        # 文書の列に`a/01.md`・`02.md`のように複数の文書を書いたとき、2つ目からの名前だけのものは1つ目と同じフォルダ
        names = re.findall(r"`([^`]+\.md)`", cells[0])
        if names:
            base = names[0].rsplit("/", 1)[0] + "/" if "/" in names[0] else ""
            paths = {names[0]} | {n if "/" in n else base + n for n in names[1:]}
        elif cells[0] in ("同上", "〃") and prev:
            paths = prev
        else:
            continue
        prev = paths
        nos: set[str] = set()
        for part in re.split(r"[・、,，\s]+", cells[-1]):
            rm = re.fullmatch(r"(\d+)\s*[-〜~]\s*(\d+)", part)
            if rm:
                nos |= {str(n) for n in range(int(rm.group(1)), int(rm.group(2)) + 1)}
            elif part.isdigit():
                nos.add(part)
        beh = cells[beh_col] if beh_col is not None and beh_col < len(cells) - 1 else None
        out.append({"paths": paths, "where": cells[1], "nos": nos, "beh": beh})
    return out


BEH_ID = re.compile(r"B-(\d+)")
BEH_RECORD = "—（記録）"
# 振る舞いに当たらない行: 記録だけ・改修の途中で見つけた正本の訂正（古い出典等。Kartrisの改修012 K-012-2）
BEH_NONE = (BEH_RECORD, "—（訂正）")


def parse_behaviors(spec: Path) -> list[str] | None:
    """承認する仕様（正本の書き換え.md と同じフォルダの spec.md）の「振る舞いの変更前と変更後」の表の B-xx を読む。
    本書が spec.md そのもの（変更表を spec.md に書いた古い形）か、表が無ければ None。"""
    if spec.name == "spec.md":
        return None
    sp = spec.with_name("spec.md")
    if not sp.exists():
        return None
    text = sp.read_text(encoding="utf-8")
    m = re.search(r"^#{2,3}\s*振る舞いの変更前と変更後", text, re.M)
    if not m:
        return None
    ids = []
    for line in text[m.end():].splitlines():
        if line.startswith("#"):
            break
        if line.startswith("|"):
            cells = split_cells(line)
            if cells and re.fullmatch(r"B-\d+", cells[0]):
                ids.append(cells[0])
    return ids or None


def expand_behaviors(cell: str) -> set[str]:
    """`B-01・B-03`・`B-03〜B-06`（`B-03〜06`も可）を B-xx の集合にする。"""
    out: set[str] = set()
    for a, b in re.findall(r"B-(\d+)\s*[〜~-]\s*(?:B-)?(\d+)", cell):
        w = len(a)
        out |= {f"B-{n:0{w}d}" for n in range(int(a), int(b) + 1)}
    cell = re.sub(r"B-\d+\s*[〜~-]\s*(?:B-)?\d+", "", cell)
    out |= {f"B-{n}" for n in BEH_ID.findall(cell)}
    return out


def check_behaviors(affected: list[dict], ids: list[str], keeps: list[dict] | None = None) -> tuple[list[str], list[str]]:
    """影響の表の「振る舞い」の列が spec.md の B-xx を指すこと（エラー）、spec.md のどの B-xx もどこかで使われること（警告）。
    承認していない変更が正本に入るのと、承認した変化の正本の改訂漏れを見つける（Kartrisの改修010 K-010-6）。
    正本を変えない振る舞い（「変えないこと」の B-xx）は、「調べて変えない箇所」の理由に B-xx を書くと使われたとみなす（K-012-1）。"""
    errors, warns, used = [], [], set()
    known = set(ids)
    if any(a["beh"] is None for a in affected):
        return ["影響する現行仕様: 「振る舞い（spec.md）」の列が無い（spec.md に「振る舞いの変更前と変更後」がある変更では、各行に B-xx を書く）"], []
    for a in affected:
        label = "・".join(sorted(a["paths"]))
        cell = a["beh"].strip()
        if cell in BEH_NONE:
            continue
        refs = expand_behaviors(cell)
        if not refs:
            errors.append(f"影響する現行仕様: {label}（{a['where'][:30]}）の振る舞いが B-xx でも{"・".join(BEH_NONE)}でもない: {cell or '（空）'}")
        for b in sorted(refs - known):
            errors.append(f"影響する現行仕様: {label}（{a['where'][:30]}）の {b} が spec.md に無い")
        used |= refs
    for k in keeps or []:
        used |= expand_behaviors(k["reason"]) & known
    for b in ids:
        if b not in used:
            warns.append(f"警告: spec.md の {b} を指す書き換えが無い（正本の改訂漏れか、正本を変えない振る舞いかを確かめる。変えない振る舞いなら、「調べて変えない箇所」の理由に B-xx を書く）")
    return errors, warns


def check_affected(affected: list[dict], rows: list[dict]) -> list[str]:
    """影響の表の No が変更表にあり文書が合うこと、変更表のどの行もどこかの影響の行から引かれていること（Kartrisの改修 K-008-1）。"""
    errors = []
    by_no = {r["no"]: r for r in rows}
    cited: set[str] = set()
    for a in affected:
        for n in sorted(a["nos"], key=int):
            cited.add(n)
            r = by_no.get(n)
            label = "・".join(sorted(a["paths"]))
            if r is None:
                errors.append(f"影響する現行仕様: {label}（{a['where'][:30]}）の No.{n} が変更表に無い")
            elif r["path"] not in a["paths"]:
                errors.append(f"影響する現行仕様: {label}（{a['where'][:30]}）の No.{n} は変更表では別の文書（{r['path']}）")
    missing = [r["no"] for r in rows if r["no"] not in cited]
    if missing:
        errors.append(f"影響する現行仕様: どの行からも引かれていない変更表の行: No.{'・'.join(missing)}（変更表に行を足したら影響の表の No の列にも足す）")
    return errors


def scoped(text: str, scope: str | None) -> str:
    return text if scope is None else "\n".join(l for l in text.splitlines() if scope in l)


def check_add_target(r: dict, text: str) -> str | None:
    """（追加）の行の行き先（見出し・その後の表・列の数）を確かめ、誤りの説明（無ければNone）を返す。"""
    if not r["heading"]:
        return "（追加）には文書の列に（表の末尾: 見出し）か（節の末尾: 見出し）が要る"
    lines = text.split("\n")
    try:
        h = next(i for i, l in enumerate(lines) if l.strip() == r["heading"].strip())
    except StopIteration:
        return f"見出しが無い（書式の準備として節を足す）: {r['heading']}"
    if r["where"] == "節":
        return None
    i = h + 1
    while i < len(lines) and not lines[i].startswith("|"):
        if lines[i].startswith("#"):
            return f"見出しの後に表が無い（書式の準備として表を足す）: {r['heading']}"
        i += 1
    if i >= len(lines):
        return f"見出しの後に表が無い（書式の準備として表を足す）: {r['heading']}"
    ncol = len(split_cells(lines[i]))
    for row in r["after"].split("\n"):
        nrow = len(split_cells(row))
        if not row.startswith("|") or ncol != nrow:
            return f"足す行のセルが{nrow}個、表の見出しは{ncol}列（または表の行でない）: {r['heading']}: {row[:40]}"
    return None


def section_end(lines: list[str], h: int) -> int:
    """見出し h の節の終わり（次の同じか上の階層の見出しの行。無ければ末尾）。コードブロックの中の#は見出しとみなさない。"""
    level = len(lines[h]) - len(lines[h].lstrip("#"))
    fence = None
    for i in range(h + 1, len(lines)):
        fm = re.match(r"^(`{3,}|~{3,})", lines[i])
        if fm:
            fence = None if fence and lines[i].startswith(fence) else (fence or fm.group(1))
            continue
        if fence:
            continue
        m = re.match(r"^(#+)\s", lines[i])
        if m and len(m.group(1)) <= level:
            return i
    return len(lines)


def find_section(text: str, heading: str) -> list[tuple[int, int]]:
    """見出しが一致する節の（始まり, 終わり）の行の範囲。コードブロックの中は見出しとみなさない。"""
    lines, fence, out = text.split("\n"), None, []
    for i, l in enumerate(lines):
        fm = re.match(r"^(`{3,}|~{3,})", l)
        if fm:
            fence = None if fence and l.startswith(fence) else (fence or fm.group(1))
        elif not fence and l.strip() == heading.strip():
            out.append((i, section_end(lines, i)))
    return out


BR = re.compile(r"<br>\n?[ \t]*")


def unbroken(s: str) -> str:
    """文の区切りの`<br>`（と直後の改行・字下げ）を除く。適用の後に`split_sentences.py --fix`で入れても、同じ文章とみなすため"""
    return BR.sub("", s)


def chain_order(rows: list[dict]) -> list[dict]:
    """行番号の直しのように、ある行の変更後が別の行の変更前と同じになる組（267→270、270→273）は、後ろの行から適用する。
    表の順に当てると、同じ文章が2つになって次の行が当てられなくなる（balakaの改修002）。"""
    by_before = {(r["path"], r["before"]): r for r in rows if r["before"] != ADD}
    done: set[int] = set()
    out: list[dict] = []
    for r in rows:
        chain: list[dict] = []
        x = r
        while x is not None and id(x) not in done:
            done.add(id(x))
            chain.append(x)
            x = by_before.get((x["path"], x["after"]))
        out += reversed(chain)
    return out


def apply_row(r: dict, text: str) -> tuple[str, str | None]:
    """1行を適用した本文と、誤りの説明（無ければNone）を返す。"""
    lines = text.split("\n")
    if r.get("section"):
        found = find_section(text, r["heading"])
        if len(found) != 1:
            return text, f"節が{len(found)}個（1個であること）: {r['heading']}"
        h, e = found[0]
        new = [] if r["after"] == DELETE else r["after"].split("\n") + ([""] if e < len(lines) else [])
        lines[h:e] = new
        return "\n".join(lines), None
    if r["before"] == ADD:
        if not r["heading"]:
            return text, "（追加）には文書の列に（表の末尾: 見出し）か（節の末尾: 見出し）が要る"
        try:
            h = next(i for i, l in enumerate(lines) if l.strip() == r["heading"].strip())
        except StopIteration:
            return text, f"見出しが無い: {r['heading']}"
        if r["where"] == "節":
            e = section_end(lines, h)
            j = e
            while j > h + 1 and lines[j - 1].strip() == "":
                j -= 1  # 節の末尾の空行の前に足し、次の見出しとの間に空行を1つ置く
            new = [""] + r["after"].split("\n") + ([""] if e < len(lines) else [])
            lines[j:e] = new
            return "\n".join(lines), None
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


def parse_only(spec: str) -> set[str]:
    want: set[str] = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        m = re.fullmatch(r"(\d+)\s*[-〜~]\s*(\d+)", part)
        if m:
            a, b = int(m.group(1)), int(m.group(2))
            if a > b:
                sys.exit(f"--only: 範囲の向きが逆: {part}")
            want |= {str(n) for n in range(a, b + 1)}
        elif part.isdigit():
            want.add(part)
        else:
            sys.exit(f"--only: 番号でも範囲でもない: {part}")
    return want


def supersede_map(rows: list[dict]) -> dict[str, str]:
    """前の行の番号 → その変更後をさらに書き換える後の行の番号（同じ文書。最初に当たるもの）。"""
    out: dict[str, str] = {}
    for r in rows:
        if r["after"] in (DELETE, KEEP):
            continue
        for s in rows:
            if (s["path"] == r["path"] and int(s["no"]) > int(r["no"]) and s["before"] not in (ADD,)
                    and s["before"] in r["after"]):
                out[r["no"]] = s["no"]
                break
    return out


def touches(a: int, b: int, hunks: list[tuple[int, int, int, int]]) -> bool:
    """改修前の行の範囲 a〜b の中で、行が変わった・足された（範囲の途中に足した）か。"""
    for os_, ol, _ns, _nl in hunks:
        if ol and os_ <= b and os_ + ol - 1 >= a:
            return True
        if not ol and a <= os_ < b:
            return True
    return False


def diff_hunks(root: Path, src: str, base: str) -> dict[str, list[tuple[int, int, int, int]]]:
    """base から作業中のファイルまでの、src の下のファイルごとの差分の塊（旧の開始・旧の行数・新の開始・新の行数）。"""
    def git(*a: str) -> str:
        return subprocess.run(["git", "-C", str(root), "-c", "core.quotepath=false", *a], check=True, capture_output=True,
                              text=True, encoding="utf-8", errors="replace").stdout
    out = git("diff", "-U0", "--no-color", "--no-renames", base, "--", src)
    hunks: dict[str, list] = {}
    cur = None
    prefix = src.rstrip("/") + "/"
    for l in out.splitlines():
        if l.startswith("+++ "):
            path = l[4:].strip()
            path = path[2:] if path.startswith("b/") else None
            cur = path[len(prefix):] if path and path.startswith(prefix) else path
            if cur is not None:
                hunks.setdefault(cur, [])
        elif l.startswith("@@") and cur is not None:
            m = re.match(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", l)
            if m:
                hunks[cur].append((int(m.group(1)), int(m.group(2) or 1), int(m.group(3)), int(m.group(4) or 1)))
    return hunks


def map_line(n: int, hunks: list[tuple[int, int, int, int]]) -> int | None:
    """改修前の行 n の改修後の行（改修で変わった行なら None）。"""
    delta = 0
    for os_, ol, ns, nl in hunks:
        if ol == 0:  # os_ の行の後に足した
            if n > os_:
                delta += nl
                continue
            break
        if n < os_:
            break
        if n < os_ + ol:
            return None
        delta += nl - ol
    return n + delta


def idents(s: str) -> set[str]:
    return set(re.findall(r"[A-Za-z_][A-Za-z_0-9]{4,}", s))


def check_citations(root: Path, src: str, base: str, rows: list[dict], keeps: list[dict] | None = None,
                    aliases: dict[str, str] | None = None, defaults: list[tuple[str, str]] | None = None,
                    ) -> tuple[list[str], int, list[tuple[str, int, str, list[tuple[int, int, str]], list[tuple[int, int]]]]]:
    """ずれた出典を調べる。返す値: 問題の一覧、調べた出典の数、機械的に直せる行（文書・行・行の文章・置き換え・変更表が触れる範囲）。"""
    hunks = {p: h for p, h in diff_hunks(root, src, base).items() if h}
    if not hunks:
        return [], 0, []
    # 正本のうち base の後に足した・変えた行は、改修後の行番号で書いたものとみなして調べない
    new_doc_lines: dict[str, set[int]] = {}
    for path, hs in diff_hunks(root, "docs", base).items():
        new_doc_lines["docs/" + path] = {n for _o, _ol, ns, nl in hs for n in range(ns, ns + nl)}
    by_name: dict[str, list[str]] = {}
    for p in hunks:
        by_name.setdefault(p.rsplit("/", 1)[-1], []).append(p)
    afters = [r["after"] for r in rows if r["after"] not in (DELETE, KEEP)]
    befores = [r for r in rows if r["before"] != ADD]
    aliases = {k: v for k, v in (aliases or {}).items() if v in by_name}
    names = sorted(set(by_name) | set(aliases), key=len, reverse=True)
    num = r"(\d+)(?:\s*[-–〜]\s*(\d+))?"
    pat = re.compile(r"((?:[\w.-]+/)*)(" + "|".join(re.escape(n) for n in names) + r"):" + num)
    # 続きの範囲: `:265,1584-1607`・`:1133`・`:1145`・`:12、:30`（同じファイルの2つ目以降の範囲）
    cont = re.compile(r"`?(?:,\s*|[・、]\s*`?:)" + num)
    # ファイル名を略した出典（`:45`・作成フォーム:1050-2151）。時刻（05:26）・URLのポートは数字・英字の後なので当たらない
    short = re.compile(r"(?<![A-Za-z0-9_.:/\]]):" + num + r"(?![\d:])")
    anyfile = re.compile(r"((?:[\w.-]+/)*)([A-Za-z_][\w-]*(?:\.[\w-]+)*\.[A-Za-z]{1,5})(?![\w.])", re.ASCII)
    total = re.compile(r"((?:[\w.-]+/)*)(" + "|".join(re.escape(n) for n in by_name) + r")`?\s*[（(](?:約|全)?\s*([\d,]+)行")
    listed = subprocess.run(["git", "-C", str(root), "-c", "core.quotepath=false", "ls-files", src], check=True, capture_output=True,
                            text=True, encoding="utf-8").stdout.splitlines()
    old_cache: dict[str, list[str]] = {}

    def old(path: str) -> list[str]:
        """改修前のファイルの行（無いときは空）。"""
        if path not in old_cache:
            o = subprocess.run(["git", "-C", str(root), "show", f"{base}:{src.rstrip('/')}/{path}"], capture_output=True)
            old_cache[path] = o.stdout.decode("utf-8", "replace").split("\n") if o.returncode == 0 else []
        return old_cache[path]

    def total_of(path: str) -> tuple[int, int]:
        f = root / src / path
        return len(old(path)) - 1, f.read_bytes().count(b"\n") if f.exists() else -1

    def resolve(pre: str, name: str) -> list[str] | None:
        if pre.startswith(src.rstrip("/") + "/"):
            pre = pre[len(src.rstrip("/")) + 1:]
        elif re.match(r"(?:legacy|[\w.-]+)/", pre) and not any(p.startswith(pre) or ("/" + pre) in ("/" + p) for p in by_name[name]):
            return None  # 改修するソースの外（参照専用の元のソース legacy/… 等）を指す出典
        cands = [p for p in by_name[name] if ("/" + p).endswith("/" + pre + name)]
        if len(cands) != 1:
            mine = [d for d in dflt if ("/" + d).endswith("/" + pre + name)]
            if mine:  # 名前だけでは決まらないとき、その文書の --default と同じ名前ならそれ（改修していないソースなら調べない）
                return [mine[0]] if mine[0] in hunks else None
            if not cands and any(p.endswith("/" + pre + name) for p in listed):
                return None  # 改修していない別のファイル
        return cands

    def pick(cite_from: int, cite_to: int, line: str, first: str | None) -> tuple[str | None, bool]:
        """略した出典が指すソースと、確からしいか。出典の行と文書の行に共通する語の数で選ぶ（同じ行のファイル名は2点、先に書いた --default は1点の下駄）。"""
        cand = {p: 1 if k == 0 else 0 for k, p in enumerate(dflt)}
        if first:
            cand[first] = 2
        w = idents(line)
        sc = {p: (len(idents("\n".join(old(p)[max(0, cite_from - 2):cite_to + 1])) & w), b)
              for p, b in cand.items() if len(old(p)) > cite_to}
        if not sc:
            return first, False
        best = sorted(sc, key=lambda p: (sum(sc[p]), sc[p][1]), reverse=True)
        tie = len(best) > 1 and sum(sc[best[0]]) == sum(sc[best[1]])
        return best[0], (len(cand) == 1 and not first) or sc[best[0]][0] > 0 and not tie

    errors, hits, fixes = [], 0, []
    for f in sorted((root / "docs").rglob("*.md")):
        rel = f.relative_to(root).as_posix()
        if "/_work/" in rel or rel.startswith(("docs/templates/", "docs/rules/")) or rel == "docs/検証記録.md":
            continue
        fresh = new_doc_lines.get(rel, set())
        dflt = [v for k, v in (defaults or []) if k in rel]
        for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if i in fresh:
                continue
            # 変更表で置き換える範囲。行の全体ではなく、変更前の文章の範囲だけを除く（同じ行の残りの出典を見落とさない）
            cov = []
            for r in befores:
                if r["path"] == rel and r["before"] in line and (r["scope"] is None or r["scope"] in line):
                    k = line.find(r["before"])
                    cov.append((k, k + len(r["before"])))
            found = []  # (出典の文字, 数字の始め, 終わり, 行, 行の終わり, 候補のファイル, 略した出典か)
            used: list[tuple[int, int]] = []

            def spans(m: re.Match, g: int, start: int) -> list[tuple[str, int, int, int, int | None]]:
                out = [(line[start:m.end()], m.start(g), m.end(), int(m.group(g)), int(m.group(g + 1)) if m.group(g + 1) else None)]
                pos = m.end()
                while (c := cont.match(line, pos)):
                    out.append((line[start:c.end()], c.start(1), c.end(), int(c.group(1)), int(c.group(2)) if c.group(2) else None))
                    pos = c.end()
                used.append((start, pos))
                return out

            for m in pat.finditer(line):
                if m.start() > 0 and (line[m.start() - 1].isalnum() or line[m.start() - 1] in "_."):
                    continue  # 長い名前の一部（例: X_CustomersList.ascx.vb）
                sp = spans(m, 3, m.start())
                cands = resolve(m.group(1), aliases.get(m.group(2), m.group(2)))
                if cands is not None:
                    found += [(*x, cands, "") for x in sp]
            if defaults:
                for m in short.finditer(line):
                    if any(s <= m.start() < e for s, e in used):
                        continue
                    sp = spans(m, 1, m.start())
                    # 出典の付かない別の名前（URLの`list.php?…`・SQLの`u.email`等）は数えない
                    files = [x for x in anyfile.finditer(line, 0, m.start())
                             if x.group(2) in by_name and not line.startswith("?", x.end()) or re.match(r":\d", line[x.end():])]
                    first = None
                    if files:  # 同じ行の直前のファイル名
                        pre, name = files[-1].groups()
                        c = resolve(pre, name) if name in by_name else None
                        if c is None or len(c) != 1:
                            continue
                        first = c[0]
                    elif not dflt:
                        continue
                    for x in sp:
                        p, sure = pick(x[3], x[4] or x[3], line, first)
                        if p in hunks:
                            found.append((*x, [p], "略" if sure else "?"))
            edits = []
            for m in total.finditer(line):
                cands = resolve(m.group(1), m.group(2)) if defaults else None
                if not cands:
                    continue
                if len(cands) == 1 and not any(x <= m.start(3) < y for x, y in cov):
                    was, now = total_of(cands[0])
                    if was != now and abs(int(m.group(3).replace(",", "") or 0) - was) <= 1:  # 数え方で1行違うことがある
                        n = f"{now:,}" if "," in m.group(3) else str(now)
                        errors.append(f"出典 {rel}:{i}: {m.group(2)} の行数 {m.group(3)}行 は改修前。改修後は {n}行")
                        edits.append((m.start(3), m.end(3), n))
            for cite, s, e, a, b, cands, short_kind in found:
                hits += 1
                if any(x <= s and e <= y for x, y in cov):
                    continue  # 変更表で置き換える範囲
                if not short_kind and any(cite in x for x in afters):
                    continue  # 変更表で書いた（改修後の行番号の）出典
                if any(k["path"] == rel and k["mark"] != "*" and cite in k["mark"] for k in (keeps or [])):
                    continue  # 「調べて変えない箇所」に出典を書いた（読み直して変えないと決めた。K-008-3）
                if len(cands) != 1:
                    errors.append(f"出典 {rel}:{i}: {cite} は、改修した同じ名前のファイル（{'・'.join(cands or ['候補なし'])}）のどれか決まらない")
                    continue
                h = hunks[cands[0]]
                na = map_line(a, h)
                nb = map_line(b, h) if b else None
                where = f":{a}" + (f"-{b}" if b else "")
                if short_kind:
                    where += f"、{cands[0].rsplit('/', 1)[-1]}とみなした"
                if na is None or (b and nb is None):
                    errors.append(f"出典 {rel}:{i}: {cite}（{where}）の端の行が改修で変わった（読み直す）")
                elif b and touches(a, b, h) and nb - na != b - a:
                    errors.append(f"出典 {rel}:{i}: {cite}（{where}）の範囲の中で行が増減した。改修後は :{na}-{nb}（範囲が合うか読み直す）")
                elif na != a or (b and nb != b):
                    n = f"{na}" + (f"-{nb}" if b else "")
                    unsure = "（どのソースか確かめる）" if short_kind == "?" else ""
                    errors.append(f"出典 {rel}:{i}: {cite}（{where}）は改修前の行。改修後は :{n}{unsure}")
                    if not unsure:
                        edits.append((s, e, n))
            if edits:
                fixes.append((rel, i, line, sorted(edits), cov))
    return errors, hits, fixes


def citation_rows(root: Path, fixes: list) -> tuple[list[str], list[str]]:
    """機械的に直せる出典の、変更表の行（前後の文章を足して、変更前が文書に1回だけ現れるようにする）と、作れなかった行。"""
    out, failed = [], []
    texts: dict[str, str] = {}
    for rel, i, line, edits, cov in fixes:
        text = texts.setdefault(rel, (root / rel).read_text(encoding="utf-8"))
        # 変更表が触れる範囲をまたがないように分ける（またぐと、もう一方を適用した後に変更後が合わなくなる）
        groups: dict[tuple[int, int], list] = {}
        for ed in edits:
            lo = max([y for _x, y in cov if y <= ed[0]], default=0)
            hi = min([x for x, _y in cov if x >= ed[1]], default=len(line))
            groups.setdefault((lo, hi), []).append(ed)
        for (lo, hi), eds in groups.items():
            a, b = max(lo, eds[0][0] - 20), min(hi, eds[-1][1] + 8)
            while True:
                while a < eds[0][0] and line[a].isspace():
                    a += 1
                while b > eds[-1][1] and line[b - 1].isspace():
                    b -= 1
                before = line[a:b]
                if text.count(before) == 1 or (a <= lo and b >= hi):
                    break
                na, nb = max(lo, a - 10), min(hi, b + 10)
                if (na, nb) == (a, b):
                    break
                a, b = na, nb
                if line[a].isspace() and a > lo:
                    a -= 1
            after, pos = "", a
            for s, e, n in eds:
                after += line[pos:s] + n
                pos = e
            after += line[pos:b]
            row = f"`{rel}` | {before.replace('|', chr(92) + '|')} | {after.replace('|', chr(92) + '|')} |"
            cells = split_cells("| 0 | " + row)
            if text.count(before) != 1 or cells[2:4] != [before, after]:
                failed.append(f"{rel}:{i}: {before[:80]}")
            else:
                out.append(row)
    return out, failed


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec", type=Path)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--before", action="store_true")
    g.add_argument("--apply", action="store_true")
    g.add_argument("--after", action="store_true")
    g.add_argument("--search", nargs="+", metavar="語")
    g.add_argument("--citations", action="store_true", help="正本の出典の行番号が改修でずれていないか")
    ap.add_argument("--only", metavar="No", help="扱う行の番号（カンマ区切り・範囲 50-78。--before・--apply・--after）")
    ap.add_argument("--src", help="--citations: 改修するソースのディレクトリ（ルートからの相対。正本の出典はここからの相対）")
    ap.add_argument("--base", help="--citations: 改修前の版（git の参照。既定: main（無ければ master）と HEAD の分かれ目）")
    ap.add_argument("--alias", action="append", default=[], metavar="略称=ファイル名",
                    help="--citations: 正本で略した出典の名前（例: cyan=pdf_cyan.modules.php。`cyan:812`を見る）。何度でも")
    ap.add_argument("--default", action="append", default=[], metavar="文書のパスの一部=ソースのパス",
                    help="--citations: ファイル名を略した出典（`:45`）が指すソース（例: SCR-057_=htdocs/commande/card.php。--src からの相対）。何度でも")
    ap.add_argument("--emit", type=Path, metavar="ファイル", help="--citations: 行がずれただけの出典の訂正を、変更表の形で書く（もうあるファイルなら、続きの番号で足す）")
    ap.add_argument("--scope", choices=["affected"], help="--search の範囲を表の「文書」の列の文書に絞る")
    ap.add_argument("--root", type=Path, default=Path("."), help="プロジェクトのルート（既定: 今のディレクトリ）")
    args = ap.parse_args()
    rows = parse_rows(args.spec)
    all_rows = rows
    keeps = parse_keeps(args.spec)
    superseded = supersede_map(all_rows)
    if args.only:
        if args.search or args.citations:
            sys.exit("--only は --search・--citations と一緒に使えない")
        want = parse_only(args.only)
        unknown = want - {r["no"] for r in rows}
        if unknown:
            sys.exit(f"--only: 表に無い行: {'・'.join(sorted(unknown))}")
        rows = [r for r in rows if r["no"] in want]
    root = args.root
    errors: list[str] = []

    if args.citations:
        if not args.src:
            sys.exit("--citations には --src が要る")
        base = args.base
        if not base:
            for trunk in ("main", "master"):
                found = subprocess.run(["git", "-C", str(root), "merge-base", trunk, "HEAD"],
                                       capture_output=True, text=True)
                if found.returncode == 0:
                    base = found.stdout.strip()
                    break
            if not base:
                sys.exit("--citations: main も master も無いので --base を指定する")
        aliases = dict(a.split("=", 1) for a in args.alias)
        defaults = [tuple(a.split("=", 1)) for a in args.default]
        # 2回目からは同じファイルの表に続きの番号で足す（ファイルを分けると、どれが何の表か分からなくなる。balakaの改修001）
        have = args.emit.read_text(encoding="utf-8") if args.emit and args.emit.exists() else None
        if have is not None:
            before = parse_rows(args.emit)
            if not re.search(r"^\| \d+ \|.*\Z", have.rstrip("\n").split("\n")[-1]):
                sys.exit(f"--emit: 最後の行が表の行でないので足せない: {args.emit}")
        errors, hits, fixes = check_citations(root, args.src, base, all_rows, keeps, aliases, defaults)
        if args.emit:
            made, failed = citation_rows(root, fixes)
            start = 1
            if have is not None:
                start = max(int(r["no"]) for r in before) + 1
                old_rows = {re.sub(r"^\| \d+ \| ", "", l) for l in have.splitlines()}
                made = [x for x in made if x not in old_rows]
            args.emit.write_text((EMIT_HEAD if have is None else have.rstrip("\n") + "\n")
                                 + "".join(f"| {n} | {x}\n" for n, x in enumerate(made, start)), encoding="utf-8")
            print(f"訂正の行を作った: {len(made)}（{args.emit}）、作れなかった: {len(failed)}")
            for x in failed:
                print(f"手で直す {x}")
        print(f"改修したファイルの出典: {hits}、ずれた・変わった行を指すもの: {len(errors)}（比べた版: {base[:12]}）")
    elif args.search:
        by_path: dict[str, list[dict]] = {}
        for r in rows:
            by_path.setdefault(r["path"], []).append(r)
        hits = 0
        for f in sorted((root / "docs").rglob("*.md")):
            rel = f.relative_to(root).as_posix()
            if "/_work/" in rel or rel.startswith(("docs/templates/", "docs/rules/")) or rel == "docs/検証記録.md":
                continue
            if args.scope == "affected" and rel not in by_path and rel not in {k["path"] for k in keeps}:
                continue
            # 台帳・一覧のように、その文書のすべての行が（行: 語）で指定されているときは、その語を含む行だけを見る
            row_scopes = [r["scope"] for r in by_path.get(rel, [])]
            only_scoped = args.scope == "affected" and row_scopes and all(row_scopes)
            for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
                if not any(w in line for w in args.search):
                    continue
                if only_scoped and not any(sc in line for sc in row_scopes):
                    continue
                hits += 1
                covered = any((r["before"] != ADD and r["before"] in line
                               and (r["scope"] is None or r["scope"] in line))
                              or (r["after"] not in (DELETE, KEEP) and r["after"] in line)
                              # 複数行の変更後（`（下の文章）`）で足した行は、適用の後はこの変更の行（K-008-2）
                              or ("\n" in r["after"] and line.strip() != ""
                                  and line.strip() in {x.strip() for x in r["after"].split("\n")})
                              for r in by_path.get(rel, []))
                if not covered:
                    body = f.read_text(encoding="utf-8")
                    covered = any(x.get("section") and any(h < i <= e for h, e in find_section(body, x["heading"]))
                                  for x in by_path.get(rel, []))
                if not covered:
                    covered = any(k["path"] == rel and (k["mark"] == "*" or k["mark"] in line) for k in keeps)
                if not covered:
                    errors.append(f"未対応 {rel}:{i}: {line.strip()[:120]}")
        scope = "（表の「文書」の列の文書に限る）" if args.scope else ""
        print(f"語を含む行{scope}: {hits}、表のどの行も触れていない行: {len(errors)}")
    else:
        texts: dict[str, str] = {}
        later = []
        befores = {(q["path"], q["before"]) for q in rows}
        afters = {(q["path"], q["after"]) for q in rows}
        for r in (chain_order(rows) if args.apply else rows):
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
            if na == 0 and r["after"] not in (DELETE, KEEP) and not args.before:
                na = unbroken(scoped(text, r["scope"])).count(unbroken(r["after"]))
            if r.get("section"):
                n = len(find_section(text, r["heading"]))
                if args.before:
                    if n != 1:
                        errors.append(f"No.{r['no']}: 節が正本に{n}個（1個であること）: {r['heading']}")
                elif args.apply:
                    if LATER.search(r["after"]):
                        continue
                    if (r["after"] == DELETE and n == 0) or (r["after"] != DELETE and na >= 1):
                        print(f"No.{r['no']}: 適用済みのため飛ばす")
                        continue
                    new, err = apply_row(r, text)
                    if err:
                        errors.append(f"No.{r['no']}: {err}")
                        continue
                    texts[r["path"]] = new
                    print(f"No.{r['no']}: 適用した: {r['path']}")
                elif args.after:
                    if r["after"] == DELETE and n != 0:
                        errors.append(f"No.{r['no']}: 消す節が正本に残っている: {r['heading']}")
                    elif r["after"] != DELETE and na != 1:
                        errors.append(f"No.{r['no']}: 変更後が正本に{na}回（1回であること）: {r['heading']}")
                continue
            if args.before:
                earlier = next((x for x, y in superseded.items() if y == r["no"]
                                and x in {q["no"] for q in all_rows}), None)
                if r["before"] != ADD and nb == 0 and earlier and r["before"] not in text:
                    print(f"No.{r['no']}: 変更前は No.{earlier} の適用後に現れる（いまは正本に無い）")
                elif r["before"] != ADD and nb != 1:
                    errors.append(f"No.{r['no']}: 変更前が正本に{nb}回（1回であること）: {r['before'][:80]}")
                if na and r["after"] not in r["before"] and (r["path"], r["after"]) not in befores:
                    errors.append(f"No.{r['no']}: 変更後がもう正本にある: {r['after'][:80]}")
                if r["before"] == ADD and not LATER.search(r["after"]):
                    err = check_add_target(r, text)
                    if err:
                        errors.append(f"No.{r['no']}: {err}")
            elif args.apply:
                if r["after"] == KEEP or LATER.search(r["after"]):
                    continue
                # 適用済みの行は飛ばす（もう一度全体に流しても二重に入れない。Dolibarrの改修001で`（追加）`の24行が二重に入った）
                if r["after"] != DELETE and na >= 1 and (r["before"] == ADD or nb == 0 or r["before"] in r["after"] and nb == na):
                    print(f"No.{r['no']}: 適用済みのため飛ばす")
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
                    if nb != 1 and unbroken(hay).count(unbroken(r["before"])) != 1:
                        errors.append(f"No.{r['no']}: （変更なし）の文章が正本に{nb}回: {r['before'][:80]}")
                    continue
                if r["before"] != ADD and nb and r["before"] not in r["after"] and (r["path"], r["before"]) not in afters:
                    errors.append(f"No.{r['no']}: 変更前が正本に残っている（{nb}回）: {r['before'][:80]}")
                if r["after"] != DELETE and na != 1 and r["no"] in superseded and na == 0:
                    print(f"No.{r['no']}: 変更後は No.{superseded[r['no']]} で上書き")
                elif r["after"] != DELETE and na != 1:
                    errors.append(f"No.{r['no']}: 変更後が正本に{na}回（1回であること）: {r['after'][:80]}")
        if args.before and not args.only:
            affected = parse_affected(args.spec)
            if affected is not None:
                errors += check_affected(affected, all_rows)
                ids = parse_behaviors(args.spec)
                if ids is not None:
                    errs, warns = check_behaviors(affected, ids, keeps)
                    errors += errs
                    for w in warns:
                        print(w)
                    print(f"振る舞い（spec.md）: {len(ids)}")
        if (args.before or args.after) and not args.only:
            for k in keeps:
                path = root / k["path"]
                if not path.exists():
                    errors.append(f"調べて変えない箇所: 文書が無い: {k['path']}")
                elif k["mark"] != "*" and k["mark"] not in path.read_text(encoding="utf-8"):
                    errors.append(f"調べて変えない箇所: 目印が文書に無い: {k['path']}: {k['mark'][:60]}")
            if keeps:
                print(f"調べて変えない箇所: {len(keeps)}")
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
