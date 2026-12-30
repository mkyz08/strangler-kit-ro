#!/usr/bin/env python3
"""改修の規模（新規・改造・流用・自動生成）、テスト対象量、テスト結果と試験密度を、改修ごとに記録する。決まりは docs/rules/test_density.md。

使い方（プロジェクトのルートで）:
  python3 -I scripts/metrics/change_size.py --base <改修前のコミット> --src src/<システム> --change <変更ID> \\
      [--judge specs/<変更ID>/規模の判断.tsv] [--map-root legacy/<システム>=src/<システム>] \\
      [--run docs/_work/runs/<実行の記録>.txt ...] [--junit 単体=<JUnitのXMLのglob> ...] [--items 結合=<件数> ...] \\
      [--out specs/<変更ID>/規模とテスト結果.md] [--ledger docs/改修の規模とテスト結果.md]
  python3 -I scripts/metrics/change_size.py --self-test

数え方（空白行・コメント・字下げだけの違いは数えない）:
  新規      足した行
  改造      修正した行と削除した行（置き換えは、行数の少ない方を修正、残りを新規か削除とする）
  流用      改造・追加のあった関数の中の、変えていない行。関数に分けられない種類（HTML・SQL等）は、ファイルを1つの関数とみなす
  流用（呼び出し元）  変えた関数を呼ぶ関数のうち、影響があると人が判断したものの全部の行
  自動生成  基準の［自動生成］に当てはまるファイルの、足した行・修正した行・削除した行。上のどれにも入れない
数字には単位を付ける。行数は L、1,000行は kL、試験密度は 件/kL。テストのコード（基準の［テスト］の場所）は規模に入れない。
テスト対象量 = 種類ごとの行数 × 換算率。基準（換算率・目標密度・自動生成とテストの見分け方）は docs/試験密度の基準.toml（--criteria）。

判断の表（--judge。TSV）: 1列目の場所は「パス」か「パス#関数」。同じ名前の関数は全部に当たる。
  <場所><TAB>あり|なし<TAB>理由          呼び出し元の候補に影響があるか。候補に無い場所も「あり」で足せる
  再実施<TAB><単位ID,単位ID>|なし<TAB>理由   対応表から決まらないコードのために再実施する単位
終了コード1: 判断していない呼び出し元・判断の表の誤り・再実施の漏れ・失敗したテストがある。試験密度の不足は警告だけで、終了コードは変えない。
"""
import argparse
import collections
import fnmatch
import glob
import pathlib
import re
import subprocess
import sys
import tomllib
import xml.etree.ElementTree as ET
from difflib import SequenceMatcher

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from legacy_code_and_tests import BRACED, KIND, SCAN, blank, effective, pair, read_map  # noqa: E402

Member = collections.namedtuple("Member", "name params first last func")
COLS = ("新規", "修正", "削除", "流用", "呼び出し元", "自動生成")
KINDS = ("新規", "改造", "流用", "自動生成")
LEVELS = ("単体", "結合", "E2E")


def masked(text, kind):
    return SCAN[kind].sub(lambda m: blank(m.group()), text)


def drop_annotations(s):
    out, i = [], 0
    for m in re.finditer(r"@(?!interface\b)[\w.]+\s*(\()?", s):
        if m.start() < i:
            continue
        out.append(s[i:m.start()])
        i = m.end()
        if m.group(1):
            end = pair(s, m.end() - 1, "(", ")")
            i = end + 1 if end > 0 else len(s)
    return "".join(out) + s[i:]


