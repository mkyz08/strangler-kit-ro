#!/usr/bin/env python3
"""docs/メッセージ一覧.md の機械抽出部分を生成する。メッセージの定義元の形に合わせてモードを選ぶ。

使い方:
  # 言語ファイル（Dolibarr型の <langs>/<言語>/<ファイル>.lang）
  python3 -I scripts/spec/gen_messages.py lang <htdocs/langs> [表示言語（既定: ja_JP）] [原文の言語（既定: en_US）] > 出力
  （互換のため、最初の引数がディレクトリなら lang モードとして扱う）

  # DBの初期データ（SQLのINSERT文）に文言のテーブルがある場合（例: Kartrisの tblKartrisLanguageStrings）
  python3 -I scripts/spec/gen_messages.py sql <初期データ.sql> --table tblKartrisLanguageStrings --key LS_Name --value LS_Value \
      [--group LS_ClassName] [--col LS_FrontBack] [--col LS_VirtualPath] [--where LS_LangID=1] [--include キー1,キー2] [--all] > 出力
  （--col は任意の列を出力に足す。同じキー名が側・仮想パスで複数あるときに区別する。--include は判定から漏れたキーを足す。
   同じキー名で文言が違う定義が複数ある（例: Kartrisの管理側`b`と公開側`f`の同名キー）ときは、キーの欄に「⚠同名キー（文言が違う）」の印を付け、
   表の後ろに「同名キー（文言が違う）」の一覧を出す。仕様書でキーを引くときは、どの側・どの仮想パスの定義かを必ず確かめる）

  # .NETのリソースファイル（.resx。<data name><value>）
  python3 -I scripts/spec/gen_messages.py resx <ディレクトリ> [--all] > 出力

  # コードに直書きされた文言の候補（VB.NET・C#・WebForms・JavaScript・PHP・Smarty）
  python3 -I scripts/spec/gen_messages.py literals <ソースのディレクトリ>… [--ext .php,.tpl] [--exclude <パスの一部>]… > 出力
  （PHP・Smartyは決まった呼び方が無いので、日本語を含む文字列・タグの外の文のうち、文末の形〈ません・ました・ください・ですか・※等〉か
   エラーの変数〈arrErr・tpl_error・alert・confirm等〉の行にあるものを出す。過検出と漏れの両方がある）

  # 作った一覧（メッセージ一覧・コード値一覧）の文言を、出典の行と機械的に照合する
  python3 -I scripts/spec/gen_messages.py check <一覧.md> --root <ソースのルート>
  （文言・表示名の列と、定義箇所・出典の列を使う。照合できない行を「食い違い」「出典が読めない」に分けて出す。食い違いか、読めない出典が
   あれば終了コード1。埋め込み〈{…}・%s等〉・タグ・句点・かぎ括弧で文言を分け、いちばん長い部分が出典の行の前後3行にあるかを見る。
   文言の代わりに説明を書いた行〈「北海道〜沖縄県」等〉も食い違いに出るので、残った行は人が見て、理由があればよい。
   言い換え・行のずれを見つけるためのもので、表示される条件の正しさは確かめない）

対象: 既定ではメッセージ系のキー（キー名の語で判定。FormLabel_・PageTitle_等の接頭辞は除き、語が複合語の後ろにあって値が
3語未満の見出しのもの（例: DateCreated「Date Created」）も除く）だけを出す。--all で全キーを出す。判定には過検出と漏れの両方が
あるので、共通部品・単位の仕様書に出てくるキーと突き合わせ、漏れは --include で足す。
種類（エラー・警告・確認・完了・情報）はキー名・文言から推定した**仮の分類**で、文言を読んで必ず見直す。
literals モードは、言語文字列の参照（<%$ Resources … %>）の行と <%-- --%> の内側を除き、Response.Write のHTMLの断片はタグの外の
文言だけを出し、CSSらしいものを除く。結果は候補なので、
仕様化の中で確かめて `MSG-<単位ID>-<2桁>` を振る。文字コードはBOM（UTF-8・UTF-16）を見て判定し、無ければUTF-8、
読めなければWindows-1252として読む。"""
import os
import re
import sys

