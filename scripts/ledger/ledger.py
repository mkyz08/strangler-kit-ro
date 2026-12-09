#!/usr/bin/env python3
"""台帳（Markdownの表）の定型の追記・更新をする。手で書くと採番・列の位置・`|`の混入を誤りやすいため。

本家の現新橋（strangler-kit）の`scripts/ledger/ledger.py`を、本キットの台帳の列に合わせたもの
（共通部品カタログ・作成中の宣言は本キットに無いので持たない）。
台帳・一覧類への書き込みはオーケストレーターに一本化する（`CLAUDE.md`原則8）。サブエージェントは使わない。

使い方（`python3 -I scripts/ledger/ledger.py <サブコマンド> ...`。`--docs`で`docs/`の場所を変えられる）:

  finding-add   --unit SCR-045 --title "件名" --kind 不自然な仕様 --reporter spec-reviewer
                --summary "内容" --handling "仕様書・テストでの扱い" [--info "移行・改修する人への情報"] [--ref パス]
                [--unit-label "SCR-045（商品一覧）"] [--id FND-ALL-80] [--date YYYY-MM-DD]
                課題台帳（`findings_register.md`）に1行追加する。IDは`FND-<unit>-<2桁連番>`を自動採番
                （`--unit ALL`で`FND-ALL-NN`）。「単位」欄は既定で仕様単位一覧の名前から`<ID>（<名前>）`を作る（ALLは「全体」）
  unit-set      --id SCR-045 [--status 完了] [--tests 60/60] [--note "..."]
                仕様単位一覧（`units_inventory.md`）の行のステータス・テスト件数（合格/全体）・備考を更新する
  table-use     --table llx_product --unit "SCR-045(UD)" [--column 参照|更新|テスト|備考]
                テーブル一覧（`tables_inventory.md`）の行の列の末尾に「・」区切りで追記する（既定は使用単位（参照））
  checklist-set --file docs/screens/SCR-045_商品一覧/04_checklist.md (--item 10 | --finding 3) --status "済（…）"
                [--by 人間（ユーザー）] [--date YYYY-MM-DD] [--note "..."]
                完了チェックリストの行を更新する。--itemは項目の表（#）の「状態」「実施者」「完了日」「備考」、
                --findingは指摘の表（No）の「対応状況」。完了判定承認（人間）の行は、ユーザーの承認を受けたときだけ更新する
  check         課題台帳の重複ID・件名の空欄、仕様単位一覧の「テスト件数」欄が件数の形（`合格/全体`）でない行を表示する

どのサブコマンドも、書き込んだ行を標準出力に表示する。`|`を含む文字は全角の`｜`に直して書く。
"""
import argparse
import datetime
import re
from pathlib import Path


def today():
    return datetime.date.today().isoformat()


def clean(s):
    return (s or "").replace("|", "｜").replace("\n", " ").strip()


class Doc:
    def __init__(self, path):
        self.path = Path(path)
        self.lines = self.path.read_text(encoding="utf-8").split("\n")

    def save(self):
        self.path.write_text("\n".join(self.lines), encoding="utf-8")

    def headers(self, *must_contain):
        return [i for i, l in enumerate(self.lines) if l.startswith("|") and all(m in l for m in must_contain)]

    def find_header(self, *must_contain):
        h = self.headers(*must_contain)
        if not h:
            raise SystemExit(f"{self.path.name}: 見出し行が見つかりません: {must_contain}")
        return h[0]

    def table_rows(self, header_idx):
        """見出し行の次の区切り行を飛ばして、表の行のindexを返す"""
        i = header_idx + 1
        if i < len(self.lines) and re.match(r"^\|[\s\-:|]+\|?\s*$", self.lines[i]):
            i += 1
        rows = []
        while i < len(self.lines) and self.lines[i].startswith("|"):
            rows.append(i)
            i += 1
        return rows

    @staticmethod
    def cells(line):
        return [c.strip() for c in line.strip().strip("|").split("|")]

    @staticmethod
    def build(cells):
        return "| " + " | ".join(cells) + " |"