def members(text, kind):
    """クラスの直下の関数・変数の並び。関数に分けられなければ None"""
    if kind == "vb":
        out, start = [], None
        for no, line in enumerate(masked(text, kind).split("\n"), 1):
            m = re.match(r"\s*(?:<.*>\s*)?(?:(?:Public|Private|Protected|Friend|Shared|Overrides|Overridable|Overloads|Shadows|Async|Default|ReadOnly|WriteOnly|NotOverridable)\s+)*(Sub|Function|Property)\s+(\w+)\s*(\(.*)?", line, re.I)
            if m and not start:
                start = (m.group(2), re.sub(r"\s+", " ", m.group(3) or ""), no, m.group(1).lower())
            elif start and re.match(rf"\s*End\s+{start[3]}\b", line, re.I):
                out.append(Member(start[0], start[1], start[2], no, True))
                start = None
        return out
    if kind not in BRACED:
        return None
    s, out = masked(text, kind), []
    line = lambda i: s.count("\n", 0, i) + 1

    def emit(a, b, head, func_allowed=True):
        h = drop_annotations(head)
        m = re.search(r"(\w+)\s*\(", h)
        eq = re.search(r"(?<![=!<>])=(?![=>])", h)
        if m and s[b] == ";" and not h[:m.start()].strip():  # 列挙の値（A("x"), B("y");）。関数の宣言には戻り値の型がある
            func_allowed = False
        if func_allowed and m and not (eq and eq.start() < m.start()) and m.group(1) not in ("if", "for", "while", "switch", "catch", "return", "foreach"):
            end = pair(h, m.end() - 1, "(", ")")
            out.append(Member(m.group(1), re.sub(r"\s+", " ", h[m.end():end]).strip(), line(a), line(b), True))
        else:
            names = re.findall(r"[A-Za-z_]\w*", re.sub(r"\([^()]*\)", "", h[:eq.start()] if eq else h))
            out.append(Member(names[-1] if names else "", "", line(a), line(b), False))

    def parse(i, end):
        start = None
        while i < end:
            c = s[i]
            if start is None and not c.isspace():
                start = i
            if c == "(":
                i = pair(s, i, "(", ")")
                if i < 0:
                    return False
            elif c == ";":
                emit(start, i, s[start:i])
                start = None
            elif c == "}":
                return False
            elif c == "{":
                close, head = pair(s, i, "{", "}"), s[start:i]
                if close < 0:
                    return False
                h = drop_annotations(head)
                if re.search(r"(?<![=!<>])=(?![=>])", re.sub(r"\([^()]*\)", "", h)):
                    i = close
                elif re.search(r"\b(class|interface|enum|record|struct|trait|namespace)\s+[\w\\.]+", h):
                    out.append(Member(re.search(r"\b(?:class|interface|enum|record|struct|trait|namespace)\s+([\w\\.]+)", h).group(1), "", line(start), line(i), False))
                    if not parse(i + 1, close):
                        return False
                    i, start = close, None
                else:
                    emit(start, close, head)
                    i, start = close, None
            i += 1
        if start is not None:
            emit(start, end - 1, s[start:end], False)
        return True

    return out if parse(0, len(s)) else None


class Source:
    def __init__(self, text, kind):
        self.text, self.kind = text, kind
        code = SCAN[kind].sub(lambda m: m.group() if m.group("s") is not None else blank(m.group()), text)
        self.lines = [(i, " ".join(t.split())) for i, t in enumerate(code.split("\n"), 1) if t.strip()]
        self.eff = {i for i, _ in self.lines}
        self.members = members(text, kind)
        if self.members is None:
            self.members = [Member("", "", 1, text.count("\n") + 1, True)]
            self.whole = True
        else:
            self.whole = False

    def at(self, no):
        """その行を含む、いちばん内側の要素"""
        hit = [m for m in self.members if m.first <= no <= m.last]
        return min(hit, key=lambda m: m.last - m.first) if hit else None

    def body(self, m):
        return {i for i in self.eff if m.first <= i <= m.last}


def match_members(old, new):
    """{新しい要素: 前の要素}。引数が変わった関数は、同じ名前どうしを順に組にする"""
    pairs, left = {}, list(old)
    for exact in (True, False):
        for m in new:
            if m in pairs:
                continue
            hit = next((o for o in left if o.name == m.name and o.func == m.func and (not exact or o.params == m.params)), None)
            if hit:
                pairs[m] = hit
                left.remove(hit)
    return pairs


def compare(old, new):
    """1ファイルの (種類ごとの行数, 変えた前からある要素, 新しい要素, 前の要素との組)"""
    n, touched = collections.Counter(), {}
    pairs = match_members(old.members, new.members) if old and new else {}
    if not old:
        n["新規"] = len(new.lines)
        return n, touched, [m for m in new.members if m.func], pairs
    if not new:
        n["削除"] = len(old.lines)
        return n, touched, [], pairs
    # 関数は組にしたものどうしで比べ（置き場所が変わっただけなら変更に数えない）、関数の外の行は残りをまとめて比べる
    def split(src):
        parts = collections.defaultdict(list)
        for no, t in src.lines:
            m = src.at(no)
            parts[m if m and m.func else None].append(t)
        return parts

    was, now = split(old), split(new)
    funcs = {m: o for m, o in pairs.items() if m.func}
    for m, o in [(None, None), *funcs.items()]:
        x, y, before = was[o], now[m], n["新規"] + n["修正"] + n["削除"]
        same = 0
        for tag, a1, a2, b1, b2 in SequenceMatcher(None, x, y, autojunk=False).get_opcodes():
            if tag == "equal":
                same += b2 - b1
                continue
            mod = min(a2 - a1, b2 - b1)
            n["修正"] += mod
            n["新規"] += b2 - b1 - mod
            n["削除"] += a2 - a1 - mod
        if m and n["新規"] + n["修正"] + n["削除"] > before:
            touched[m] = o
            n["流用"] += same
    fresh = [m for m in new.members if m.func and m not in pairs]
    n["新規"] += sum(len(now[m]) for m in fresh)
    n["削除"] += sum(len(was[o]) for o in old.members if o.func and o not in funcs.values())
    return n, touched, fresh, pairs


