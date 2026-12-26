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

  # JSONの言語ファイル（SPA・Node.js。react-intl・i18next・vue-i18n 等。入れ子のキーは「.」でつなぐ）
  python3 -I scripts/spec/gen_messages.py json <言語ファイル.json> --src <ソース> [--src <ソース>]… [--all] > 出力
  （キーの名前ではなく、ソースでの使われ方〈通知・確認・入力チェック・空の表示〉で種類を仮に決める。使われ方が分からないキーは、文の形のものだけ
   「要確認」で出す〈--all で全部〉。後ろに、定義の無いキー〈画面にキーがそのまま出る・空になる〉、重複したキー〈後の定義だけが効く〉、キーを変数で渡す箇所の数を出す。
   検証のライブラリの既定の文言・サーバーのエラーの文言は含まないので、別に調べる）

  # コードに直書きされた文言の候補（VB.NET・C#・WebForms・JavaScript・PHP・Smarty）
  python3 -I scripts/spec/gen_messages.py literals <ソースのディレクトリ>… [--ext .php,.tpl] [--exclude <パスの一部>]… > 出力
  （PHP・Smartyは決まった呼び方が無いので、日本語を含む文字列・タグの外の文のうち、文末の形〈ません・ました・ください・ですか・※等〉か
   エラーの変数〈arrErr・tpl_error・alert・confirm等〉の行にあるものを出す。過検出と漏れの両方がある）

  # Javaに直書きされた文言（Spring MVC・Bean Validation）と、Thymeleaf・JSPのテンプレートの確認の文言
  python3 -I scripts/spec/gen_messages.py java <ソースのディレクトリ>… [--exclude <パスの一部>]… > 出力
  （例外・画面へ渡す文言〈addFlashAttribute等〉・入力チェック〈message=・rejectValue〉・応答のMap・confirmを出す。同じ文言は1行にまとめ、
   定義箇所を全部並べる。文字列でない部分は{…}、定数は同じファイルの定義から引く。`e.getMessage()`のように文言が無いものは数だけ出す。
   例外の文言は画面に出るとは限らない〈例外処理の部品で決まる〉ので、出方は人が確かめる。テンプレートの本文に書かれたエラーの文は出ない）

  # 作った一覧（メッセージ一覧・コード値一覧）の文言を、出典の行と機械的に照合する
  python3 -I scripts/spec/gen_messages.py check <一覧.md> --root <ソースのルート>
  （出典を略記で書いた文書は、--abbrev J/=src/main/java/com/example/ のように略記の先頭と本当のパスを渡す。何度でも書ける。
   文言・表示名の列と、定義箇所・出典の列を使う。照合できない行を「食い違い」「出典が読めない」に分けて出す。食い違いか、読めない出典が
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
import json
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


# ---- json（SPA・Node.jsの言語ファイル） ----
JCALL = (r"(?:\bintl\s*\.\s*(?:get|getHTML|formatMessage|formatHTMLMessage)|\bformatMessage|\bi18n(?:ext)?\s*\.\s*(?:t|translate)|\$t|"
         r"(?<![\w.$])(?:t|translate))\s*\(\s*(?:\{\s*id\s*:\s*)?")
JTAG = r"<(?:T|FormattedMessage|FormattedHTMLMessage|Trans)\b[^<>]*?\b(?:id|i18nKey)\s*=\s*\{?\s*"
JKEY = re.compile(r"(?:" + JCALL + "|" + JTAG + r")(['\"`])((?:(?!\1)[^\n\\$])+)\1")
JDYN = re.compile(r"(?:" + JCALL + "|" + JTAG + r")(?=[A-Za-z_(]|`[^`]*\$\{)")
JTOAST = re.compile(r"\b(?:\w*[Tt]oast(?:er)?|\w*[Nn]otif(?:y|ication|ications)|message|snackbar)\s*(?:\.\s*(?:show|success|error|warning|warn|info|open|add))?\s*\(")
JCONFIRM = re.compile(r"<(?:Alert|Confirm\w*|\w*ConfirmDialog)\b|\bconfirm\s*\(")
JVALID = re.compile(r"(?:setErrors|setFieldError|createError|errors\.\w+\s*=|\.(?:required|min|max|matches|email|oneOf|test|refine)\s*\(|\.message\s*\()[^;]{0,120}$")