PAT = re.compile(r"(^|_)(Error|Warning|Confirm|Are|Record|No[A-Z])|"
                 r"(Success|Successful|Deleted|Saved|Created|Modified|Validated|Updated|Failed|Failure|NotFound|Required|"
                 r"Forbidden|Exists|Denied|Invalid|Incorrect|Expired|MustMatch|NotAllowed|NotPermitted|"
                 r"Bad[A-Z]|Blank|Doesnt|DoesNot|NotYet|Expended|Sent|Wrong|Unable|Cannot|Cant[A-Z]|Please)")
# 既定で除くキーの接頭辞（見出し・項目名・ボタン名。メッセージでない）
EXCLUDE_PREFIX = ("FormLabel_", "PageTitle_", "BackMenu_", "ImageLabel_", "FormButton_", "SubHeading_", "SubTitle_")


def is_message(k, v, include=()):
    """メッセージ系のキーか。キー名の語で判定し、値が短い見出し（3語未満で文末の記号が無い）は除く。"""
    if k in include: return True
    if k.startswith(EXCLUDE_PREFIX): return False
    if not PAT.search(k): return False
    s = (v or "").strip()
    seg = k.split("_", 1)[-1]
    # 語がキーの先頭（Invalid…・No…・Error_…）にあれば短い文言でもメッセージとみなす。語が複合語の後ろ（DateCreated等）で、
    # 値が短い見出しならメッセージでない
    if k.startswith(("Error", "Err_")) or (PAT.match(seg) and not re.match(r"(Sent|Exists|Required)", seg)): return True
    if s and len(s.split()) < 3 and not re.search(r"[.!?。！？]$", s) and "[" not in s and "<" not in s:
        return False  # 例: DateCreated「Date Created」、ErrorLogs「Error Logs」
    return True
esc = lambda s: s.replace("|", "\\|").replace("\r", " ").replace("\n", " ")


def kind(k, text=""):
    s = k.split("_", 1)[-1] if "_" in k else k
    if re.match(r"^No[A-Z]", s): return "情報"
    if re.search(r"Error|Failed|Failure|NotFound|Forbidden|Denied|Invalid|Incorrect|Expired|NotAllowed|NotPermitted|AlreadyExists|MustMatch|Required", k): return "エラー"
    if re.search(r"Warning", k): return "警告"
    if re.search(r"Bad[A-Z]|Blank|Doesnt|DoesNot|NotYet|Expended|Wrong|Unable|Cannot|Cant[A-Z]", k): return "エラー"
    if text.strip().endswith("?"): return "確認"
    if re.search(r"(^|_)(Confirm|Are)", k) and not re.search(r"Sent|Success", k): return "確認"
    if re.search(r"(?i)\b(error|failed|invalid|not allowed|cannot|can't|unable)\b", text): return "エラー"
    if re.search(r"Success|Deleted|Saved|Created|Modified|Validated|Updated", k): return "完了"
    return "情報"


def read_text(path):
    b = open(path, "rb").read()
    if b.startswith(b"\xef\xbb\xbf"): return b[3:].decode("utf-8")
    if b.startswith((b"\xff\xfe", b"\xfe\xff")): return b.decode("utf-16")
    try: return b.decode("utf-8")
    except UnicodeDecodeError: return b.decode("cp1252")