def git(root, *args):
    r = subprocess.run(["git", "-c", "core.quotepath=false", *args], cwd=root, capture_output=True)
    if r.returncode:
        sys.exit("git " + " ".join(args[:3]) + ": " + r.stderr.decode(errors="replace").strip())
    return r.stdout


def decode(raw):
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp932", errors="replace")
    return text.replace("\r\n", "\n")


def key(path, m):
    return f"{path}#{m.name}" if m and m.name else path


def callers(name, owner, path, sources):
    """関数を呼ぶ (場所のパス, 要素, 確かさ)。変数の型が別のクラスと分かる呼び出しは除く。
    型が分からず、クラス名もそのファイルに出てこないものは、確かさを False にする"""
    prop = re.match(r"(?:get|is|Get|Is)([A-Z]\w*)$", name)
    call = rf"(?<![\w$]){re.escape(name)}\s*\(|(?:::|\bAddressOf\s+){re.escape(name)}\b"
    if prop:
        call += rf"|(?<=\.){prop.group(1)[0].lower()}{re.escape(prop.group(1)[1:])}\b(?!\s*\()"
    own = rf"\b{re.escape(owner)}\b"
    for p, src in sources.items():
        front = src.whole
        body = src.text if front else masked(src.text, src.kind)
        # HTMLだけのテンプレートは、項目の後ろの呼び出しだけを見る（URLの /delete(id=…) や window.print() は呼び出し元でない）
        plain = front and p.lower().endswith((".html", ".htm", ".twig", ".tpl"))
        hits = {}
        for m in re.finditer(call, body):
            no = body.count("\n", 0, m.start()) + 1
            before = re.search(r"(?:(\w+)\s*(?:\([^()]*\)\s*)?)?(\.|::|->)\s*$", body[max(0, m.start() - 200):m.start()])
            if body[m.start():m.start() + 2] == "::":
                before = re.search(r"(\w+)()$", body[max(0, m.start() - 200):m.start()])
            who = before.group(1) if before else None
            if plain and (not before or who in ("window", "globalThis", "self", "document", "Math", "JSON", "console")):
                continue
            if not front and p != path and not before and not re.search(rf"(?:extends|implements|Inherits|import\s+static|:)[^{{;]*{own}", body):
                continue
            sure = front or p == path or bool(re.search(own, body))
            if not front and who and who not in ("this", "super", "Me", "MyBase", owner):
                types = set(re.findall(rf"\b([A-Z]\w*)(?:<[^;(){{}}]*>)?\s+{re.escape(who)}\b\s*[;=,):]", body)) | set(re.findall(rf"\b{re.escape(who)}\s+As\s+(?:New\s+)?([\w.]+)", body, re.I))
                if types and not any(re.search(own, t) for t in types):
                    continue
                sure = sure if types else bool(re.search(own, body)) and who[:1].islower()
                if who[:1].isupper() and who != owner:
                    continue
            hits[no] = hits.get(no, False) or sure
        for m in {src.at(x) for x in hits if x in src.eff}:
            if m and (p != path or m.name != name):
                yield p, m, any(ok for x, ok in hits.items() if m.first <= x <= m.last)


def read_judge(path):
    rows, units, errors = {}, [], []
    if path and path.is_file():
        for no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip() or line.startswith("#"):
                continue
            c = [x.strip() for x in line.split("\t")] + ["", ""]
            if not c[2]:
                errors.append(f"判断の表 {no}行目: 理由がありません")
            if c[0] == "再実施":
                units.append((re.findall(r"[A-Z]+-\d+", c[1]), c[2]))
            elif c[1] in ("あり", "なし"):
                if c[0] in rows:
                    errors.append(f"判断の表 {no}行目: 同じ場所が2回あります: {c[0]}")
                rows[c[0]] = (c[1] == "あり", c[2])
            else:
                errors.append(f"判断の表 {no}行目: 2列目は あり か なし です: {c[1]}")
    return rows, units, errors


