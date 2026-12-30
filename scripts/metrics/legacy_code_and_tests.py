#!/usr/bin/env python3
"""現行のコード量と、単位ごとのE2Eテストの件数・試験密度を、Markdownの表で出す。

使い方（プロジェクトのルートで）:
  python3 -I scripts/metrics/legacy_code_and_tests.py [--out docs/規模と試験密度.md] [--test-env 名前=値]
  python3 -I scripts/metrics/legacy_code_and_tests.py --lines    対応表の行ごとに、数えた行数を出す（割り当ての確かめ用）
  python3 -I scripts/metrics/legacy_code_and_tests.py --self-test

コード量: 有効行（空白行とコメントだけの行を除く）。テンプレートの中の<script>のコメントは除かない。
E2E: npx playwright test --list（流さずに数える。値ごとに展開したテストは、値の数だけ数える）。ファイル名の先頭のIDで分ける。
数字には単位を付ける（行数は L、1,000行は kL、件数は件）。
試験密度: E2Eの件数 ÷ コード量（kL＝有効行1,000行）。小数1桁。

割り当て: docs/単位と現行コードの対応.tsv（場所<TAB>単位<TAB>任意の説明）。
  場所は、プロジェクトのルートからの相対パス。1つのクラスを複数の単位が使うときは、その中を分けて書く。
    legacy/app/Order.php                 ファイルの全部（* は / も含めて何にでも一致する）
    legacy/app/Order.php#search,buildSql  メソッドの全部（同じ名前のものを全部。Java・Kotlin・C#・PHP・JavaScriptの波括弧の言語）
    legacy/app/list.tpl:10-80,95-120      行の範囲
  先に書いた行が勝つ。メソッドを先に割り当て、後の行にファイルを書くと、残りの行だけがそこに入る。
  単位の欄: SCR-001 のほか、同じコードが一体のものは SCR-044+RPT-003 とまとめて書ける。ID以外の名前は共通のコードとして別の表に出す。
  長いパスの略記: 「J/<TAB>=legacy/app/src/main/java/com/example/」の行を先に書くと、J/ で始まる場所に使える。
終了コード1: 対応表の誤り（一致するファイル・メソッド・有効行が無い、範囲がファイルを超える）と、対応表に無い単位のE2E。
"""
import argparse
import collections
import fnmatch
import json
import os
import pathlib
import re
import subprocess
import sys

DQ, SQ = r'"(?:\\.|[^"\\])*"', r"'(?:\\.|[^'\\])*'"
DQ1, SQ1 = r'"(?:\\.|[^"\\\n])*"', r"'(?:\\.|[^'\\\n])*'"
BLOCK, LINE = r"/\*[\s\S]*?(?:\*/|\Z)", r"//[^\n]*"
# 種類: (文字列, コメント)
LANG = {
    "java": (rf'"""(?:\\.|[^\\])*?"""|{DQ1}|{SQ1}', rf"{BLOCK}|{LINE}"),
    "cs": (rf'@"(?:""|[^"])*"|{DQ1}|{SQ1}', rf"{BLOCK}|{LINE}"),
    "js": (rf"`(?:\\.|[^`\\])*`|{DQ1}|{SQ1}", rf"{BLOCK}|{LINE}"),
    "php": (rf"<<<[ \t]*(?P<q>['\"]?)(?P<tag>\w+)(?P=q)[\s\S]*?\n[ \t]*(?P=tag)\b|{DQ}|{SQ}", rf"{BLOCK}|(?://|#(?!\[))(?:(?!\?>)[^\n])*"),
    "vb": (r'"(?:""|[^"\n])*"', r"'[^\n]*"),
    "css": (rf"{DQ1}|{SQ1}", BLOCK),
    "sql": (r"'(?:''|[^'])*'", rf"{BLOCK}|--[^\n]*"),
    # HTML・JSP・ASPX・Razor・Smarty・Thymeleaf。<!--{ はSmartyの命令、<!--/*/ はThymeleafの描画する部分
    "markup": (r"(?!)", r"<!--\{\*[\s\S]*?\*\}-->|\{\*[\s\S]*?\*\}|<%--[\s\S]*?--%>|@\*[\s\S]*?\*@|<!--(?!\{|/\*/)[\s\S]*?-->"),
}
KIND = {".java": "java", ".kt": "java", ".cs": "cs", ".js": "js", ".ts": "js", ".jsx": "js", ".tsx": "js", ".php": "php", ".inc": "php",
        ".vb": "vb", ".css": "css", ".scss": "js", ".sql": "sql", **{x: "markup" for x in (
            ".html", ".htm", ".tpl", ".jsp", ".jspf", ".tag", ".aspx", ".ascx", ".master", ".cshtml", ".vbhtml", ".twig")}}
