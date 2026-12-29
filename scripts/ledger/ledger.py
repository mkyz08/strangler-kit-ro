#!/usr/bin/env python3
r"""台帳（Markdownの表）の定型の追記・更新をする。手で書くと採番・列の位置・`|`の混入を誤りやすいため。

本家の現新橋（strangler-kit）の`scripts/ledger/ledger.py`を、本キットの台帳の列に合わせたもの
（共通部品カタログ・作成中の宣言は本キットに無いので持たない）。
台帳・一覧類への書き込みはオーケストレーターに一本化する（`CLAUDE.md`原則8）。サブエージェントは使わない。

使い方（`python3 -I scripts/ledger/ledger.py <サブコマンド> ...`。`--docs`で`docs/`の場所を変えられる）:

  finding-add   --unit SCR-045 --title "件名" --kind 不自然な仕様 --reporter spec-reviewer
                --summary "内容" --handling "仕様書・テストでの扱い" [--info "移行・改修する人への情報"] [--ref パス]
                [--unit-label "SCR-045（商品一覧）"] [--id FND-ALL-80] [--date YYYY-MM-DD] [--similar-ok]
                課題台帳（`課題台帳.md`）に1行追加する。IDは`FND-<unit>-<2桁連番>`を自動採番
                （`--unit ALL`で`FND-ALL-NN`）。「単位」欄は既定で仕様単位一覧の名前から`<ID>（<名前>）`を作る（ALLは「全体」）。
                既にある行と件名が似ている・同じ単位で根拠の行が同じときは、書かずに候補を示して止まる（終了コード1）。
                別の問題と確かめたら`--similar-ok`を付けて登録する。言い回しが大きく違う重複は拾えないので、登録の前に台帳も検索する
  finding-import --file 候補.json [--dry-run]
                裏取りを済ませた候補をまとめて登録し、仕様書・テストの仮のIDを置き換え、残りを確かめる（登録と付け替えを別にすると番号を取り違えるため）。
                JSONは配列。1件は {"tmp":"A1", "unit":"SCR-045", "title":"件名", "kind":"不自然な仕様", "reporter":"…", "summary":"…",
                "handling":"…", "info":"…", "ref":"…", "similar_ok":false}。tmp は仕様書の `FND-<unit>-?A1` の `?` の後ろ（無ければ置き換えない）。
                全件を先に調べ、必須の欄の不足・二重の tmp・似た件名（候補どうしを含む）が1件でもあれば、何も書かずに終了コード1
  finding-fill  --unit SCR-045 --map 1=07 [--map 2=08 …] [--dry-run]
                仮のID（`FND-<単位ID>-?1`）を、登録したID（`FND-<単位ID>-07`）に置き換える。対象はdocs/以下の.md（templates・rulesを除く）と
                tests/のspecs・pages・libの.ts・.js。`--map`の左は`?`の後ろ（`1`・`A1`等）、右は連番か、別の単位の台帳ID（`FND-ALL-80`等）。
                台帳に無いIDへは置き換えない（先に`finding-add`で登録する）
  unit-set      --id SCR-045 [--status 完了] [--tests 60/60] [--note "..."]
                仕様単位一覧（`仕様単位一覧.md`）の行のステータス・テスト件数（合格/全体）・備考を更新する
  table-use     --table llx_product --unit "SCR-045(UD)" [--column 参照|更新|テスト|備考]
                テーブル一覧（`テーブル一覧.md`）の行の列の末尾に「・」区切りで追記する（既定は使用単位（参照））
  checklist-set --file docs/screens/SCR-045_商品一覧/04_checklist.md (--item 10 | --item 9.5 | --finding 3 | --finding 008-1) --status "済（…）"
                [--section "改修 008-…"] [--by 人間（ユーザー）] [--date YYYY-MM-DD] [--note "..."]
                完了チェックリストの行を更新する。--itemは項目の表（#）の「状態」「実施者」「完了日」「備考」、
                --findingは指摘の表（No）の「対応状況」。番号は文字列でよい（改修のレビューの`008-1`等）。
                同じ番号が複数の表（改修ごとに足した節の表等）にあれば止まるので、--sectionで節の見出しの語を指定する。完了判定承認（人間）の行は、ユーザーの承認を受けたときだけ更新する
  approve       --file docs/screens/SCR-045_商品一覧/01_current_spec.md --gate {仕様レビュー,完了判定,テスト基盤レビュー} --by ユーザー [--date YYYY-MM-DD]
                [--note "未確定事項の扱い等"] [--recorder オーケストレーター]
                人間の承認を仕様書に記録する。(1) 冒頭のメタ情報の承認欄（`- 仕様レビュー承認:`／`- 完了判定承認:`。後者が無ければ
                仕様レビュー承認の行の次に足す）を「<日付> <承認者>が承認済み（末尾の改訂履歴を参照）」に書き換え、
                (2) 末尾の改訂履歴の表に「承認」の行を足す。**ユーザーが承認したときだけ**実行する（`CLAUDE.md`原則5）。
                冒頭に承認欄の無い文書（テスト仕様書等）を完了判定で渡したときは、(2)の改訂履歴の行だけを足す。
                `--file`は複数回指定でき、`01_current_spec.md`と`02_request_spec.md`をまとめて記録できる
  check         課題台帳の重複ID・件名の空欄、仕様単位一覧の「テスト件数」欄が件数の形（`合格/全体`）でない行、
                一覧類の表で列数が見出しと違う行（表の崩れ）、表のセルの`\|`が`\ |`に崩れた行（docs/以下の.md）、
                仕様書（docs/以下の.md。templates・rules・_workを除く）の台帳IDのうち台帳に無いもの・
                IDの直後の件名が台帳と食い違うもの・「（新規候補）」・`FND-<単位ID>-?1`等の仮の印・番号が空の`FND-<単位ID>-`の残り、
                テスト（tests/のspecs・pages・lib）に残った仮のID、
                単位・共通部品のID（SCR・BAT・RPT・IF・CMN）の直後の「（名前）」が仕様単位一覧の別の単位の名前になっているもの、パターンガイドのテストケースIDがテスト（とテスト仕様書§3）に無いもの、切り出し候補の補助関数の名前がtests/に無いもの、
                テスト仕様書（03_test_spec.md）§3のテストケースのうち、§2の対応表に出てこないもの（参考。省略した書き方「TC-SCR-001-03・05」「03〜05」も読む）、
                「セキュリティ上の懸念点」の節の箇条書きで台帳IDの無いもの（参考）、
                改訂履歴に「承認」の行があるのに冒頭の承認欄が未記入（`（人間。日付）`・未実施）のままの仕様書を表示する

どのサブコマンドも、書き込んだ行を標準出力に表示する。`|`を含む文字は全角の`｜`に直して書く。
"""
import argparse
import difflib
import json
import os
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
        # セルの中の`\|`（エスケープした縦棒）では区切らない（区切ると列がずれ、別の列を書き換える。Kartrisの改修 K-008-5）
        body = line.strip()
        if body.startswith("|"):
            body = body[1:]
        if body.endswith("|") and not body.endswith("\\|"):
            body = body[:-1]
        return [c.strip() for c in re.split(r"(?<!\\)\|", body)]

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
    d = Doc(docs_path(a, "仕様単位一覧.md"))
    for h in d.headers("| ID |", "名前"):
        head = d.cells(d.lines[h])
        for i in d.table_rows(h):
            c = d.cells(d.lines[i])
            if c[0] == unit_id:
                return c[head.index("名前")]
    raise SystemExit(f"{unit_id} が仕様単位一覧にありません（--unit-labelで指定してください）")