def json_lines(text):
    """JSONの文を読み、[(「.」でつないだキー, 値, 行番号)] を返す（重複したキーも全部残す）。"""
    out, i, n = [], 0, len(text)
    ws, dec = re.compile(r"\s*"), json.JSONDecoder()

    def walk(i, pre):
        i = ws.match(text, i + 1).end()
        while i < n and text[i] != "}":
            at = i
            k, i = dec.raw_decode(text, i)
            i = ws.match(text, i).end() + 1  # ":"
            i = ws.match(text, i).end()
            if text[i] == "{": i = walk(i, pre + k + ".")
            else:
                v, i = dec.raw_decode(text, i)
                out.append((pre + k, v if isinstance(v, str) else json.dumps(v, ensure_ascii=False), text.count("\n", 0, at) + 1))
            i = ws.match(text, i).end()
            if text[i] == ",": i = ws.match(text, i + 1).end()
        return i + 1
    json.loads(text)  # 書式の誤りはここで止める
    s = ws.match(text, 0).end()
    if text[s] != "{": raise SystemExit("言語ファイルの一番外側が { } でない")
    walk(s, "")
    return out


def span_end(t, i):
    """i の開き括弧に対応する閉じ括弧の位置（文字列の中の括弧は数えない）。"""
    d, q, j = 0, None, i
    while j < len(t):
        c = t[j]
        if q:
            if c == "\\": j += 1
            elif c == q: q = None
        elif c in "'\"`": q = c
        elif c in "({[": d += 1
        elif c in ")}]":
            d -= 1
            if d == 0: return j
        j += 1
    return min(len(t), i + 1500)