FRONT = {"markup", "css", "js"}
SCAN = {k: re.compile(f"(?P<s>{s})|(?P<c>{c})") for k, (s, c) in LANG.items()}
BRACED = {"java", "cs", "js", "php"}


def blank(s):
    return re.sub(r"[^\n]", " ", s)


def effective(text, kind):
    """有効行の行番号（1から）の集合"""
    code = SCAN[kind].sub(lambda m: m.group() if m.group("s") is not None else blank(m.group()), text)
    return {i for i, line in enumerate(code.split("\n"), 1) if line.strip()}


def pair(s, i, a, b):
    depth = 0
    for j in range(i, len(s)):
        depth += (s[j] == a) - (s[j] == b)
        if not depth:
            return j
    return -1


def method_lines(text, kind, name):
    """メソッドの、注釈から閉じ括弧までの行番号の集合。無ければ空"""
    s = SCAN[kind].sub(lambda m: blank(m.group()), text)
    found = set()
    for m in re.finditer(rf"(?<![\w.$>:])(?<!new ){re.escape(name)}\s*\(", s):
        close = pair(s, m.end() - 1, "(", ")")
        head = re.compile(r"[\w\s,.:?|<>\[\]\\&]*\{").match(s, close + 1) if close > 0 else None
        if not head:
            continue
        end = pair(s, head.end() - 1, "{", "}")
        first = s.count("\n", 0, m.start()) + 1
        lines = s.split("\n")
        while first > 1 and lines[first - 2].strip() and lines[first - 2].rstrip()[-1] not in ";{}":
            first -= 1
        found |= set(range(first, s.count("\n", 0, end) + 2))
    return found


def self_test():
    J = 'class A {\n  int x;\n\n  @Get("/a/{id}")\n  String f(int a,\n      int b) throws E {\n    // }\n    return "}";\n  }\n  void g() { f(1, 2); if (f(1)) { new f() { }; } }\n  void f() { }\n}\n'
    P = "<?php\n// x\n# y\nclass A {\n  #[Attr]\n  public static function &f($a = '}') : ?int\n  {\n    $s = <<<EOT\n// z\nEOT;\n    $this->f(1);\n  }\n  function g() { self::f(); }\n}\n"
    checks = [
        ("コメントと空行を除く", len(effective('a("//"); // x\n\n/* y\n z */\nb();\n', "java")), 2),
        ("PHPの#とヒアドキュメント", sorted(effective(P, "php"))[:4] + [9 in effective(P, "php")], [1, 4, 5, 6, True]),
        ("Smartyの命令は数え、コメントは除く", len(effective("<!--{* a\n b *}-->\n<!--{if $x}-->\n<!-- c -->\n<p>\n", "markup")), 2),
        ("Thymeleafのコメント", len(effective("<!--/* a */-->\n<!--/*/ <p> /*/-->\n", "markup")), 1),
        ("VBのコメント", len(effective("' a\nx = \"'\" ' b\n", "vb")), 1),
        ("SQLのコメント", len(effective("-- a\nSELECT '--x';\n", "sql")), 1),
        ("Javaの同名のメソッドと注釈", sorted(method_lines(J, "java", "f")), [4, 5, 6, 7, 8, 9, 11]),
        ("PHPのメソッド", sorted(method_lines(P, "php", "f")), [5, 6, 7, 8, 9, 10, 11, 12]),
        ("無いメソッドは空", method_lines(J, "java", "zz"), set()),
    ]
    ng = [(n, got, want) for n, got, want in checks if got != want]
    for x in ng:
        print("NG", x)
    print(f"self-test: {len(checks) - len(ng)}/{len(checks)}")
    return 1 if ng else 0