def bigrams(s):
    s = norm_title(s)
    return {s[i:i + 2] for i in range(len(s) - 1)}


def ref_keys(s):
    """根拠の欄の`ファイル:行`を（ファイル名, 最初の行）の組にする。"""
    return {(os.path.basename(m.group(1)), m.group(2)) for m in re.finditer(r"([\w./@-]+\.\w+):(\d+)", s or "")}


def similar_findings(rows, unit, title, ref):
    """既にある行のうち、同じ問題らしいもの。件名の2文字ずつの一致率か、同じ単位での根拠の行の一致で見る。"""
    out, bg, rk = [], bigrams(title), ref_keys(ref)
    for c in rows:
        b = bigrams(c[1])
        sim = 2 * len(bg & b) / ((len(bg) + len(b)) or 1)
        same_unit = c[0].startswith(f"FND-{unit}-")
        why = []
        if sim >= (SIM_SAME_UNIT if same_unit else SIM_OTHER_UNIT):
            why.append(f"件名の一致 {sim:.0%}")
        if same_unit and rk & ref_keys(c[-1]):
            why.append("根拠の行が同じ")
        if why:
            out.append((c[0], c[1], "・".join(why)))
    return out


SIM_SAME_UNIT, SIM_OTHER_UNIT = 0.4, 0.6


# ---- finding-add ----
def finding_add(a):
    d = Doc(docs_path(a, "課題台帳.md"))
    line = insert_finding(d, a)
    d.save()
    print(line)


def insert_finding(d, a):
    """課題台帳の文書に1行足し、その行を返す（保存はしない）。"""
    h = d.find_header("| ID |", "件名", "分類", "発見者")
    rows = d.table_rows(h)
    ids = [d.cells(d.lines[i])[0] for i in rows]
    pre = f"FND-{a.unit}-"
    sim = similar_findings([d.cells(d.lines[i]) for i in rows], a.unit, a.title, a.ref)
    if sim and not a.similar_ok:
        raise SystemExit("書き込みませんでした。同じ問題らしい行があります（別の問題と確かめたら --similar-ok を付ける）:\n"
                         + "\n".join(f"  {i}（{t}） … {w}" for i, t, w in sim))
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
    at = (same[-1] if same else rows[-1]) + 1 if (same or rows) else h + 2  # 行が無ければ区切り行の直後
    d.lines.insert(at, line)
    return line


# ---- finding-import ----
def finding_import(a):
    try:
        items = json.loads(Path(a.file).read_text(encoding="utf-8"))
    except ValueError as e:
        raise SystemExit(f"{a.file} をJSONとして読めません: {e}")
    if not isinstance(items, list) or not items:
        raise SystemExit("JSONは、1件以上の候補の配列にしてください")
    must, may = ("unit", "title", "kind", "reporter", "summary", "handling"), ("tmp", "info", "ref", "similar_ok", "unit_label", "date")
    bad, seen, lines, maps = [], set(), [], {}
    d = Doc(docs_path(a, "課題台帳.md"))
    for n, x in enumerate(items, 1):
        name = f"{n}件目（{x.get('title', '件名なし') if isinstance(x, dict) else x}）"
        if not isinstance(x, dict):
            bad.append(f"{name}: 1件は {{…}} の形にする"); continue
        ng = [k for k in must if not str(x.get(k) or "").strip()]
        extra = [k for k in x if k not in must + may]
        tmp = str(x.get("tmp") or "").lstrip("?")
        if ng: bad.append(f"{name}: 欄が無い・空: {'、'.join(ng)}")
        if extra: bad.append(f"{name}: 知らない欄: {'、'.join(extra)}")
        if tmp and not re.fullmatch(r"[A-Z]?\d+", tmp): bad.append(f"{name}: tmp は「1」「A1」の形にする: {tmp}")
        if tmp and (x.get("unit"), tmp) in seen: bad.append(f"{name}: 同じ単位の tmp が2つある: {tmp}")
        seen.add((x.get("unit"), tmp))
        if ng or extra: continue
        ns = argparse.Namespace(docs=a.docs, id=None, **{k: x[k] for k in must}, similar_ok=x.get("similar_ok") is True, info=x.get("info") or "",
                                ref=x.get("ref") or "", unit_label=x.get("unit_label"), date=x.get("date"))
        try:
            line = insert_finding(d, ns)
        except SystemExit as e:
            bad.append(f"{name}: {e}"); continue
        lines.append(line)
        if tmp: maps.setdefault(x["unit"], []).append(f"{tmp}={d.cells(line)[0]}")
    if bad:
        raise SystemExit("何も書いていません。直してから流し直してください:\n  " + "\n  ".join(bad))
    print("\n".join(lines))
    if a.dry_run:
        print(f"登録する予定: {len(lines)}件。仮のIDの対応: " + ("・".join(f"FND-{u}-?{m}" for u, ms in maps.items() for m in ms) or "なし"))
        return
    d.save()
    print(f"登録した: {len(lines)}件")
    for u, ms in maps.items():
        finding_fill(argparse.Namespace(docs=a.docs, unit=u, map=ms, dry_run=False))
    title_fill(a.docs, [(d.cells(l)[1], d.cells(l)[0]) for l in lines])
    print("続けて `ledger.py check` で、仮の印の残りとIDと件名の食い違いを確かめてください")