# ---- lang（Dolibarr型） ----
def mode_lang(args):
    LANGS = args[0]
    MAIN = args[1] if len(args) > 1 else "ja_JP"
    SRC = args[2] if len(args) > 2 else "en_US"
    FILES = ["main","errors","companies","products","propal","orders","bills","banks","suppliers","sendings","compta","other","admin","users"]
    def load(lang, f):
        d = {}
        p = os.path.join(LANGS, lang, f + ".lang")
        if not os.path.exists(p): return d
        for i, line in enumerate(open(p, encoding="utf-8"), 1):
            m = re.match(r"^([A-Za-z][A-Za-z0-9_.\-]*)\s*=(.*)$", line.rstrip("\n"))
            if m: d.setdefault(m.group(1), (m.group(2).strip(), i))
        return d
    rows = 0
    for f in FILES:
        src, main = load(SRC, f), load(MAIN, f)
        keys = [k for k in src if PAT.search(k)]
        print(f"\n### `{f}.lang`（{len(keys)}件）\n")
        print(f"| メッセージID（翻訳キー） | 種類 | 文言（{MAIN}。画面の表示） | 原文（{SRC}） | 埋め込み文字 | 表示される条件 | 使用単位 | 定義箇所 |")
        print("|---|---|---|---|---|---|---|---|")
        for k in keys:
            t, ln = src[k]
            j, jl = main.get(k, ("（未翻訳。原文で表示）", None))
            ph = " ".join(sorted(set(re.findall(r"%[0-9]*\$?[sd]", t)))) or ""
            where = f"`langs/{MAIN}/{f}.lang:{jl}`" if jl else f"`langs/{SRC}/{f}.lang:{ln}`"
            print(f"| `{k}` | {kind(k, t)} | {esc(j)} | {esc(t)} | {ph} | | | {where} |")
            rows += 1
    print(f"\n<!-- generated rows: {rows} -->")


# ---- sql（INSERT文） ----
def parse_values(s):
    """VALUES (...) の中身を値の配列にする。N'..'・'..'（''はエスケープ）・NULL・数値・CAST(...)を扱う。"""
    vals, i, n = [], 0, len(s)
    while i < n:
        while i < n and s[i] in " \t,": i += 1
        if i >= n: break
        if s[i] in "Nn" and i + 1 < n and s[i + 1] == "'": i += 1
        if s[i] == "'":
            i += 1; buf = []
            while i < n:
                if s[i] == "'" and i + 1 < n and s[i + 1] == "'": buf.append("'"); i += 2; continue
                if s[i] == "'": i += 1; break
                buf.append(s[i]); i += 1
            vals.append("".join(buf))
        else:
            depth, j = 0, i
            while j < n and not (s[j] == "," and depth == 0):
                depth += s[j] == "("; depth -= s[j] == ")"; j += 1
            v = s[i:j].strip()
            vals.append(None if v.upper() == "NULL" else v)
            i = j
    return vals