def read_map(path):
    alias, rows = {}, []
    for no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        cols = [c.strip() for c in line.split("\t")]
        if len(cols) < 2 or not cols[1]:
            sys.exit(f"{path}:{no} 「場所<TAB>単位」の形になっていません")
        if cols[1].startswith("="):
            alias[cols[0]] = cols[1][1:]
            continue
        place = next((v + cols[0][len(k):] for k, v in alias.items() if cols[0].startswith(k)), cols[0])
        rows.append((no, place, re.sub(r"\s*[+＋]\s*", "+", cols[1])))
    return rows


def assign(root, rows):
    """{単位: {"back": 行数, "front": 行数}}、行ごとの行数、誤り"""
    cache, taken, errors, per_row = {}, collections.defaultdict(set), [], []
    n = collections.defaultdict(collections.Counter)

    def load(rel):
        if rel not in cache:
            raw = (root / rel).read_bytes()
            try:
                text = raw.decode("utf-8-sig")
            except UnicodeDecodeError:
                text = raw.decode("cp932", errors="replace")
            text, kind = text.replace("\r\n", "\n"), KIND[pathlib.Path(rel).suffix.lower()]
            cache[rel] = (text, kind, effective(text, kind))
        return cache[rel]

    listing = {}
    for no, place, unit in rows:
        m = re.fullmatch(r"(.+?)(?:#([\w,]+)|:(\d+-\d+(?:,\d+-\d+)*))?", place)
        path, methods, ranges = m.groups()
        base = re.split(r"[*?]", path)[0].rsplit("/", 1)[0] if re.search(r"[*?]", path) else None
        if base is None:
            files = [path] if (root / path).is_file() else []
        else:
            if base not in listing:
                listing[base] = sorted(p.relative_to(root).as_posix() for p in (root / base).rglob("*") if p.is_file())
            files = [f for f in listing[base] if fnmatch.fnmatchcase(f, path) and pathlib.Path(f).suffix.lower() in KIND]
        if not files:
            errors.append(f"{no}行目: 一致するファイルがありません: {place}")
            continue
        got = 0
        for f in files:
            if pathlib.Path(f).suffix.lower() not in KIND:
                errors.append(f"{no}行目: 数え方を知らない拡張子です: {f}")
                continue
            text, kind, lines = load(f)
            want = set(lines)
            if methods:
                if kind not in BRACED:
                    errors.append(f"{no}行目: この種類のファイルは # を使えません。行の範囲で書いてください: {place}")
                    continue
                want = set()
                for name in methods.split(","):
                    hit = method_lines(text, kind, name)
                    if not hit:
                        errors.append(f"{no}行目: メソッド {name} がありません: {f}")
                    want |= hit
            elif ranges:
                want, last = set(), text.count("\n") + 1
                for r in ranges.split(","):
                    a, b = map(int, r.split("-"))
                    if a > b or b > last:
                        errors.append(f"{no}行目: 範囲 {r} がファイル（{last}行）に合いません: {f}")
                    want |= set(range(a, b + 1))
            mine = (want & lines) - taken[f]
            taken[f] |= mine
            got += len(mine)
            n[unit]["front" if kind in FRONT else "back"] += len(mine)
        if not got:
            errors.append(f"{no}行目: 数えた行がありません（先の行が全部を取ったか、有効行が無い）: {place}")
        per_row.append((no, got, unit, place))
    return n, per_row, errors