def title_fill(docs, pairs):
    """仕様書の「（新規候補）件名」（件名は太字でもよい）を「`ID`（件名）」に置き換える。件名が台帳と同じものだけ。長い件名から見る。"""
    for p in sorted(Path(docs).rglob("*.md")):
        if p.relative_to(docs).parts[0] in ("templates", "rules", "_work"): continue
        s = t = p.read_text(encoding="utf-8")
        n = 0
        for title, i in sorted(pairs, key=lambda x: -len(x[0])):
            t, k = re.subn(r"（新規候補）\s*(\*\*)?" + re.escape(title) + r"(?(1)\*\*)", lambda m: f"`{i}`（{title}）", t)
            n += k
        if t != s:
            p.write_text(t, encoding="utf-8")
            print(f"{p}: 件名で {n}か所を置き換えた")


# ---- finding-fill ----
def test_files(docs):
    """テストのコード（tests/のspecs・pages・lib）のファイル。"""
    base = Path(os.path.abspath(docs)).parent / "tests"
    return [p for d in ("specs", "pages", "lib") for p in sorted((base / d).rglob("*")) if p.suffix in (".ts", ".js")]


def untagged_bugs(docs, rows):
    """題に「現行のバグ」の台帳IDがあるのに、@legacy-bugが付いていないテスト（値の表からタグを作る行は拾わない）。"""
    bugs = {c[0] for c in rows if len(c) > 2 and c[2] == "現行のバグ"}
    out = []
    for p in test_files(docs):
        if not p.name.endswith(".spec.ts"):
            continue
        lines = p.read_text(encoding="utf-8").splitlines()
        for i, line in enumerate(lines):
            m = re.match(r"\s*(?:test|\w*Test)\(\s*(['\"`])(TC-.*?)\1", line)
            if not m:
                continue
            ids = [x for x in re.findall(r"FND-[A-Z]+(?:-\d{3})?-\d+", m.group(2)) if x in bugs]
            head = " ".join(lines[i:i + 2]).split("async")[0]
            # 題の後ろの引数。定数（BUG等）で渡すタグは中身が分からないので、付いているとみなす
            rest = head[m.end():].lstrip(" ,")
            tagged = "legacy-bug" in head or (rest and not rest.startswith(("{", "(", ")")))
            if ids and not tagged and not re.search(r"tag:\s*[A-Za-z_]", rest):
                out.append(f"{p.name}:{i + 1} {'・'.join(ids)}")
    return out


def finding_fill(a):
    d = Doc(docs_path(a, "課題台帳.md"))
    ids = {d.cells(d.lines[i])[0] for i in d.table_rows(d.find_header("| ID |", "件名", "分類", "発見者"))}
    pre, pairs = f"FND-{a.unit}-", {}
    for m in a.map:
        x = re.fullmatch(r"\??([A-Z]?\d+)=(\d+|FND-[A-Z]+(?:-\d{3})?-\d+)", m)
        if not x:
            raise SystemExit(f"--map は「1=07」か「1=FND-ALL-80」の形で指定してください: {m}")
        to = pre + x.group(2) if x.group(2).isdigit() else x.group(2)
        if to not in ids:
            raise SystemExit(f"{to} は台帳にありません（先に finding-add で登録する）。何も書き換えていません")
        if x.group(1) in pairs:
            raise SystemExit(f"?{x.group(1)} の指定が2つあります")
        pairs[x.group(1)] = to
    pat = re.compile(re.escape(pre) + r"\?([A-Z]?\d+)(?!\d)")
    docs = [p for p in sorted(Path(a.docs).rglob("*.md")) if p.relative_to(a.docs).parts[0] not in ("templates", "rules")]
    total, left = 0, {}
    for p in docs + test_files(a.docs):
        s = p.read_text(encoding="utf-8")
        n = 0

        def rep(m):
            nonlocal n
            if m.group(1) not in pairs:
                left.setdefault(m.group(0), set()).add(str(p))
                return m.group(0)
            n += 1
            return pairs[m.group(1)]
        t = pat.sub(rep, s)
        if n:
            if not a.dry_run:
                p.write_text(t, encoding="utf-8")
            print(f"{p}: {n}か所")
            total += n
    print(f"{'置き換える予定' if a.dry_run else '置き換えた'}箇所: {total}")
    for k, v in sorted(left.items()):
        print(f"--map に無い仮のIDが残っています: {k} … {'、'.join(sorted(v))}")