def docs_path(args, name):
    p = Path(args.docs) / name
    if not p.exists():
        raise SystemExit(f"{p} がありません。プロジェクトのルートで実行するか、--docsで指定してください")
    return p


UNIT_HEADER = ("| ID |", "ステータス", "テスト件数")


def unit_name(a, unit_id):
    d = Doc(docs_path(a, "units_inventory.md"))
    for h in d.headers("| ID |", "名前"):
        head = d.cells(d.lines[h])
        for i in d.table_rows(h):
            c = d.cells(d.lines[i])
            if c[0] == unit_id:
                return c[head.index("名前")]
    raise SystemExit(f"{unit_id} が仕様単位一覧にありません（--unit-labelで指定してください）")


# ---- finding-add ----
def finding_add(a):
    d = Doc(docs_path(a, "findings_register.md"))
    h = d.find_header("| ID |", "件名", "分類", "発見者")
    rows = d.table_rows(h)
    ids = [d.cells(d.lines[i])[0] for i in rows]
    pre = f"FND-{a.unit}-"
    if a.id:
        new_id = a.id
        if new_id in ids:
            raise SystemExit(f"{new_id} は既にあります")
    else:
        nums = [int(x[len(pre):]) for x in ids if x.startswith(pre) and x[len(pre):].isdigit()]
        new_id = f"{pre}{(max(nums) if nums else 0) + 1:02d}"
    label = a.unit_label or ("全体" if a.unit == "ALL" else f"{a.unit}（{unit_name(a, a.unit)}）")
    line = d.build([new_id, clean(a.title), clean(a.kind), clean(a.reporter), a.date or today(), clean(label),
                    clean(a.summary), clean(a.handling), clean(a.info) or "—", clean(a.ref)])
    # 同じ単位の最後の行の後ろ。なければ表の末尾
    same = [i for i in rows if d.cells(d.lines[i])[0].startswith(pre)]
    at = (same[-1] if same else rows[-1]) + 1
    d.lines.insert(at, line)
    d.save()
    print(line)


# ---- unit-set ----
def unit_set(a):
    if a.tests is not None and not re.fullmatch(r"\d+/\d+", a.tests.strip()):
        raise SystemExit("--tests は「合格/全体」の形（例: 60/60）で指定してください")
    d = Doc(docs_path(a, "units_inventory.md"))
    for h in d.headers(*UNIT_HEADER):
        head = d.cells(d.lines[h])
        col = {k: next(j for j, x in enumerate(head) if x.startswith(k)) for k in ("ステータス", "テスト件数", "備考")}
        for i in d.table_rows(h):
            c = d.cells(d.lines[i])
            if c[0] != a.id:
                continue
            for key, val in (("ステータス", a.status), ("テスト件数", a.tests), ("備考", a.note)):
                if val is not None:
                    c[col[key]] = clean(val)
            d.lines[i] = d.build(c)
            d.save()
            print(d.lines[i])
            return
    raise SystemExit(f"{a.id} が見つかりません")


# ---- table-use ----
COLUMNS = {"参照": "使用単位（参照）", "更新": "使用単位（更新）", "テスト": "テストでの扱い", "備考": "備考"}


def table_use(a):
    d = Doc(docs_path(a, "tables_inventory.md"))
    name = a.table.strip("`")
    for h in d.headers("| テーブル |", "使用単位（参照）"):
        head = d.cells(d.lines[h])
        col = head.index(COLUMNS[a.column])
        for i in d.table_rows(h):
            c = d.cells(d.lines[i])
            if c[0].strip("`") == name:
                c[col] = (c[col] + "・" if c[col] and c[col] not in ("—", "-") else "") + clean(a.unit)
                d.lines[i] = d.build(c)
                d.save()
                print(d.lines[i])
                return
    raise SystemExit(f"{name} が見つかりません（行の追加は手で行い、論理名を必ず書く）")