def mode_json(args):
    lang, srcs, show_all, i = None, [], False, 0
    while i < len(args):
        if args[i] == "--src" and i + 1 < len(args): srcs.append(args[i + 1]); i += 2
        elif args[i] == "--all": show_all = True; i += 1
        elif args[i].startswith("--") or lang: raise SystemExit(f"不明な指定: {args[i]}")
        else: lang = args[i]; i += 1
    if not lang or not srcs: raise SystemExit("json モードには言語ファイルと --src <ソース> が必要です")
    for r in srcs:
        if not os.path.isdir(r): raise SystemExit(f"ディレクトリが無い: {r}")
    base = os.path.commonpath([os.path.abspath(x) for x in srcs + [os.path.dirname(lang) or "."]])
    rel = lambda p: os.path.relpath(p, base).replace(os.sep, "/")
    items = json_lines(read_text(lang)); defs = {}
    for k, v, ln in items: defs.setdefault(k, []).append((v, ln))
    use, dyn, nfiles = {}, [], 0
    for r in srcs:
        for d, dirs, fs in os.walk(r):
            dirs[:] = sorted(x for x in dirs if x not in ("node_modules", ".git", "dist", "build", "__tests__", "graphify-out"))
            for f in sorted(fs):
                if not f.endswith((".ts", ".tsx", ".js", ".jsx", ".mjs", ".vue", ".svelte")) or re.search(r"\.(spec|test|stories|min|d)\.", f): continue
                p = os.path.join(d, f); t = read_text(p); nfiles += 1
                t = re.sub(r"/\*.*?\*/", lambda m: re.sub(r"[^\n]", " ", m[0]), t, flags=re.S)
                t = re.sub(r"(?m)^(\s*)//.*$", r"\1", t)
                spans = []
                for m in JTOAST.finditer(t):
                    e = span_end(t, m.end() - 1); b = t[m.start():e]
                    w = re.search(r"(?i)intent[.:\s'\"]*(success|danger|warning|primary|none)|\.\s*(success|error|warning|warn|info)\s*\(|(?:type|severity|variant|status)\s*:\s*['\"](success|error|danger|warning|info|destructive)", b)
                    spans.append((m.start(), e, "通知", next((x for x in w.groups() if x), "").lower() if w else ""))
                for m in JCONFIRM.finditer(t):
                    if m[0].startswith("<"):
                        x = re.compile(r"</" + re.escape(m[0][1:]) + r">").search(t, m.end()); e = x.start() if x else min(len(t), m.end() + 800)
                    else: e = span_end(t, m.end() - 1)
                    spans.append((m.start(), e, "確認", ""))
                name = os.path.basename(p)
                byfile = "入力チェック" if re.search(r"(?i)[.\-_]?schema\.|validat", name) else "空の表示" if re.search(r"(?i)empty(state|status)?", name) else ""
                for m in JKEY.finditer(t):
                    if re.compile(r"\s*\+").match(t, m.end()):  # '接頭辞.' + 変数
                        dyn.append(f"{rel(p)}:{t.count(chr(10), 0, m.start()) + 1}"); continue
                    pre = t[max(0, m.start() - 160):m.start()]
                    c = next(((s[2], s[3]) for s in spans if s[0] <= m.start() <= s[1]), None)
                    if not c:
                        if byfile == "入力チェック" and re.search(r"\.label\(\s*$", pre): c = ("", "")  # 項目名
                        elif JVALID.search(pre): c = ("入力チェック", "")
                        else: c = (byfile, "")
                    use.setdefault(m[2], []).append((c, f"{rel(p)}:{t.count(chr(10), 0, m.start()) + 1}"))
                dyn += [f"{rel(p)}:{t.count(chr(10), 0, m.start()) + 1}" for m in JDYN.finditer(t)]
    ORDER = ["通知", "確認", "入力チェック", "空の表示"]
    TONE = {"success": "完了", "danger": "エラー", "error": "エラー", "destructive": "エラー", "warning": "警告", "warn": "警告"}
    # i18next の複数形（key_one・key_other 等）と名前空間（ns:key）は、定義の側のキーに寄せる
    norm = lambda k: k if k in defs else k.split(":", 1)[-1]
    known = lambda k: norm(k) in defs or any(norm(k) + s in defs for s in ("_one", "_other", "_plural", "_zero", "_many", "_few"))
    used = {}
    for k, us in use.items(): used.setdefault(norm(k), []).extend(us)
    rows = []
    for k in list(dict.fromkeys(defs)):
        us = used.get(k, []) or used.get(re.sub(r"_(one|other|plural|zero|many|few)$", "", k), [])
        v, ln = defs[k][-1]; hit = sorted((u for u in us if u[0][0]), key=lambda u: ORDER.index(u[0][0]))
        if hit:
            how, tone = hit[0][0]
            kd = {"通知": TONE.get(tone, "情報"), "確認": "確認", "入力チェック": "エラー", "空の表示": "情報"}[how]
        elif show_all or (re.search(r"[.!?。！？]$", v.strip()) and (len(v.split()) >= 4 or JA.search(v))): how, kd = "要確認", "未分類"
        else: continue
        where = " ".join(u[1] for u in (hit or us)[:3]) or "（使用箇所が見つからない）"
        rows.append(f"| `{k}` | {kd} | {how} | {esc(v)} | {' '.join(sorted(set(re.findall(r'[{][^{}]*[}]+', v))))} | | | {where}{f' ほか{len(us) - 3}' if len(us) > 3 else ''} | `{rel(lang)}:{ln}` |")
    print(f"\n### `{rel(lang)}`（{len(rows)}件{'' if show_all else '。通知・確認・入力チェック・空の表示で使われるキーと、文の形のキー'}）\n")
    print("| メッセージID（キー） | 種類（仮） | 使われ方 | 文言 | 埋め込み文字 | 表示される条件 | 使用単位 | 使用箇所 | 定義箇所 |")
    print("|---|---|---|---|---|---|---|---|---|")
    print("\n".join(rows))
    miss = {k: us for k, us in use.items() if not known(k)}
    if miss:
        print(f"\n#### 定義の無いキー: {len(miss)}件\n\n画面にキーがそのまま出る・空になる・既定の文言が出る、のどれになるかはライブラリの設定で決まる。実機で確かめる。\n")
        print("| キー | 使われ方 | 使用箇所 |\n|---|---|---|")
        for k, us in sorted(miss.items()): print(f"| `{esc(k)}` | {'・'.join(dict.fromkeys(u[0][0] or '表示' for u in us))} | {' '.join(u[1] for u in us[:3])} |")
    dup = {k: d for k, d in defs.items() if len(d) > 1}
    if dup:
        print(f"\n#### 重複したキー: {len(dup)}件（後の定義だけが効く）\n\n| キー | 文言 | 行 |\n|---|---|---|")
        for k, d in sorted(dup.items()):
            for v, ln in d: print(f"| `{k}` | {esc(v)} | {ln} |")
    print(f"\n<!-- generated rows: {len(rows)} -->")
    print(f"キー {len(defs)}（重複 {len(dup)}）、ソース {nfiles}ファイル、使われているキー {len(used)}、定義の無いキー {len(miss)}、キーを変数で渡す箇所 {len(dyn)}"
          + (f"（例: {'、'.join(dyn[:3])}。渡される値を読んで補う）" if dyn else ""), file=sys.stderr)
    if not use:
        print("使われているキーが1つも見つからない（呼び方が想定と違う。--src と呼び出しの関数の名前を確かめる）", file=sys.stderr)
        sys.exit(1)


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