# ---- unit-set ----
def unit_set(a):
    if a.tests is not None and not re.fullmatch(r"\d+/\d+", a.tests.strip()):
        raise SystemExit("--tests は「合格/全体」の形（例: 60/60）で指定してください")
    d = Doc(docs_path(a, "仕様単位一覧.md"))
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
    d = Doc(docs_path(a, "テーブル一覧.md"))
    name = a.table.strip("`")
    for h in d.headers("| テーブル |", "使用単位（参照）"):
        head = d.cells(d.lines[h])
        col = head.index(COLUMNS[a.column])
        for i in d.table_rows(h):
            c = d.cells(d.lines[i])
            if c[0].strip("`") == name:
                if clean(a.unit) in [x.strip() for x in c[col].split("・")]:
                    print(f"{name}: {clean(a.unit)} は既にあります（変更なし）")
                    return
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
        hs = d.headers("| # |", "項目", "状態")
        key, num = "状態", a.item
    else:
        hs = d.headers("| No |", "指摘内容", "対応状況")
        key, num = "対応状況", a.finding
    if a.section:
        # 見出し（#で始まる行）に a.section を含む節の中の表だけを見る（改修ごとのレビューの節等。Kartrisの改修 K-007-10・K-008-5）
        sec = [i for i, l in enumerate(d.lines) if l.startswith("#") and a.section in l]
        if not sec:
            raise SystemExit(f"{d.path.name}: 見出しに「{a.section}」を含む節が見つかりません")
        start = sec[0]
        level = len(d.lines[start]) - len(d.lines[start].lstrip("#"))
        end = next((i for i in range(start + 1, len(d.lines))
                    if re.match(r"^(#+)\s", d.lines[i]) and len(re.match(r"^(#+)", d.lines[i]).group(1)) <= level), len(d.lines))
        hs = [h for h in hs if start < h < end]
    if not hs:
        raise SystemExit(f"{d.path.name}: 表の見出し行が見つかりません（{'項目の表' if a.item is not None else '指摘の表'}）")
    # 番号が当たる表を探す（同じ番号が複数の表にあれば --section で節を指定させる。最初の表を黙って書き換えない）
    found = [(h, i) for h in hs for i in d.table_rows(h) if d.cells(d.lines[i])[0] == str(num)]
    if len(found) > 1:
        raise SystemExit(f"{num} の行が{len(found)}つの表にあります（{'・'.join(str(i + 1) + '行目' for _h, i in found)}）。--section で節の見出しの語を指定してください")
    if not found:
        raise SystemExit(f"{num} の行が見つかりません")
    h, i = found[0]
    head = d.cells(d.lines[h])
    col = {x: j for j, x in enumerate(head)}
    def idx(prefix):
        return next(j for x, j in col.items() if x.startswith(prefix))
    c = d.cells(d.lines[i])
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


# ---- approve ----
GATES = {"仕様レビュー": "仕様レビュー承認", "完了判定": "完了判定承認", "テスト基盤レビュー": "承認"}
APPROVAL_UNSET = re.compile(r"^\s*$|^\s*（人間|未実施|未承認")


def approve(a):
    field = GATES[a.gate]
    date = a.date or today()
    for fn in a.file:
        d = Doc(fn)
        value = f"{date} {clean(a.by)}が承認済み（末尾の改訂履歴を参照）"
        # (1) 冒頭の承認欄（表より前の行頭の「- 承認欄名:」）
        meta = next((i for i, l in enumerate(d.lines[:40]) if re.match(rf"^- {field}:", l)), None)
        if meta is not None:
            d.lines[meta] = f"- {field}: {value}"
        elif a.gate == "完了判定":
            base = next((i for i, l in enumerate(d.lines[:40]) if re.match(r"^- 仕様レビュー承認:", l)), None)
            if base is not None:
                d.lines.insert(base + 1, f"- {field}: {value}")
            else:  # テスト仕様書等。冒頭に承認欄を持たない様式なので、改訂履歴だけに残す
                value = "（冒頭に承認欄の無い文書。改訂履歴の行だけを足した）"
        else:
            raise SystemExit(f"{fn}: 冒頭に「- {field}:」の行が見つかりません（テンプレートの冒頭のメタ情報を確認してください）")
        # (2) 改訂履歴の表（見出しに「日付」「種類」「内容」。最後の表）の末尾に「承認」の行
        hs = d.headers("| 日付 |", "種類", "内容")
        if not hs:
            raise SystemExit(f"{fn}: 末尾に改訂履歴の表（見出し: 日付・種類・内容…）が見つかりません")
        h = hs[-1]
        head = d.cells(d.lines[h])
        c = [""] * len(head)
        c[0] = date
        c[1] = "承認"
        c[head.index(next(x for x in head if x.startswith("内容")))] = clean(f"{a.gate}で{a.by}が承認" + (f"。{a.note}" if a.note else ""))
        c[-1] = clean(a.recorder)
        rows = d.table_rows(h)
        line = d.build(c)
        if line in (d.lines[i] for i in rows):
            print(f"{fn}: 同じ承認の行が既にあります（欄だけ更新）")
        else:
            d.lines.insert(rows[-1] + 1 if rows else h + 2, line)
        d.save()
        print(f"{fn}: - {field}: {value}")
        print("  " + line)