# ---- checklist-set ----
def checklist_set(a):
    d = Doc(a.file)
    if a.item is not None:
        h = d.find_header("| # |", "項目", "状態")
        key, num = "状態", a.item
    else:
        h = d.find_header("| No |", "指摘内容", "対応状況")
        key, num = "対応状況", a.finding
    head = d.cells(d.lines[h])
    col = {x: j for j, x in enumerate(head)}
    def idx(prefix):
        return next(j for x, j in col.items() if x.startswith(prefix))
    for i in d.table_rows(h):
        c = d.cells(d.lines[i])
        if c[0] != str(num):
            continue
        c[idx(key)] = clean(a.status)
        if a.item is not None:
            if a.by is not None:
                c[idx("実施者")] = clean(a.by)
            c[idx("完了日")] = a.date or today()
            if a.note is not None:
                c[idx("備考")] = clean(a.note)
        d.lines[i] = d.build(c)
        d.save()
        print(d.lines[i])
        return
    raise SystemExit(f"{num} の行が見つかりません")


# ---- check ----
def check(a):
    d = Doc(docs_path(a, "findings_register.md"))
    h = d.find_header("| ID |", "件名", "分類", "発見者")
    rows = [d.cells(d.lines[i]) for i in d.table_rows(h)]
    ids = [c[0] for c in rows]
    dup = sorted({x for x in ids if ids.count(x) > 1})
    print(f"課題台帳: {len(ids)}件")
    print("  重複ID:", ", ".join(dup) if dup else "なし")
    no_title = [c[0] for c in rows if len(c) < 2 or not c[1]]
    print("  件名の空欄:", ", ".join(no_title) if no_title else "なし")
    u = Doc(docs_path(a, "units_inventory.md"))
    bad = []
    for h in u.headers(*UNIT_HEADER):
        head = u.cells(u.lines[h])
        ti = next(j for j, x in enumerate(head) if x.startswith("テスト件数"))
        si = head.index("ステータス")
        for i in u.table_rows(h):
            c = u.cells(u.lines[i])
            if c[ti] and not re.fullmatch(r"\d+/\d+", c[ti]):
                bad.append(f"{c[0]}（{c[si]}・「{c[ti]}」）")
            elif c[si] == "完了" and not c[ti]:
                bad.append(f"{c[0]}（完了・件数が空）")
    print("仕様単位一覧のテスト件数の欄:", "問題なし" if not bad else "")
    for b in bad:
        print("  ", b)


def main():
    p = argparse.ArgumentParser(description="台帳の定型の追記・更新", formatter_class=argparse.RawDescriptionHelpFormatter,
                                epilog=__doc__)
    p.add_argument("--docs", default="docs")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("finding-add")
    s.add_argument("--unit", required=True); s.add_argument("--title", required=True)
    s.add_argument("--kind", required=True); s.add_argument("--reporter", required=True)
    s.add_argument("--summary", required=True); s.add_argument("--handling", required=True)
    s.add_argument("--info", default=""); s.add_argument("--ref", default="")
    s.add_argument("--unit-label"); s.add_argument("--id"); s.add_argument("--date")
    s.set_defaults(f=finding_add)

    s = sub.add_parser("unit-set")
    s.add_argument("--id", required=True); s.add_argument("--status"); s.add_argument("--tests"); s.add_argument("--note")
    s.set_defaults(f=unit_set)

    s = sub.add_parser("table-use")
    s.add_argument("--table", required=True); s.add_argument("--unit", required=True)
    s.add_argument("--column", default="参照", choices=list(COLUMNS))
    s.set_defaults(f=table_use)

    s = sub.add_parser("checklist-set")
    s.add_argument("--file", required=True)
    g = s.add_mutually_exclusive_group(required=True)
    g.add_argument("--item", type=int); g.add_argument("--finding", type=int)
    s.add_argument("--status", required=True); s.add_argument("--by"); s.add_argument("--date"); s.add_argument("--note")
    s.set_defaults(f=checklist_set)

    s = sub.add_parser("check")
    s.set_defaults(f=check)

    a = p.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