# ---- java（Javaの直書きとテンプレートの確認の文言） ----
J_STR = re.compile(r'"""(.*?)"""|"((?:[^"\\\n]|\\.)*)"', re.S)
J_CALL = re.compile(r'\bnew\s+(?:\w+\.)*(\w+Exception)\s*\(|\.(addFlashAttribute|addAttribute|rejectValue|reject|sendError)\s*\(|\b(message)\s*=\s*(?=["A-Z])|\b(Map\.of)\s*\(|\b(?:\w*[eE]rrors?|violations)\.(add)\s*\(|\b(super)\s*\(|\bnew\s+(?:\w+\.)*(ErrorResponse)\s*\(')


def java_blank(text):
    """コメントを同じ長さの空白にする（文字列の中の // は残す）。"""
    rx = re.compile(r'"""(?:.*?)"""|"(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)+\'|//[^\n]*|/\*.*?\*/', re.S)
    return rx.sub(lambda m: re.sub(r"[^\n]", " ", m[0]) if m[0].startswith("/") else m[0], text)


def java_args(t, i):
    """位置 i（かっこの直後）から、対応する閉じかっこまでの引数を最上位のカンマで分ける。"""
    out, depth, b = [], 0, i
    while i < len(t):
        c = t[i]
        if c == '"':
            m = J_STR.match(t, i)
            if m: i = m.end(); continue
        elif c == "'":
            m = re.match(r"'(?:[^'\\\n]|\\.)+'", t[i:])
            if m: i += m.end(); continue
        elif c in "([{": depth += 1
        elif c in ")]}":
            if depth == 0: out.append(t[b:i]); return out
            depth -= 1
        elif c == "," and depth == 0: out.append(t[b:i]); b = i + 1
        i += 1
    return out


def java_text(expr, const):
    """式を文言にする。文字列と定数はつなぎ、それ以外は{…}。文字列が1つも無ければNone。"""
    m = re.match(r"\s*String\.format\s*\(", expr)
    if m: expr = (java_args(expr, m.end()) or [""])[0]
    m = re.match(r'\s*("(?:[^"\\\n]|\\.)*")\s*\.formatted\s*\(', expr)
    if m: expr = m[1]
    parts, depth, b, i, hit = [], 0, 0, 0, False
    while i <= len(expr):
        c = expr[i] if i < len(expr) else "+"
        if c == '"':
            m = J_STR.match(expr, i)
            if m: i = m.end(); continue
        if c in "([{": depth += 1
        elif c in ")]}": depth -= 1
        elif c == "+" and depth == 0: parts.append(expr[b:i].strip()); b = i + 1
        i += 1
    out = ""
    for p in parts:
        m = J_STR.fullmatch(p)
        if m: out += re.sub(r"\s+", " ", m[1]) if m[1] is not None else m[2].replace('\\"', '"').replace("\\n", " "); hit = True
        elif p.split(".")[-1] in const: out += const[p.split(".")[-1]]; hit = True
        else:
            if not out.endswith("{…}"): out += "{…}"
    return out.strip() if hit else None