# ---- check ----
def check(a):
    d = Doc(docs_path(a, "課題台帳.md"))
    h = d.find_header("| ID |", "件名", "分類", "発見者")
    rows = [d.cells(d.lines[i]) for i in d.table_rows(h)]
    ids = [c[0] for c in rows]
    dup = sorted({x for x in ids if ids.count(x) > 1})
    print(f"課題台帳: {len(ids)}件")
    print("  重複ID:", ", ".join(dup) if dup else "なし")
    no_title = [c[0] for c in rows if len(c) < 2 or not c[1]]
    print("  件名の空欄:", ", ".join(no_title) if no_title else "なし")
    u = Doc(docs_path(a, "仕様単位一覧.md"))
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
    # 一覧類の表で、行の列数が見出しの列数と違うもの（セルの余分・不足による表の崩れ）
    broken = []
    for name in LIST_DOCS:
        path = os.path.join(a.docs, name)
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
        n = None
        for no, line in enumerate(lines, 1):
            s = line.strip()
            if not s.startswith("|"):
                n = None
                continue
            if n is None:
                if no < len(lines) and re.fullmatch(r"\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?", lines[no].strip()):
                    n = len(split_cells(s))
                continue
            if re.fullmatch(r"\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?", s):
                continue
            k = len(split_cells(s))
            if k != n:
                broken.append(f"{name}:{no}（見出し{n}列・この行{k}列）")
    print("一覧類の表の列数:", "問題なし" if not broken else "")
    for b in broken:
        print("  ", b)
    # 表のセルの中のエスケープした縦棒（`\|`）が`\ | `に崩れた行（セルの中の`\|`で区切って書き戻すと、
    # `\|`が列の区切りになり、セルの文章が別の列にずれる・上書きされる。Kartrisの改修 K-008-5 で見つかった）
    escaped = []
    for root, dirs, files in os.walk(a.docs):
        dirs[:] = sorted(x for x in dirs if x not in ("templates", "rules", "_work"))
        for fn in sorted(files):
            if not fn.endswith(".md"):
                continue
            path = os.path.join(root, fn)
            with open(path, encoding="utf-8") as f:
                lines = f.read().splitlines()
            fence = False
            for no, line in enumerate(lines, 1):
                if line.lstrip().startswith(("```", "~~~")):
                    fence = not fence
                if fence or not line.strip().startswith("|"):
                    continue
                if re.search(r"\\ +\|", line):
                    escaped.append(f"{os.path.relpath(path, a.docs)}:{no}")
    print("表のセルの崩れた縦棒（`\\ |`。`\\|`の崩れ）:", "なし" if not escaped else "")
    for b in escaped:
        print("  ", b)
    # 見出しの行と区切りの行の無い表（表の外に置かれた行。改訂履歴の節の無い文書に行だけを足した等）
    sep = re.compile(r"\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?")
    orphan = []
    for root, dirs, files in os.walk(a.docs):
        dirs[:] = [x for x in dirs if x not in ("templates", "rules", "_work")]
        for fn in sorted(files):
            if not fn.endswith(".md"):
                continue
            path = os.path.join(root, fn)
            with open(path, encoding="utf-8") as f:
                lines = f.read().splitlines()
            fence = False
            for no, line in enumerate(lines, 1):
                if line.lstrip().startswith("```"):
                    fence = not fence
                if fence or not line.strip().startswith("|"):
                    continue
                if no > 1 and lines[no - 2].strip().startswith("|"):
                    continue  # 表の途中の行
                if no < len(lines) and sep.fullmatch(lines[no].strip()):
                    continue  # 見出しの行
                orphan.append(f"{os.path.relpath(path, a.docs)}:{no} {line.strip()[:60]}")
    print("見出しの無い表（表の外の行）:", "なし" if not orphan else f"{len(orphan)}件")
    for b in orphan:
        print("  ", b)
    # 仕様書（docs/以下の.md）に書かれた台帳IDの照合: 台帳に無いID、IDの直後の件名の食い違い、仮の印の残り
    titles = {c[0]: (c[1] if len(c) > 1 else "") for c in rows}
    missing, mismatch, provisional, unset_appr, near = [], [], [], [], []
    unit_names, unit_mis = {}, []
    for h in u.headers("| ID |", "名前"):
        head = u.cells(u.lines[h])
        for i in u.table_rows(h):
            c = u.cells(u.lines[i])
            if UNIT_RE.fullmatch(c[0]):
                unit_names[c[0]] = c[head.index("名前")]
    by_name = {norm_title(n): i for i, n in unit_names.items()}
    skip = {"課題台帳.md", "検証記録.md"}
    for root, dirs, files in os.walk(a.docs):
        dirs[:] = [x for x in dirs if x not in ("templates", "rules", "_work")]
        for fn in files:
            if not fn.endswith(".md") or fn in skip:
                continue
            path = os.path.join(root, fn)
            rel = os.path.relpath(path, a.docs)
            with open(path, encoding="utf-8") as f:
                all_lines = f.read().splitlines()
            has_appr = any(re.match(r"\|\s*\d{4}-\d{2}-\d{2}\s*\|\s*承認\s*\|", l) for l in all_lines)
            for no, line in enumerate(all_lines[:40], 1):
                m = re.match(r"^- (仕様レビュー承認|完了判定承認):(.*)$", line)
                if m and has_appr and m.group(1) == "仕様レビュー承認" and APPROVAL_UNSET.search(m.group(2)):
                    unset_appr.append(f"{rel}:{no} {line[:50]}")
            for no, line in enumerate(all_lines, 1):
                if re.match(r"\|\s*\d{4}-\d{2}-\d{2}\s*\|", line):
                    continue  # 改訂履歴の行（訂正前のIDを記録していることがある）
                for m in UNIT_RE.finditer(line):
                    # 直後の括弧の中が、一覧の「別の単位」の名前と同じなら取り違え（略称・説明は対象にしない）
                    p = re.match(r"`?\s*[（(]([^（）()]+(?:[（(][^（）()]*[）)][^（）()]*)?)[）)]", line[m.end():])
                    if p and m.group(0) in unit_names:
                        o = by_name.get(norm_title(p.group(1)))
                        if o and o != m.group(0) and norm_title(unit_names[m.group(0)]) != norm_title(p.group(1)):
                            unit_mis.append(f"{rel}:{no} {m.group(0)}（{p.group(1)}） … {o} の名前。正しくは「{unit_names[m.group(0)]}」")
                for m in FND_RE.finditer(line):
                    fid = m.group(0)
                    if fid not in titles:
                        missing.append(f"{rel}:{no} {fid}")
                        continue
                    # IDの直後の括弧が件名の全体に近いのに少しだけ違うもの（台帳か仕様書の片方だけを直した跡）。短くした呼び名は対象にしない
                    pn, fn_ = norm_title(paren_text(line[m.end():])), norm_title(titles[fid])
                    if pn and pn != fn_ and pn not in fn_ and not pn.startswith(fn_) and difflib.SequenceMatcher(None, pn, fn_, autojunk=False).ratio() >= 0.8:
                        near.append(f"{rel}:{no} {fid}「{paren_text(line[m.end():])}」→ 台帳「{titles[fid]}」")
                    after = line[m.end():m.end() + 80].lstrip(" 　（(【:：")
                    head = re.split(r"[）)】。、|]", after, 1)[0].strip()
                    # IDの直後に件名らしい文字列（6文字以上。助詞で始まるものは件名でない）があり、
                    # 記号を除いて比べて台帳の件名とほとんど似ていないもの。表記の揺れは許す（目視で確認する）
                    hn, tn = norm_title(head), norm_title(titles[fid])
                    if head.startswith(("・", "、", "〜", "~")) or (tn and tn[:8] in hn) \
                            or re.match(r"(現行の|不自然な|テストの|\d{4}-\d{2}-\d{2})", head):
                        # IDの列挙の続き、件名で始まり説明が続くもの、表の次の列が分類（現行のバグ・不自然な仕様等）のもの
                        continue
                    if len(hn) >= 6 and not FND_RE.match(head) and hn[0] not in "のをはがにでともへやか" \
                            and difflib.SequenceMatcher(None, hn, tn[:len(hn) + 4]).ratio() < 0.4 \
                            and char_overlap(hn, tn) < 0.6:
                        mismatch.append(f"{rel}:{no} {fid}「{head[:30]}」≠「{titles[fid][:30]}」")
                if PROVISIONAL_RE.search(line):
                    provisional.append(f"{rel}:{no} {PROVISIONAL_RE.search(line).group(0)}")
    print("仕様書の承認欄: 改訂履歴に「承認」の行があるのに冒頭の承認欄が未記入", "なし" if not unset_appr else f"{len(unset_appr)}件")
    for b in unset_appr:
        print("  ", b)
    print("仕様書の台帳ID: 台帳に無いID", "なし" if not missing else f"{len(missing)}件")
    for b in missing:
        print("  ", b)
    print("仕様書の台帳ID: 件名の食い違い（目視で確認）", "なし" if not mismatch else f"{len(mismatch)}件")
    for b in mismatch:
        print("  ", b)
    print("仕様書の台帳ID: 件名の小さな違い（片方だけ直した跡。台帳に合わせる）", "なし" if not near else f"{len(near)}件")
    for b in near:
        print("  ", b)
    print("単位・共通部品のIDと名前の取り違え", "なし" if not unit_mis else f"{len(unit_mis)}件")
    for b in unit_mis:
        print("  ", b)
    print("仕様書の仮の印（新規候補・仮ID）", "なし" if not provisional else f"{len(provisional)}件")
    for b in provisional:
        print("  ", b)
    sec = security_without_id(a.docs)
    print("（参考）セキュリティ上の懸念点に台帳IDの無い行（懸念なら登録してIDを書く。安全だと確かめた記述ならそのままでよい）",
          "なし" if not sec else f"{len(sec)}件")
    common = [b for b in sec if not b.startswith(("screens/", "batches/", "reports/", "interfaces/"))]
    for b in sec:
        if b not in common:
            print("  ", b)
    if common:  # 共通の仕様書は作りの説明が多いので、件数だけ出す
        print(f"   ほかに共通の仕様書など {len(common)}件（", "、".join(sorted({b.split(':')[0].split('/')[1] if '/' in b else b.split(':')[0] for b in common})), "）", sep="")
    prov_test = []
    for p in test_files(a.docs):
        for no, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            m = re.search(r"FND-[A-Z]+(?:-\d{3})?-\?\d*", line)
            if m:
                prov_test.append(f"{p.name}:{no} {m.group(0)}")
    untagged = untagged_bugs(a.docs, rows)
    print("（参考）現行のバグの台帳IDがあるのに@legacy-bugの無いテスト（正しい挙動を確かめる行なら、そのままでよい）",
          "なし" if not untagged else f"{len(untagged)}件")
    for b in untagged:
        print("  ", b)
    print("テストの仮の台帳ID", "なし" if not prov_test else f"{len(prov_test)}件")
    for b in prov_test:
        print("  ", b)
    uncovered_cases(a.docs)
    # パターンガイド（docs/patterns/）に書いたテストケースIDが、テストのタイトルに実在するか
    pat_dir = os.path.join(a.docs, "patterns")
    spec_dir = os.path.join(os.path.dirname(os.path.abspath(a.docs)), "tests", "specs")
    if os.path.isdir(pat_dir) and os.path.isdir(spec_dir):
        tc_known = set()
        for root, _, files in os.walk(spec_dir):
            for fn in files:
                if fn.endswith((".ts", ".js")):
                    with open(os.path.join(root, fn), encoding="utf-8") as f:
                        tc_known.update(TC_RE.findall(f.read()))
        # 値の表から題を作るテストは、ソースの文字にIDが出ない。テスト仕様書§3の表の先頭のIDも、あるものとして扱う
        tc_doc = {}
        for kind in ("screens", "batches", "reports", "interfaces"):
            base = os.path.join(a.docs, kind)
            for unit in sorted(os.listdir(base)) if os.path.isdir(base) else []:
                p = os.path.join(base, unit, "03_test_spec.md")
                if os.path.exists(p):
                    with open(p, encoding="utf-8") as f:
                        for tc in re.findall(r"^\| *`?(TC-[A-Z]+-\d{3}-\d{2})(?!\d)", f.read(), re.M):
                            tc_doc.setdefault(tc, unit)
        doc_only = sorted(set(tc_doc) - tc_known)
        tc_known.update(tc_doc)
        tc_missing, doc_only_used = [], set()
        for fn in sorted(os.listdir(pat_dir)):
            if not fn.endswith(".md"):
                continue
            with open(os.path.join(pat_dir, fn), encoding="utf-8") as f:
                for no, line in enumerate(f.read().splitlines(), 1):
                    for tc in TC_RE.findall(line):
                        if tc in doc_only:
                            doc_only_used.add(tc)
                        if tc not in tc_known:
                            tc_missing.append(f"patterns/{fn}:{no} {tc}")
                    # 「TC-SCR-002-03・15」のように後ろを省略した番号も展開して確かめる
                    for m in re.finditer(r"(TC-[A-Z]+-\d{3}-)(\d{2})((?:[・、,]\d{2})+)", line):
                        for n in re.findall(r"\d{2}", m.group(3)):
                            tc = m.group(1) + n
                            if tc not in tc_known:
                                tc_missing.append(f"patterns/{fn}:{no} {tc}")
        print("パターンガイドのテストケースID: テストに無いもの", "なし" if not tc_missing else f"{len(tc_missing)}件")
        for b in tc_missing:
            print("  ", b)
        if doc_only_used:
            print("   （参考）テスト仕様書§3にだけあり、テストのソースに文字で無いもの（値の表から題を作るテストなら問題ない）:", "・".join(sorted(doc_only_used)))
        helpers_check(pat_dir, os.path.dirname(spec_dir))