def mode_sql(args):
    path = args[0]
    opt = {"--table": None, "--key": None, "--value": None, "--group": None}
    where, cols_extra, include, show_all, i = [], [], set(), False, 1
    while i < len(args):
        a = args[i]
        if a == "--all": show_all = True; i += 1; continue
        if a == "--where": where.append(args[i + 1].split("=", 1)); i += 2; continue
        if a == "--col": cols_extra.append(args[i + 1]); i += 2; continue
        if a == "--include": include.update(x.strip() for x in args[i + 1].split(",") if x.strip()); i += 2; continue
        if a not in opt: raise SystemExit(f"不明なオプション: {a}")
        opt[a] = args[i + 1]; i += 2
    if not (opt["--table"] and opt["--key"] and opt["--value"]):
        raise SystemExit("sql モードには --table・--key・--value が必要です")
    head = re.compile(r"INSERT\s+(?:INTO\s+)?(?:\[?\w+\]?\.)?\[?" + re.escape(opt["--table"]) + r"\]?\s*\(([^)]*)\)\s*VALUES\s*\(", re.I)
    text = read_text(path)
    rows = []
    for m in head.finditer(text):
        # 値の並びの終わり（文字列の外の対応する「)」）まで読む。値に改行を含むINSERTにも対応する
        i, depth, q = m.end(), 1, False
        while i < len(text) and depth:
            c = text[i]
            if q:
                if c == "'" and text[i + 1:i + 2] == "'": i += 1
                elif c == "'": q = False
            elif c == "'": q = True
            elif c == "(": depth += 1
            elif c == ")": depth -= 1
            i += 1
        ln = text.count("\n", 0, m.start()) + 1
        cols = [c.strip(" []") for c in m.group(1).split(",")]
        rec = dict(zip(cols, parse_values(text[m.end():i - 1])))
        if any(str(rec.get(c)) != v for c, v in where): continue
        k, v = rec.get(opt["--key"]) or "", rec.get(opt["--value"])
        if not show_all and not is_message(k, v, include): continue
        g = rec.get(opt["--group"]) if opt["--group"] else None
        rows.append((g or "", k, v, ln, [rec.get(c) or "" for c in cols_extra]))
    base = os.path.basename(path)
    cond = "・".join(f"{c}={v}" for c, v in where) or "条件なし"
    print(f"\n### `{opt['--table']}`（{base}。{cond}。{len(rows)}件{'' if show_all else '。メッセージ系のキーのみ'}）\n")
    extra_h = "".join(f" {c} |" for c in cols_extra)
    print(f"| メッセージID（キー） | 種類（仮） | 文言 | 埋め込み文字 | グループ |{extra_h} 表示される条件 | 使用単位 | 定義箇所 |")
    print("|" + "---|" * (8 + len(cols_extra)))
    # 同じキーで文言が違う定義（キー単位。グループ・--col の値が違っても、同じキー名なら比べる）
    by_key = {}
    for r in rows: by_key.setdefault(r[1], []).append(r)
    dup = {k: rs for k, rs in by_key.items() if len({(x[2] or "") for x in rs}) > 1}
    for g, k, v, ln, ex in sorted(rows, key=lambda r: (r[0], r[1], r[4])):
        t = "（空。NULL）" if v is None else v
        ph = " ".join(sorted(set(re.findall(r"\[[A-Za-z_]+\]|\{[0-9]+\}|%[0-9]*\$?[sd]|<[a-z_]+>", v or "")))) or ""
        exs = "".join(f" {esc(x)} |" for x in ex)
        mark = " ⚠同名キー（文言が違う）" if k in dup else ""
        print(f"| `{k}`{mark} | {kind(k, v or '')} | {esc(t)} | {ph} | {esc(g)} |{exs} | | `{base}:{ln}` |")
    if dup:
        print(f"\n#### 同名キー（文言が違う）: {len(dup)}件\n")
        print("同じキー名で文言が違う定義。キーだけで文言を引くと取り違える。どの定義かは" + (("・".join(cols_extra) + "と") if cols_extra else "") + "定義箇所で区別する。\n")
        print("| キー |" + "".join(f" {c} |" for c in cols_extra) + " 文言 | 定義箇所 |")
        print("|---|" + "---|" * len(cols_extra) + "---|---|")
        for k in sorted(dup):
            for g, _, v, ln, ex in sorted(dup[k], key=lambda r: r[4]):
                print(f"| `{k}` |" + "".join(f" {esc(x)} |" for x in ex) + f" {esc('（空。NULL）' if v is None else v)} | `{base}:{ln}` |")
    print(f"\n<!-- generated rows: {len(rows)} -->")


# ---- resx ----
def mode_resx(args):
    root, show_all = args[0], "--all" in args
    pat = re.compile(r'<data\s+name="([^"]+)"[^>]*>\s*<value>(.*?)</value>', re.S)
    rows = 0
    for d, _, fs in sorted(os.walk(root)):
        for f in sorted(fs):
            if not f.lower().endswith(".resx"): continue
            p = os.path.join(d, f); t = read_text(p)
            items = [(m.group(1), m.group(2), t.count("\n", 0, m.start()) + 1) for m in pat.finditer(t)]
            items = [x for x in items if show_all or is_message(x[0], x[1])]
            if not items: continue
            print(f"\n### `{os.path.relpath(p, root)}`（{len(items)}件）\n")
            print("| メッセージID（キー） | 種類 | 文言 | 表示される条件 | 使用単位 | 定義箇所 |")
            print("|---|---|---|---|---|---|")
            for k, v, ln in items:
                print(f"| `{k}` | {kind(k, v)} | {esc(v)} | | | `{os.path.relpath(p, root)}:{ln}` |"); rows += 1
    print(f"\n<!-- generated rows: {rows} -->")