def read_runs(paths):
    """{テストの題: (合否, 単位の集合)}。後の記録と再試行の結果で上書きする"""
    tests = {}
    for p in paths:
        for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
            m = re.match(r"\s*(✓|✘|ok|x|-)\s+\d+\s+(.+?)(?:\s+\((?:\d[\d.]*(?:ms|s|m|h))\))?\s*$", line)
            if not m:
                continue
            title = re.sub(r"\s*\(retry #\d+\)", "", m.group(2))
            title = re.sub(r":\d+:\d+ › ", " › ", title, count=1)
            state = {"✓": "合格", "ok": "合格", "-": "飛ばした"}.get(m.group(1), "失敗")
            tests[title] = (state, set(re.findall(r"@([A-Z]+-\d+)", title)))
    return tests


def test_volume(n, rate):
    size = {"新規": n["新規"], "改造": n["修正"] + n["削除"], "流用": n["流用"] + n["呼び出し元"], "自動生成": n["自動生成"]}
    return size, sum(size[k] * rate[k] / 100 for k in KINDS)


def self_test():
    A = 'package p;\nimport x.Y;\n@Svc("{")\nclass A {\n  private int n = 1;\n  static final F f = new F() { void q() { } };\n  // c\n  @Get("/a")\n  int one(int a) {\n    int b = a;\n    return b;\n  }\n  void two() { one(1); }\n  int gone() {\n    return 9;\n  }\n}\n'
    B = A.replace("    return b;", "    b++;\n    return b + 1;").replace("  // c\n", "  // changed\n\n").replace("  int gone() {\n    return 9;\n  }\n", "").replace("  void two()", "  int three() {\n    return 3;\n  }\n  void two()")
    a, b = Source(A, "java"), Source(B, "java")
    n, touched, new, _ = compare(a, b)
    sig = compare(Source("class A {\n  int f(int a) {\n    return a;\n  }\n}\n", "java"), Source("class A {\n  int f(int a, int b) {\n    return a;\n  }\n}\n", "java"))
    indent = compare(a, Source(A.replace("    return b;", "      return   b; // x"), "java"))[0]
    html = compare(Source("<p>\na\nb\n</p>\n", "markup"), Source("<p>\na\nc\n</p>\n", "markup"))[0]
    vb = Source("Class A\n Public Function F(a) As Integer\n  Return 1\n End Function\n Sub G()\n  F(1)\n End Sub\nEnd Class\n", "vb")
    call = [(p, m.name) for p, m, _ in callers("one", "A", "A.java", {"A.java": a})]
    prop = [(p, sure) for p, m, sure in callers("getDueDate", "A", "A.java", {"t.html": Source('<p th:text="${i.dueDate}">\n', "markup"), "B.java": Source("class B {\n  void z() { x.y().getDueDate(); }\n}\n", "java"), "C.java": Source("class C {\n  A a; Z z;\n  void u() { z.getDueDate(); }\n  void v() { a.getDueDate(); }\n}\n", "java"), "u.html": Source("<a th:href=\"@{/x/getDueDate(id=1)}\">\n", "markup")})]
    size, vol = test_volume(collections.Counter({"新規": 10, "修正": 4, "削除": 1, "流用": 20, "呼び出し元": 30, "自動生成": 100}), {"新規": 100, "改造": 100, "流用": 20, "自動生成": 10})
    checks = [
        ("要素の分け方", [(m.name, m.func) for m in a.members], [("p", False), ("Y", False), ("A", False), ("n", False), ("f", False), ("one", True), ("two", True), ("gone", True)]),
        # 足した b++ と three の3行は新規、return の行は修正、gone の3行は削除
        ("行の種類", [n[k] for k in ("新規", "修正", "削除", "流用")], [4, 1, 3, 4]),
        ("変えた関数", [m.name for m in touched], ["one"]),
        ("新しい関数", [m.name for m in new], ["three"]),
        ("引数を変えた関数は新規にしない", ([m.name for m in sig[1]], sig[2], sig[0]["修正"], sig[0]["流用"]), (["f"], [], 1, 2)),
        ("字下げとコメントだけの違い", sum(indent.values()), 0),
        ("HTMLはファイルを1つの関数とみなす", (html["修正"], html["流用"]), (1, 3)),
        ("VBの関数", [(m.name, m.first, m.last) for m in vb.members], [("F", 2, 4), ("G", 5, 7)]),
        ("列挙の値は関数にしない", [(m.name, m.func) for m in Source('enum E {\n  X("a"), Y("b");\n  int g();\n}\n', "java").members][1:], [("Y", False), ("g", True)]),
        ("呼び出し元", call, [("A.java", "two")]),
        ("画面からの項目の参照と、クラス名の手掛かり", prop, [("t.html", True), ("B.java", False), ("C.java", True)]),
        ("換算", (size["改造"], size["流用"], vol), (5, 50, 35.0)),
    ]
    ng = [c for c in checks if c[1] != c[2]]
    for c in ng:
        print("NG", *c)
    print(f"self-test: {len(checks) - len(ng)}/{len(checks)}")
    return 1 if ng else 0