def case_numbers(cell, unit):
    """対応表の「テストケース」の欄にある、この単位のテストケースの番号。`TC-SCR-001-03・05`・`TC-03〜05`・`03、05` のどれも読む。"""
    t = re.sub(rf"TC-{unit}-|TC-(?=\d{{2}}(?!\d))", "", cell)
    # ほかの単位のテストケース（と、その後ろに続く省略した番号）・台帳ID・要求のID・日付・章の番号は数えない
    t = re.sub(r"TC-[A-Z]+-\d{3}-\d{2}(?:[・、,]\d{2}(?!\d))*|[A-Z]+(?:-[A-Z]+)*(?:-\d+)+|\d{4}-\d{2}-\d{2}|§\d+(?:\.\d+)*|No\.?\s*\d+", " ", t)
    out, prev, rng = set(), None, False
    for x in re.findall(r"(?<!\d)\d{1,3}(?!\d)|[〜～]", t):
        if not x.isdigit():
            rng = True
            continue
        if len(x) == 1:  # 「（3件）」等
            rng = False
            continue
        out.update(range(prev, int(x) + 1) if rng and prev is not None and prev < int(x) else [int(x)])
        prev, rng = int(x), False
    return out


def covered_cases(sec2, unit):
    """§2の表の「テストケース」の列（見出しに「テストケース」か「TC」を含む列）から番号を集める。"""
    out, col = set(), None
    for line in sec2.split("\n"):
        if not line.startswith("|"):
            col = None
            out |= {int(n) for n in re.findall(rf"TC-(?:{unit}-)?(\d{{2}})(?!\d)", line)}
            continue
        c = split_cells(line)
        if col is None:
            col = [i for i, x in enumerate(c) if ("テストケース" in x or "TC" in x) and "しない" not in x]
            continue
        for i in col:
            if i < len(c):
                out |= case_numbers(c[i], unit)
    return out