# ---- literals（直書きの文言の候補） ----
LIT = [
    (r'\.(?:Text|ErrorMessage|ToolTip|HeaderText)\s*=\s*"([^"]{3,})"', "コントロールの表示"),
    (r'Response\.Write\s*\(\s*"([^"]{3,})"', "Response.Write"),
    (r'Throw\s+New\s+\w*Exception\s*\(\s*"([^"]{3,})"', "例外"),
    (r'throw\s+new\s+\w*Exception\s*\(\s*"([^"]{3,})"', "例外"),
    (r'(?:MsgBox|alert)\s*\(\s*[\'"]([^\'"]{3,})[\'"]', "ダイアログ"),
    (r'LogError\s*\(\s*"([^"]{3,})"', "ログ"),
    (r'ErrorMessage\s*=\s*"([^"]{3,})"', "検証の文言（.aspx・.ascx）"),
]
LIT = [(re.compile(p), w) for p, w in LIT]

JA = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff]")
JA_MSG = re.compile(r"※|(?:ません|ました|ます|ですか|ますか|ください|下さい|でしょうか|です|エラー|失敗)(?:[。．.!！?？]|\\n|$)")
PHP_ERR = re.compile(r"arrErr|tpl_error|tpl_message|tpl_info|err_?msg|alert\s*\(|confirm\s*\(|Exception\s*\(|DispError|DispException|DispSiteError", re.I)
QUOTED = re.compile(r"'((?:[^'\\]|\\.)*)'|\"((?:[^\"\\]|\\.)*)\"")


def strip_block_comments(text, pairs):
    """コメントの中を空白にする（行の数は変えない）。"""
    for a, b in pairs:
        text = re.sub(re.escape(a) + r".*?" + re.escape(b), lambda m: re.sub(r"[^\n]", " ", m.group(0)), text, flags=re.S)
    return text


def php_literals(text, is_tpl):
    """PHP・Smartyの行から（行番号, 文言, 出力の仕方）を出す。"""
    text = strip_block_comments(text, [("{*", "*}"), ("<!--", "-->")] if is_tpl else [("/*", "*/")])
    for ln, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if not JA.search(s) or s.startswith(("//", "#")): continue
        if not is_tpl: line = re.sub(r"(^|[\s;{}])//.*$", r"\1", line)
        err, done = bool(PHP_ERR.search(line)), set()
        for m in QUOTED.finditer(line):
            t = re.sub(r"<[^>]*>", " ", m.group(1) if m.group(1) is not None else m.group(2)).strip()
            if JA.search(t) and (err or JA_MSG.search(t)) and t not in done:
                done.add(t); yield ln, t, "エラー・ダイアログの行の文字列" if err else "文字列"
        if is_tpl:
            for t in re.split(r"<[^>]*>|<!--\{.*?\}-->", re.sub(r"\{[^{}]*\}", "{…}", line)):
                t = t.strip()
                if JA_MSG.search(t) and JA.search(t) and not any(t in d or d in t for d in done):
                    done.add(t); yield ln, t, "テンプレートの文"