def list_tests(root, test_dir, env):
    r = subprocess.run(["npx", "playwright", "test", "--list", "--reporter=json"], cwd=root / test_dir,
                       env={**os.environ, **env}, capture_output=True, text=True)
    try:
        suites = json.loads(r.stdout[r.stdout.index("{"):])["suites"]
    except ValueError:
        sys.exit(f"テストの一覧を読めません（{test_dir}）\n{(r.stderr or r.stdout)[-800:]}")

    def walk(items):
        for s in items:
            yield from s.get("specs", [])
            yield from walk(s.get("suites", []))

    count = collections.Counter()
    for s in walk(suites):
        m = re.match(r"[A-Z]+-\d+", pathlib.Path(s["file"]).name)
        count[m.group() if m else ""] += 1
    return count


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=pathlib.Path, default=pathlib.Path("."))
    ap.add_argument("--map", default="docs/単位と現行コードの対応.tsv")
    ap.add_argument("--test-dir", default="tests")
    ap.add_argument("--test-env", action="append", default=[], metavar="名前=値")
    ap.add_argument("--out", type=pathlib.Path)
    ap.add_argument("--lines", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    root = a.root.resolve()
    n, per_row, errors = assign(root, read_map(root / a.map))
    if a.lines:
        for no, got, unit, place in per_row:
            print(f"{no}\t{got}\t{unit}\t{place}")
    tests = list_tests(root, a.test_dir, dict(x.split("=", 1) for x in a.test_env))
    names = {}
    f = root / "docs/仕様単位一覧.md"
    if f.is_file():
        for m in re.finditer(r"^\|\s*([A-Z]+-\d+)\s*\|([^|\n]*)\|([^|\n]*)\|", f.read_text(encoding="utf-8"), re.M):
            names.setdefault(m.group(1), (m.group(3) if m.group(2).strip() in ("画面", "バッチ", "帳票", "外部連携") else m.group(2)).strip())
    is_unit = lambda k: bool(re.fullmatch(r"[A-Z]+-\d+(?:\+[A-Z]+-\d+)*", k))
    units, shared = sorted(k for k in n if is_unit(k)), sorted(k for k in n if not is_unit(k))
    mapped = {i for k in units for i in k.split("+")}
    errors += [f"対応表に無い単位のE2Eがあります: {k} {c}件" for k, c in sorted(tests.items()) if k and k not in mapped]
    no_test = [k for k in units if not sum(tests[i] for i in k.split("+"))]
    size = lambda c: c["back"] + c["front"]
    density = lambda t, c: f"{t * 1000 / c:,.1f}" if c else "—"
    out = ["| 仕様単位 | サーバー（L） | 画面（L） | **コード量の計（L）** | E2E（件） | **試験密度（件/kL）** |", "|---|--:|--:|--:|--:|--:|"]
    total, all_tests = collections.Counter(), 0
    for k in units:
        if k in no_test:
            continue
        t = sum(tests[i] for i in k.split("+"))
        total.update(n[k])
        all_tests += t
        label = "＋".join(f"{i} {names.get(i, '')}".strip() for i in k.split("+"))
        out.append(f"| {label} | {n[k]['back']:,} | {n[k]['front']:,} | {size(n[k]):,} | {t:,} | {density(t, size(n[k]))} |")
    out.append(f"| **単位の計** | {total['back']:,} | {total['front']:,} | {size(total):,} | {all_tests:,} | {density(all_tests, size(total))} |")
    if shared:
        both = collections.Counter(total)
        out += ["", "**上の単位が使う共通のコード**（対応表に書いたもの。どの単位のコード量にも入れていない）", "",
                "| 共通のコード | サーバー（L） | 画面（L） | コード量の計（L） |", "|---|--:|--:|--:|"]
        for k in shared:
            both.update(n[k])
            out.append(f"| {k} | {n[k]['back']:,} | {n[k]['front']:,} | {size(n[k]):,} |")
        out += ["", f"この共通のコードも含めると{size(both):,} Lで、試験密度は{density(all_tests, size(both))}件/kL。"]
    out += ["", "**読み方**", "",
            "- コード量は、現行のコードの有効行（空白行とコメントだけの行を除く）。",
            "- E2Eは、値ごとに展開したテストを1件ずつ数えた件数。合格した件数ではない。",
            "- 試験密度は、E2Eの件数 ÷ コード量（1,000行あたり）。<br>",
            "  コードが少ない単位と、処理の多くが共通のコードにある単位では、大きく出る。",
            "- 密度が低い単位は、テストが薄いかを見直す手掛かりにする。目標値にはしない。",
            "- 言語や構成の違うシステムの密度とは、そのまま比べられない。",
            f"- コードの割り当ては`{a.map}`にある。"]
    if tests[""]:
        out.append(f"- 疎通テストなど、単位に属さないテストは{tests['']}件（上の表に含めない）。")
    if no_test:
        out.append("- テストの無い単位（上の表に含めない）: " + "、".join(f"{k} {size(n[k]):,} L" for k in no_test))
    text = "\n".join(out) + "\n"
    if a.out and not errors:
        (root / a.out).write_text("# 単位ごとの規模と試験密度\n\n`scripts/metrics/legacy_code_and_tests.py`で作る。手で直さない。\n\n" + text, encoding="utf-8")
    print(text)
    for x in errors:
        print("誤り:", x, file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