def uncovered_cases(docs):
    """テスト仕様書§3のテストケースのうち、§2の対応表に出てこないもの。"""
    miss, files = [], 0
    for kind in ("screens", "batches", "reports", "interfaces"):
        for p in sorted((Path(docs) / kind).glob("*/03_test_spec.md")):
            m = re.match(r"[A-Z]+-\d{3}", p.parent.name)
            sec = dict(re.findall(r"^## ([23])\.[^\n]*\n(.*?)(?=^## |\Z)", p.read_text(encoding="utf-8"), re.M | re.S))
            if not m or "2" not in sec or "3" not in sec:
                continue
            files += 1
            defined = {int(n) for n in re.findall(rf"^\|\s*`?(?:TC-)?(?:{m.group(0)}-)?(\d{{2}})(?![\d-])", sec["3"], re.M)}
            left = sorted(defined - covered_cases(sec["2"], m.group(0)))
            if left:
                miss.append(f"{p.relative_to(docs)}: {'・'.join(f'{n:02d}' for n in left)}（{len(defined)}件のうち{len(left)}件）")
    print(f"対応表（テスト仕様書§2）に出てこないテストケース（参考。{files}文書）", "なし" if not miss else f"{len(miss)}文書")
    for b in miss:
        print("  ", b)


def helpers_check(pat_dir, tests_dir):
    """パターンガイド§3の切り出し候補の表の、補助関数の名前がtests/にあるか。

    まだ切り出していない行は1列目の名前、切り出した日のある行は最後の列の`名前(引数)`を確かめる。"""
    words = set()
    for root, dirs, files in os.walk(tests_dir):
        dirs[:] = [d for d in dirs if d not in ("node_modules", "test-results", "playwright-report")]
        for fn in files:
            if fn.endswith((".ts", ".js")):
                with open(os.path.join(root, fn), encoding="utf-8") as f:
                    words.update(re.findall(r"[A-Za-z_$][\w$]*", f.read()))
    missing, seen = [], 0
    for fn in sorted(os.listdir(pat_dir)):
        if not fn.endswith(".md"):
            continue
        with open(os.path.join(pat_dir, fn), encoding="utf-8") as f:
            in_table = False
            for no, line in enumerate(f.read().splitlines(), 1):
                if not line.lstrip().startswith("|"):
                    in_table = False
                    continue
                if re.match(r"\s*\| *補助関数", line):
                    in_table = True
                    continue
                if not in_table:
                    continue
                c = split_cells(line)
                done = re.search(r"\d{4}-\d{2}-\d{2}", c[-1])
                names = re.findall(r"`([A-Za-z_$][\w$]*)\(", c[-1]) if done else re.findall(r"`([A-Za-z_$][\w$]*)(?:\([^`]*\))?`", c[0])
                for n in names:
                    seen += 1
                    if n not in words:
                        missing.append(f"patterns/{fn}:{no} {n}")
    print(f"パターンガイドの補助関数（{seen}個）: tests/に無いもの", "なし" if not missing else f"{len(missing)}件")
    for b in missing:
        print("  ", b)