def mode_literals(args):
    roots, ext, excl, i = [], None, [], 0
    while i < len(args):
        if args[i] == "--ext": ext = tuple(x.strip().lower() for x in args[i + 1].split(",")); i += 2
        elif args[i] == "--exclude": excl.append(args[i + 1]); i += 2
        elif args[i].startswith("--"): raise SystemExit(f"不明なオプション: {args[i]}")
        else: roots.append(args[i]); i += 1
    if not roots: raise SystemExit("literals モードにはソースのディレクトリが必要です")
    for r in roots:
        if not os.path.isdir(r): raise SystemExit(f"ディレクトリが無い: {r}")
    base = roots[0] if len(roots) == 1 else os.path.commonpath([os.path.abspath(r) for r in roots])
    rows = 0
    print("\n### コードに直書きされた文言の候補\n")
    print("| 仮ID | 種類 | 文言 | 出力の仕方 | 表示される条件 | 使用単位 | 定義箇所 |")
    print("|---|---|---|---|---|---|---|")
    for d, dirs, fs in (x for r in roots for x in sorted(os.walk(r))):
        # .NETのビルドの出力（bin・obj・packages）は除く。PHPのソースだけのときは、同じ名前の普通のフォルダがあるので除かない
        skip = ("node_modules", ".git", "graphify-out", "vendor") + (() if ext and not set(ext) & {".vb", ".cs"} else ("bin", "obj", "packages"))
        dirs[:] = [x for x in dirs if x.lower() not in skip]
        for f in sorted(fs):
            if not f.lower().endswith(ext or (".vb", ".cs", ".aspx", ".ascx", ".master", ".asax", ".ashx", ".js", ".php", ".tpl")): continue
            if f.lower().endswith((".min.js", ".designer.vb", ".designer.cs")): continue
            p = os.path.join(d, f)
            if any(x in p.replace(os.sep, "/") for x in excl): continue
            rel = os.path.relpath(p, base)
            if f.lower().endswith((".php", ".tpl", ".inc")):
                for ln, t, how in php_literals(read_text(p), f.lower().endswith(".tpl")):
                    print(f"| （MSG-<単位ID>-NN） | {kind('', t)} | {esc(t)} | {how} | | | `{rel}:{ln}` |"); rows += 1
                continue
            in_comment = False
            for ln, line in enumerate(read_text(p).splitlines(), 1):
                # <%-- --%>（サーバー側のコメント）の内側は使われない
                if in_comment:
                    if "--%>" in line: in_comment = False; line = line.split("--%>", 1)[1]
                    else: continue
                line = re.sub(r"<%--.*?--%>", "", line)
                if "<%--" in line: in_comment = True; line = line.split("<%--", 1)[0]
                s = line.strip()
                if s.startswith(("'", "//", "*")): continue
                if "<%$" in line and "Resources" in line: continue  # 言語文字列の参照（文言は定義元の側に載る）
                for rx, how in LIT:
                    for m in rx.finditer(line):
                        t = m.group(1)
                        if how == "Response.Write":
                            t = re.sub(r"<[^>]*>?", " ", t).strip()  # HTMLの断片はタグの外の文言だけ
                        if re.search(r"[{};]\s*$|^[.#]?[\w-]+\s*\{|:\s*[\w#-]+;", t): continue  # CSS
                        if not re.search(r"[A-Za-z\u3040-\u30ff\u4e00-\u9fff]{2,}\s", t + " "): continue
                        print(f"| （MSG-<単位ID>-NN） | {kind('', t)} | {esc(t)} | {how} | | | `{rel}:{ln}` |")
                        rows += 1
    print(f"\n<!-- generated rows: {rows} -->")


# ---- check（一覧の文言と出典の行の照合） ----
def md_cells(line):
    s = line.strip()
    s = s[1:] if s.startswith("|") else s
    s = s[:-1] if s.endswith("|") and not s.endswith("\\|") else s
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", s)]


def squash(s):
    """比べるために、空白・引用符・エスケープ・HTMLのタグと記号・文字列の連結の書き方の違いを消す。"""
    for a, b in (("&amp;", "&"), ("&lt;", "<"), ("&gt;", ">"), ("&nbsp;", " "), ("&quot;", '"')): s = s.replace(a, b)
    s = re.sub(r"['\"]\s*\.\s*(?:PHP_EOL\s*\.\s*)?['\"]", "", s.replace("\\n", ""))  # PHPの文字列の連結
    s = re.sub(r"</?[A-Za-z][^<>]*>", "", re.sub(r"<!--\{.*?\}-->", "", s))  # 文の途中のタグ・テンプレートの命令
    return re.sub(r"[\s`\\'\"]", "", s)