def mode_java(args):
    roots, excl, i = [], [], 0
    while i < len(args):
        if args[i] == "--exclude": excl.append(args[i + 1]); i += 2
        elif args[i].startswith("--"): raise SystemExit(f"不明なオプション: {args[i]}")
        else: roots.append(args[i]); i += 1
    if not roots: raise SystemExit("java モードにはソースのディレクトリが必要です")
    for r in roots:
        if not os.path.isdir(r): raise SystemExit(f"ディレクトリが無い: {r}")
    base = roots[0] if len(roots) == 1 else os.path.commonpath([os.path.abspath(r) for r in roots])
    found, dynamic = {}, 0

    def add(text, how, typ, p, ln):
        found.setdefault((text, how, typ), []).append(f"{os.path.relpath(p, base)}:{ln}")

    for d, dirs, fs in (x for r in roots for x in sorted(os.walk(r))):
        dirs[:] = [x for x in dirs if x not in ("node_modules", ".git", "target", "build", "test", "graphify-out")]
        for f in sorted(fs):
            p = os.path.join(d, f)
            if any(x in p.replace(os.sep, "/") for x in excl): continue
            if f.endswith(".java"):
                t = java_blank(read_text(p))
                const = {m[1]: m[2] for m in re.finditer(r'\bString\s+([A-Z][A-Z0-9_]*)\s*=\s*"((?:[^"\\\n]|\\.)*)"\s*;', t)}
                for m in J_CALL.finditer(t):
                    ln = t.count("\n", 0, m.start()) + 1
                    if m[3]:
                        if not re.search(r"@\w+\s*\([^@;{]*$", t[max(0, m.start() - 300):m.start()]): continue  # 注釈の中だけ
                        e, how, typ = [java_args(t, m.end())[0:1]], "入力チェック（注釈）", "エラー"
                        e = e[0]
                    else:
                        a = java_args(t, m.end())
                        if m[1]: e, how, typ = a[:1], f"例外 {m[1]}", "エラー"
                        elif m[2] == "rejectValue": e, how, typ = a[-1:], "入力チェック（rejectValue）", "エラー"
                        elif m[2] in ("reject", "sendError"): e, how, typ = a[1:][-1:], m[2], "エラー"
                        elif m[2]:
                            if len(a) != 2: continue
                            key = java_text(a[0], const) or ""
                            if m[2] == "addAttribute" and not re.search(r"(?i)error|success|message|warning|info$", key): continue
                            e, how = a[1:], f"{m[2]} {key}"
                            typ = "エラー" if re.search(r"(?i)error", key) else "警告" if re.search(r"(?i)warn", key) else "完了" if re.search(r"(?i)success", key) else "情報"
                        elif m[5]: e, how, typ = a[-1:], "エラーの一覧に追加", "エラー"
                        elif m[6]:
                            if not re.search(r"class\s+\w+Exception\b", t): continue  # 例外クラスの中だけ
                            e, how, typ = a[:1], "例外クラスの中の文言", "エラー"
                        elif m[7]: e, how, typ = [v for v in a if " " in (java_text(v, const) or "")][-1:], "応答のJSON ErrorResponse", "エラー"
                        else:
                            for k, v in zip(a[::2], a[1::2]):
                                key, x = java_text(k, const) or "", java_text(v, const)
                                if x and re.search(r"(?i)^(error|message|detail)", key) and " " in x: add(x, f"応答のJSON {key}", "エラー", p, ln)
                            continue
                    x = java_text(e[0], const) if e else None
                    if x is None or not re.search(r"\w{2,}", x.replace("{…}", "")): dynamic += 1
                    else: add(x, how, typ, p, ln)
            elif f.endswith((".html", ".jsp", ".jspf", ".js")) and not f.endswith(".min.js"):
                t = re.sub(r"<!--.*?-->", lambda m: re.sub(r"[^\n]", " ", m[0]), read_text(p), flags=re.S)
                for rx, how, typ in ((r"""\bconfirm\(\s*(['"`])(.*?)(?<!\\)\1""", "confirm", "確認"), (r"""\balert\(\s*(['"`])(.*?)(?<!\\)\1""", "alert", "エラー"),
                                     (r"""\b(?:hx|data)-confirm=(["'])(.*?)\1""", "確認の属性", "確認"), (r"""setCustomValidity\(\s*(['"`])(.+?)(?<!\\)\1""", "setCustomValidity", "エラー"),
                                     (r"""\b\w*[eE]rror(?:Message|Msg)?\s*=\s*(['"`])([^'"`\n]*\s[^'"`\n]*)\1""", "画面のスクリプトの代入", "エラー"), (r"""new Error\([^'"`\n;]*(['"`])([^'"`\n]*\s[^'"`\n]*)\1""", "new Error", "エラー")):
                    for m in re.finditer(rx, t, re.S): add(re.sub(r"\s+", " ", m[2]).strip(), how, typ, p, t.count("\n", 0, m.start()) + 1)
    print("\n### Javaとテンプレートに直書きされた文言の候補\n")
    print("| 仮ID | 種類 | 文言 | 出力の仕方 | 表示される条件 | 使用単位 | 定義箇所 |")
    print("|---|---|---|---|---|---|---|")
    for (x, how, typ), at in sorted(found.items(), key=lambda v: (v[0][1], v[1][0])):
        print(f"| （MSG-<単位ID>-NN） | {typ} | {esc(x)} | {how} | | | {'、'.join('`' + a + '`' for a in at)} |")
    print(f"\n<!-- generated rows: {len(found)}、箇所: {sum(map(len, found.values()))}、文言が無い箇所（e.getMessage()等）: {dynamic} -->")