def main():
    if "--self-test" in sys.argv:
        return self_test()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=pathlib.Path, default=pathlib.Path("."))
    ap.add_argument("--base", required=True)
    ap.add_argument("--head", help="省くと作業中のファイル")
    ap.add_argument("--src", required=True)
    ap.add_argument("--change", required=True)
    ap.add_argument("--criteria", default="docs/試験密度の基準.toml")
    ap.add_argument("--judge", type=pathlib.Path)
    ap.add_argument("--map", default="docs/単位と現行コードの対応.tsv")
    ap.add_argument("--map-root", default="", metavar="対応表の先頭=ソースの先頭")
    ap.add_argument("--run", action="append", default=[], type=pathlib.Path)
    ap.add_argument("--junit", action="append", default=[], metavar="段階=glob")
    ap.add_argument("--items", action="append", default=[], metavar="段階=件数")
    ap.add_argument("--out", type=pathlib.Path)
    ap.add_argument("--ledger", type=pathlib.Path)
    a = ap.parse_args()
    root = a.root.resolve()
    crit = tomllib.loads((root / a.criteria).read_text(encoding="utf-8"))
    rate, goal = crit["換算率"], crit["目標密度"]
    if set(rate) != set(KINDS) or not goal or set(goal) - set(LEVELS):
        sys.exit(f"{a.criteria}: 換算率は {'・'.join(KINDS)}、目標密度は {'・'.join(LEVELS)} で書いてください")
    gen = crit.get("自動生成", {})
    is_test = lambda p: any(fnmatch.fnmatchcase(p, g) for g in crit.get("テスト", {}).get("場所", []))

    # 今のソースと、変わったファイル
    names = git(root, "ls-files", "-z", *([] if a.head is None else ["--with-tree=" + a.head]), "--cached", "--others", "--exclude-standard", "--", a.src).decode().split("\0")
    load = (lambda p: (root / p).read_bytes() if (root / p).is_file() else None) if a.head is None else (
        lambda p: (lambda r: r.stdout if not r.returncode else None)(subprocess.run(["git", "show", f"{a.head}:{p}"], cwd=root, capture_output=True)))
    kind_of = lambda p: KIND.get(pathlib.Path(p).suffix.lower())
    sources = {}
    for p in sorted(set(filter(None, names))):
        if kind_of(p) and not is_test(p) and (raw := load(p)) is not None:
            sources[p] = Source(decode(raw), kind_of(p))
    raw = git(root, "diff", "--name-status", "-z", "-M", a.base, *([a.head] if a.head else []), "--", a.src).decode().split("\0")
    changed, i = [], 0
    while i < len(raw) - 1:
        st = raw[i][0]
        old, new = (raw[i + 1], raw[i + 2]) if st in "RC" else (raw[i + 1], raw[i + 1])
        i += 3 if st in "RC" else 2
        changed.append((None if st == "A" else old, None if st == "D" else new))
    if a.head is None:
        changed += [(None, p) for p in git(root, "ls-files", "-z", "--others", "--exclude-standard", "--", a.src).decode().split("\0") if p]

    is_gen = lambda p, t: any(fnmatch.fnmatchcase(p, g) for g in gen.get("場所", [])) or any(x in "\n".join(t.split("\n")[:30]) for x in gen.get("目印", []))
    rows, uncounted, touched, fresh, olds, generated = {}, [], [], [], {}, set()
    for old, new in changed:
        p = new or old
        if is_test(p):
            continue
        if not kind_of(p):
            uncounted.append(p)
            continue
        o = Source(decode(git(root, "show", f"{a.base}:{old}")), kind_of(old)) if old and kind_of(old) else None
        s = sources.get(new) if new else None
        n, t, f, _ = compare(o, s)
        if is_gen(p, (s or o).text):
            generated.add(p)
            n = collections.Counter({"自動生成": n["新規"] + n["修正"] + n["削除"]})
            t, f = {}, []
        if not sum(n.values()):
            continue
        rows[p] = n
        if o:
            olds[p] = (old, o)
        touched += [(p, m, om) for m, om in t.items()]
        fresh += [(p, m) for m in f]

    # 呼び出し元。影響があると判断したものは、その呼び出し元も候補にする
    judge, extra_units, errors = read_judge(a.judge and root / a.judge)
    done, counted, cand, weak, hit_rows = set(), {(p, m) for p, m, _ in touched} | set(fresh), {}, collections.Counter(), set()
    queue = [(p, m) for p, m, _ in touched if m.name]

    def judged(p, m):
        return next((k for k in (key(p, m), p) if k in judge), None)

    def include(p, m):
        rows.setdefault(p, collections.Counter())["呼び出し元"] += len(sources[p].body(m))
        counted.add((p, m))
        if m.name:
            queue.append((p, m))

    for place, (yes, _) in judge.items():
        p, _, name = place.partition("#")
        found = [m for m in sources[p].members if m.func and (not name or m.name == name)] if p in sources else []
        if not found:
            errors.append(f"判断の表の場所がソースにありません: {place}")
    for _ in range(100000):
        if not queue:
            for place, (yes, _r) in judge.items():
                p, _, name = place.partition("#")
                if yes and place not in hit_rows and p in sources:
                    hit_rows.add(place)
                    for m in sources[p].members:
                        if m.func and (not name or m.name == name) and (p, m) not in counted:
                            cand.setdefault((p, m), set()).add("（人が足した）")
                            include(p, m)
            if not queue:
                break
        p, m = queue.pop(0)
        if (p, m.name) in done:
            continue
        done.add((p, m.name))
        for q, c, sure in callers(m.name, pathlib.Path(p).stem.split(".")[0], p, sources):
            if q in generated or is_gen(q, sources[q].text):
                continue
            if not sure:
                weak[f"{key(q, c)}` → `{m.name}（{pathlib.Path(p).name}）"] += 1
                continue
            if (q, c) in counted and (q, c) not in cand:
                continue
            first = (q, c) not in cand
            cand.setdefault((q, c), set()).add(m.name)
            k = judged(q, c)
            if first and k:
                hit_rows.add(k)
                if judge[k][0] and (q, c) not in counted:
                    include(q, c)
    todo = sorted({(key(p, m), "、".join(sorted(v))) for (p, m), v in cand.items() if not judged(p, m)})
    errors += [f"判断の表の行が、呼び出し元の候補にありません（不要なら消す）: {k}" for k, (yes, _) in judge.items() if not yes and k not in hit_rows]

    # 再実施する単位。対応表は改修前の行・関数で書いてあるので、改修前のソースに当てる
    units, unmapped = collections.defaultdict(set), []
    mapping, (mfrom, _, mto) = [], a.map_root.partition("=")
    if (root / a.map).is_file():
        for _, place, unit in read_map(root / a.map):
            path, methods, ranges = re.fullmatch(r"(.+?)(?:#([\w,]+)|:(\d+-\d+(?:,\d+-\d+)*))?", place).groups()
            mapping.append((mto + path[len(mfrom):] if mfrom and path.startswith(mfrom) else path, methods, ranges, unit))

    def unit_of(p, m, om):
        old_path = olds[p][0] if p in olds else p
        for path, methods, ranges, unit in mapping:
            if not fnmatch.fnmatchcase(old_path, path):
                continue
            ref = om or (m if p not in olds and p in rows and rows[p]["呼び出し元"] else None)
            if methods and m.name in methods.split(",") or not methods and not ranges:
                return unit
            if ranges and ref and any(int(x) <= ref.last and ref.first <= int(y) for x, y in (r.split("-") for r in ranges.split(","))):
                return unit
        return None

    targets = touched + [(p, m, None) for p, m in fresh] + [(p, m, None) for p, m in cand if (p, m) in counted]
    for p, m, om in targets:
        u = unit_of(p, m, om)
        if u and re.fullmatch(r"[A-Z]+-\d+(?:\+[A-Z]+-\d+)*", u):
            for x in u.split("+"):
                units[x].add(key(p, m))
        else:
            unmapped.append((key(p, m), u or "対応表に無い"))
    for ids, reason in extra_units:
        for x in ids:
            units[x].add("判断の表: " + reason)
    unmapped = sorted(set(unmapped))
    if unmapped and not extra_units:
        errors.append(f"単位の決まらない対象が{len(unmapped)}件あります。判断の表に「再実施」の行（無ければ「なし」）と理由を書いてください")

    # テスト結果
    tests = read_runs([root / r for r in a.run])
    items, result = collections.Counter(), collections.defaultdict(collections.Counter)
    for title, (state, tags) in tests.items():
        for u in tags & set(units):
            result[u][state] += 1
        if tags & set(units):
            items["E2E"] += state != "飛ばした"
            result["E2E"][state] += 1
    ran = {"E2E"} if tests else set()
    for spec in a.junit:
        level, _, pattern = spec.partition("=")
        files = glob.glob(str(root / pattern), recursive=True)
        if level not in LEVELS or not files:
            errors.append(f"--junit の段階か報告のファイルがありません: {spec}")
            continue
        ran.add(level)
        for f in files:
            for tc in ET.parse(f).iter("testcase"):
                state = "失敗" if tc.find("failure") is not None or tc.find("error") is not None else "飛ばした" if tc.find("skipped") is not None else "合格"
                result[level][state] += 1
                items[level] += state != "飛ばした"
    for spec in a.items:
        level, _, c = spec.partition("=")
        if level not in LEVELS or not c.isdigit():
            sys.exit(f"--items は 単体=12 の形で書いてください: {spec}")
        ran.add(level)
        items[level] += int(c)
    if tests:
        errors += [f"再実施の漏れ: {u} のテストが実行の記録にありません" for u in sorted(units) if not result[u]]
    errors += [f"失敗したテストがあります: {k} {c['失敗']}件" for k, c in sorted(result.items()) if c["失敗"] and k in LEVELS]

    total = collections.Counter()
    for n in rows.values():
        total.update(n)
    size, vol = test_volume(total, rate)
    warn, dens = [], []
    for level in LEVELS:
        if level not in goal:
            reason = crit.get("対象外", {}).get(level)
            dens.append((level, "対象外", "—", "—", "—", reason or "理由が書かれていない"))
            if not reason:
                warn.append(f"{level}の目標密度も、対象外の理由も、基準に書かれていない")
            continue
        need = vol * goal[level] / 1000
        got = items[level]
        d = got * 1000 / vol if vol else 0
        ok = not vol or d >= goal[level]
        note = "達している" if ok else f"**不足（あと{max(1, -int(-(need - got) // 1))}件）**"
        if level not in ran:
            note += "。結果が渡されていない" if vol else ""
        dens.append((level, f"{goal[level]:g} 件/kL", f"{need:.1f} 件", f"{got} 件", f"{d:.1f} 件/kL", note))
        if not ok:
            warn.append(f"{level}の試験密度 {d:.1f}件/kL が、目標の {goal[level]:g}件/kL より低い（実施{got}件、必要{need:.1f}件）")

    f1 = lambda x: f"{x:,.1f}"
    out = [f"# 改修の規模とテスト結果: {a.change}", "", "`scripts/metrics/change_size.py`で作る。手で直さない（判断は判断の表、基準は基準のファイルを直す）。決まりは`docs/rules/test_density.md`。", "",
           f"- 改修前: `{a.base}`、対象: `{a.src}`、基準: `{a.criteria}`", f"- テスト対象量: **{f1(vol)} L（{vol / 1000:.3f} kL）**", ""]
    out += ["**警告**", ""] + [f"- {w}" for w in warn] + [""] if warn else []
    out += ["**残っていること**", ""] + [f"- {e}" for e in errors + ([f"影響を判断していない呼び出し元が{len(todo)}件ある（§4）"] if todo else [])] + [""] if errors or todo else []
    out += ["## 1. 規模とテスト対象量", "", "| 種類 | 規模（L） | 換算率（%） | テスト対象量（L） |", "|---|--:|--:|--:|"]
    detail = {"新規": "", "改造": f"（修正 {total['修正']:,} L・削除 {total['削除']:,} L）", "流用": f"（同じ関数 {total['流用']:,} L・呼び出し元 {total['呼び出し元']:,} L）", "自動生成": ""}
    out += [f"| {k}{detail[k]} | {size[k]:,} L | {rate[k]:g}% | {f1(size[k] * rate[k] / 100)} L |" for k in KINDS]
    out += [f"| **計** | {sum(size.values()):,} L | | **{f1(vol)} L** |", "",
            "| ファイル | " + " | ".join(f"{c}（L）" for c in COLS) + " | テスト対象量（L） |", "|---|" + "--:|" * (len(COLS) + 1)]
    pre = a.src.rstrip("/") + "/"
    short = lambda s: s[len(pre):] if s.startswith(pre) else s
    out += [f"| `{short(p)}` | " + " | ".join(f"{n[c]:,}" for c in COLS) + f" | {f1(test_volume(n, rate)[1])} |" for p, n in sorted(rows.items())]
    if uncounted:
        out += ["", "行数を数えていないファイル（設定・画像等。影響は人が見る）: " + "、".join(f"`{short(p)}`" for p in sorted(uncounted))]
    out += ["", "## 2. 試験密度", "", "| 段階 | 目標（件/kL） | 必要（件） | 実施（件） | 試験密度（件/kL） | 判定 |", "|---|--:|--:|--:|--:|---|"]
    out += ["| " + " | ".join(d) + " |" for d in dens]
    out += ["", "## 3. 再実施するテストと結果", "", "| 仕様単位 | 合格（件） | 失敗（件） | 飛ばした（件） | 対象になる理由 |", "|---|--:|--:|--:|---|"]
    for u, why in sorted(units.items()):
        shown = sorted(why)
        out.append(f"| {u} | {result[u]['合格']} | {result[u]['失敗']} | {result[u]['飛ばした']} | " + "<br>".join(f"`{short(x)}`" if not x.startswith("判断の表") else x for x in shown[:8]) + (f"<br>ほか{len(shown) - 8}件" if len(shown) > 8 else "") + " |")
    out += ["", "実行の記録: " + ("、".join(f"`{r}`" for r in a.run) if a.run else "渡されていない")]
    if unmapped:
        out += ["", "対応表から単位が決まらない対象（再実施する単位は、判断の表の「再実施」の行で決める）", ""] + [f"- `{short(k)}`（{u}）" for k, u in unmapped]
        out += [f"- 判断: 再実施 {'、'.join(ids) or 'なし'}。{r}" for ids, r in extra_units]
    out += ["", "## 4. 呼び出し元の判断", ""]
    table = sorted({(key(p, m), "、".join(sorted(v)), judged(p, m)) for (p, m), v in cand.items()}, key=lambda r: r[0])
    if table:
        out += ["| 呼び出し元 | 呼んでいる、変えた関数 | 影響 | 理由 |", "|---|---|---|---|"]
        out += [f"| `{short(k)}` | {v} | " + (f"{'あり' if judge[j][0] else 'なし'} | {judge[j][1]} |" if j else "**未判断** | |") for k, v, j in table]
    else:
        out.append("変えた関数を呼ぶ、変えていない関数は無い。")
    if weak:
        out += ["", "名前は同じだが、クラス名が出てこないので候補から外した呼び出し（別のクラスのものでないかは人が見る）", ""] + [f"- `{k}`" for k in sorted(weak)]
    text = "\n".join(out) + "\n"
    if a.out:
        (root / a.out).write_text(text, encoding="utf-8")
    else:
        print(text)
    if a.ledger:
        path = root / a.ledger
        head = ["# 改修ごとの規模とテスト結果", "", "`scripts/metrics/change_size.py --ledger`で足す。同じ変更IDの行は書き換わる。", "",
                "| 変更ID | 新規（L） | 改造（L） | 流用（L） | 自動生成（L） | テスト対象量（L） | " + " | ".join(f"{x}（件、件/kL）" for x in LEVELS) + " | 失敗（件） | 警告 |", "|---|" + "--:|" * 9 + "---|"]
        old = [x for x in path.read_text(encoding="utf-8").splitlines() if re.match(r"\| (?!変更ID)[^|]+ \|", x)] if path.is_file() else []
        old = [x for x in old if x.split(" | ")[0] != f"| {a.change}"]
        cells = ["対象外" if d[1] == "対象外" else f"{d[3]}、{d[4]}" for d in dens]
        state = "、".join([w.split("の試験密度")[0] + "の密度不足" if "試験密度" in w else w for w in warn] + (["判断か再実施が残っている"] if errors or todo else [])) or "なし"
        row = f"| {a.change} | " + " | ".join(f"{size[k]:,}" for k in KINDS) + f" | {f1(vol)} | " + " | ".join(cells) + f" | {sum(result[k]['失敗'] for k in LEVELS)} | {state} |"
        path.write_text("\n".join(head + sorted(old + [row])) + "\n", encoding="utf-8")
    print("規模: " + "、".join(f"{k} {size[k]:,} L" for k in KINDS) + f"、テスト対象量 {f1(vol)} L")
    print("再実施する単位: " + ("、".join(sorted(units)) or "なし"))
    for w in warn:
        print("警告:", w)
    for e in errors:
        print("誤り:", e, file=sys.stderr)
    for k, v in todo:
        print(f"未判断: {k}\t（{v} を呼ぶ）", file=sys.stderr)
    return 1 if errors or todo else 0


if __name__ == "__main__":
    sys.exit(main())