def mode_check(args):
    if len(args) != 3 or args[1] != "--root": raise SystemExit("使い方: gen_messages.py check <一覧.md> --root <ソースのルート>")
    md, root = args[0], args[2]
    files = []
    for d, dirs, fs in os.walk(root):
        dirs[:] = [x for x in dirs if x not in (".git", "node_modules", "graphify-out")]
        files += [os.path.relpath(os.path.join(d, f), root).replace(os.sep, "/") for f in fs]
    exact, cache = set(files), {}
    by_name = {}
    for f in files: by_name.setdefault(f.rsplit("/", 1)[-1], []).append(f)

    def find(path):
        path = path.lstrip("./")
        if path in exact: return [path]
        hit = [f for f in by_name.get(path.rsplit("/", 1)[-1], []) if f.endswith("/" + path)]
        if hit: return hit
        parts = path.split("/")  # 先頭にルートのフォルダ名が付いている書き方
        return next((["/".join(parts[i:])] for i in range(1, len(parts)) if "/".join(parts[i:]) in exact), [])

    def src(f):
        if f not in cache: cache[f] = read_text(os.path.join(root, f)).splitlines()
        return cache[f]

    head, ok, skipped, bad, unread = None, 0, 0, [], []
    lines = open(md, encoding="utf-8").read().splitlines()
    for no, line in enumerate(lines, 1):
        if not line.startswith("|"): head = None; continue
        c = md_cells(line)
        if head is None:
            names = [re.split(r"[（(]", x)[0].strip() for x in c]
            tx = next((i for i, x in enumerate(names) if x in ("文言", "表示名")), None)
            sx = next((i for i, x in enumerate(names) if x in ("定義箇所", "出典")), None)
            head = (tx, sx, len(c)); continue
        if re.fullmatch(r"\|[-| :]+\|", line.strip()) or None in head[:2]: continue
        if len(c) != head[2]: unread.append((no, "列の数が見出しと違う")); continue
        text, where = c[head[0]], c[head[1]]
        text = text.replace("&lt;", "<").replace("&gt;", ">")
        parts = re.split(r"<[^>]*>|[「」。]|\{[^{}]*\}|\[[A-Za-z_]+\]|%[0-9]*\$?[sd]|\\n|…|（[^（）]*）", text)
        frag = max((squash(p) for p in parts), key=len, default="")
        locs = re.findall(r"([\w./@+-]+\.\w+)`?:(\d+)(?:-(\d+))?((?:[、,・]\s*\d+(?:-\d+)?(?![\w./]))*)", where)
        if len(frag) < 2 or not locs: skipped += 1; continue
        found, readable = False, False
        for path, a, b, more in locs:
            spans = [(int(a), int(b or a))] + [(int(x), int(y or x)) for x, y in re.findall(r"(\d+)(?:-(\d+))?", more)]
            for f in find(path):
                L = src(f)
                for s, e in spans:
                    if s > len(L): continue
                    readable = True
                    found = found or frag in squash("".join(L[max(0, s - 4):e + 3]))
        if found: ok += 1
        elif readable: bad.append((no, f"「{text[:50]}」が {where[:90]} に無い"))
        else: unread.append((no, f"{where[:110]}（ファイルが無いか、行が範囲の外）"))
    print(f"{md}: 一致 {ok}行、食い違い {len(bad)}行、出典が読めない {len(unread)}行、対象外（文言か出典が無い） {skipped}行")
    for title, xs in (("食い違い", bad), ("出典が読めない", unread)):
        for no, t in xs: print(f"  {title} {no}行目: {t}")
    if ok + len(bad) + len(unread) == 0:
        print("  照合できる行が1つも無い（表の見出しに「文言」か「表示名」と、「定義箇所」か「出典」が要る）")
    sys.exit(1 if bad or unread or not ok else 0)


def main():
    a = sys.argv[1:]
    if not a: raise SystemExit(__doc__)
    modes = {"lang": mode_lang, "sql": mode_sql, "resx": mode_resx, "literals": mode_literals, "check": mode_check}
    if a[0] in modes: return modes[a[0]](a[1:])
    if os.path.isdir(a[0]): return mode_lang(a)
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