# ---- check（一覧の文言と出典の行の照合） ----
def md_cells(line):
    s = line.strip()
    s = s[1:] if s.startswith("|") else s
    s = s[:-1] if s.endswith("|") and not s.endswith("\\|") else s
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", s)]


def squash(s, tags=True):
    """比べるために、空白・引用符・エスケープ・HTMLのタグと記号・文字列の連結の書き方の違いを消す。"""
    for a, b in (("&amp;", "&"), ("&lt;", "<"), ("&gt;", ">"), ("&nbsp;", " "), ("&quot;", '"')): s = s.replace(a, b)
    s = re.sub(r"['\"]\s*\.\s*(?:PHP_EOL\s*\.\s*)?['\"]", "", s.replace("\\n", ""))  # PHPの文字列の連結
    s = re.sub(r'"\s*\+\s*"', "", s)  # Java・JavaScriptの文字列の連結
    if tags: s = re.sub(r"</?[A-Za-z][^<>]*>", "", re.sub(r"<!--\{.*?\}-->", "", s))  # 文の途中のタグ・テンプレートの命令
    return re.sub(r"[\s`\\'\"]", "", s)


def mode_check(args):
    args, abbrev = list(args), []
    while "--abbrev" in args[:-1]:
        i = args.index("--abbrev"); k, sep, v = args[i + 1].partition("="); del args[i:i + 2]
        if not (k and sep and v): raise SystemExit("--abbrev は「略記の先頭=本当のパス」の形で書く（例: J/=src/main/java/com/example/）")
        abbrev.append((k, v))
    abbrev.sort(key=lambda x: -len(x[0]))
    if len(args) != 3 or args[1] != "--root": raise SystemExit("使い方: gen_messages.py check <一覧.md> --root <ソースのルート> [--abbrev <略記>=<パス>]…")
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
        path = next((v + path[len(k):] for k, v in abbrev if path.startswith(k)), path)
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
                    near = "".join(L[max(0, s - 4):e + 3])
                    found = found or frag in squash(near) or frag in squash(near, tags=False)  # 後の方は、th:text等の属性の中の文言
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
    modes = {"lang": mode_lang, "sql": mode_sql, "resx": mode_resx, "json": mode_json, "literals": mode_literals, "java": mode_java, "check": mode_check}
    if a[0] in modes: return modes[a[0]](a[1:])
    if os.path.isdir(a[0]): return mode_lang(a)
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