def security_without_id(docs):
    """仕様書の「セキュリティ上の懸念点」の節の箇条書きのうち、台帳IDの無いもの（続きの字下げの行も1件に含める）。"""
    out = []
    for root, dirs, files in os.walk(docs):
        dirs[:] = sorted(x for x in dirs if x not in ("templates", "rules", "_work"))
        for fn in sorted(files):
            if not fn.endswith(".md") or fn.startswith(("03_", "04_")):
                continue
            path = os.path.join(root, fn)
            items, level = [], 0
            with open(path, encoding="utf-8") as f:
                for no, line in enumerate(f.read().splitlines(), 1):
                    m = re.match(r"(#+) ", line)
                    if m:
                        if "セキュリティ上の懸念" in line:
                            level = len(m.group(1))
                        elif len(m.group(1)) <= level:
                            level = 0
                    elif level and line.startswith("- "):
                        items.append([no, line])
                    elif level and items and line.startswith("  "):
                        items[-1][1] += line
            for no, text in items:
                if not FND_RE.search(text) and not re.match(r"- (なし|無し|該当なし|特になし)", text) \
                        and not re.fullmatch(r"- .{0,20}`0\d_[a-z_]+\.md`[ 　]*§?[\d.]*(を参照)?。?", text):
                    out.append(f"{os.path.relpath(path, docs)}:{no} {text[2:62]}")
    return out


def char_overlap(head, title):
    """短い呼び名の文字のうち、台帳の件名にも現れる文字の割合（要点の短い呼び名を食い違いとしないため）。"""
    chars = [c for c in head if not c.isspace()]
    if not chars:
        return 1.0
    return sum(1 for c in chars if c in title) / len(chars)


def paren_text(s):
    """文字列の先頭の全角括弧の中身（入れ子の括弧を含む）。先頭が括弧でない・閉じていなければ空。"""
    m = re.match(r"`?\s*（", s)
    if not m:
        return ""
    depth = 0
    for i in range(m.end() - 1, len(s)):
        depth += {"（": 1, "）": -1}.get(s[i], 0)
        if depth == 0:
            return s[m.end():i]
    return ""


def norm_title(s):
    return re.sub(r"[`「」『』〈〉<>\s:：（）()、。・?]", "", s)


TC_RE = re.compile(r"TC-[A-Z]+-\d{3}-\d{2}(?!\d)")
UNIT_RE = re.compile(r"(?<![A-Z0-9-])(?:SCR|BAT|RPT|IF|CMN)-\d{3}(?![\d-])")
FND_RE = re.compile(r"FND-[A-Z]+(?:-\d{3})?-\d{2}(?![\d-])")
PROVISIONAL_RE = re.compile(r"（新規候補）|台帳候補（仮|仮ID ?FND-|FND-[A-Z]+-[A-Z]-\d{2}|FND-[A-Z]+(?:-\d{3})?-\?\d*|FND-[A-Z]+-\d{3}-(?![\d?？A-Za-z])|[・、]\?\d+(?![\d.])")
LIST_DOCS = ["課題台帳.md", "仕様単位一覧.md", "画面一覧.md", "帳票一覧.md",
             "テーブル一覧.md", "メッセージ一覧.md", "コード値一覧.md", "用語集.md"]


def split_cells(line):
    """表の1行をセルに分ける。バッククォートの中と`\\|`の縦棒は区切りにしない。"""
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    cells, cur, code, i = [], "", False, 0
    while i < len(s):
        ch = s[i]
        if ch == "\\" and i + 1 < len(s) and s[i + 1] == "|":
            cur += "\\|"; i += 2; continue
        if ch == "`":
            code = not code
        if ch == "|" and not code:
            cells.append(cur.strip()); cur = ""
        else:
            cur += ch
        i += 1
    cells.append(cur.strip())
    return cells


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
    s.add_argument("--similar-ok", action="store_true", help="似た件名・同じ根拠の行があっても、別の問題と確かめたうえで登録する")
    s.set_defaults(f=finding_add)

    s = sub.add_parser("finding-import")
    s.add_argument("--file", required=True); s.add_argument("--dry-run", action="store_true")
    s.set_defaults(f=finding_import)

    s = sub.add_parser("finding-fill")
    s.add_argument("--unit", required=True); s.add_argument("--map", required=True, action="append")
    s.add_argument("--dry-run", action="store_true")
    s.set_defaults(f=finding_fill)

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
    g.add_argument("--item", type=str); g.add_argument("--finding", type=str)
    s.add_argument("--section", help="見出しにこの語を含む節の中の表だけを見る（例: \"改修 008-category-product-sort\"）")
    s.add_argument("--status", required=True); s.add_argument("--by"); s.add_argument("--date"); s.add_argument("--note")
    s.set_defaults(f=checklist_set)

    s = sub.add_parser("approve")
    s.add_argument("--file", required=True, action="append")
    s.add_argument("--gate", required=True, choices=list(GATES))
    s.add_argument("--by", required=True); s.add_argument("--date"); s.add_argument("--note", default="")
    s.add_argument("--recorder", default="オーケストレーター")
    s.set_defaults(f=approve)

    s = sub.add_parser("check")
    s.set_defaults(f=check)

    a = p.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
