#!/usr/bin/env python3
"""棚卸し: Java（Spring MVC / Spring Boot）＋Thymeleafの規模と、仕様単位の候補を数える。現行ソースは読むだけで変更しない。

使い方: python3 -I scripts/inventory/java_spring.py <legacyのルート> <出力ディレクトリ> [--java src/main/java] [--res src/main/resources]
ガイド: docs/rules/inventory/java_spring.md

出力（TSV。1行目は見出し）:
  loc_packages.tsv     パッケージごとのファイル数・総行数・空行とコメントを除いた行数
  routes.tsv           ルート1件ずつ（クラス側のパスと権限を合成。応答の種類・ビュー名・権限・出典）
  no_permission.tsv    クラスにもメソッドにも権限の注釈が無いルート（フィルターの設定は見ていないので、ソースで確かめる）
  views.tsv            テンプレート1件ずつ（返すルート・取り込むテンプレート。どちらも無ければ「未使用の候補」）
  links_no_route.tsv   テンプレート・JavaScriptのリンクのうち、当たるルートが無いもの（リンク切れの候補）
  unlinked_screens.tsv     入口（/・/login等）からリンクと転送をたどって着かない画面（メニューに無い画面の候補。変数で組み立てるリンクは追えない）
  class_refs.tsv       クラスごとの、参照しているファイルとパッケージの数（多い順。共通部品の一覧の漏れを見つける）
  unknown_authorities.tsv  テンプレートで使う権限・役割の名前のうち、Javaのソースに無いもの（誰にも表示されない候補）
  unused_constants.tsv     列挙型の値と、権限のクラスの定数のうち、定義の外で名前が使われていないもの（値を文字列から作る箇所〈valueOf・values()〉があるので候補）
  jobs.tsv             定期実行・起動時の処理・イベントの購読・非同期
  files.tsv            ファイルを返すルートと、PDF・Excel・CSV・ZIPに触れるクラス
  external.tsv         外部への呼び出し（HTTPクライアント・メール・クラウドのSDK）
  tables.tsv           Flywayのマイグレーションを番号順に追った最終形のテーブルと、対応するエンティティ
  db_objects.tsv       マイグレーションで作るビュー・関数・トリガー・シーケンス等
  unparsed.txt         機械的に読めなかったもの（目視が要る）
"""
import argparse
import os
import re
import sys
from collections import defaultdict

MAP = {"GetMapping": "GET", "PostMapping": "POST", "PutMapping": "PUT", "DeleteMapping": "DELETE", "PatchMapping": "PATCH", "RequestMapping": ""}
PERM = ("PreAuthorize", "PostAuthorize", "Secured", "RolesAllowed", "PermitAll", "DenyAll")
FILEHINT = re.compile(r"CONTENT_DISPOSITION|Content-Disposition|ContentDisposition|APPLICATION_PDF|application/pdf|text/csv|spreadsheetml|application/zip|getOutputStream|StreamingResponseBody")
odd = []


STOP = re.compile(r"[/\"']")


def blank(src, strings=False):
    """コメントを（strings=Trueなら文字列の中身も）同じ長さの空白にする。行番号と位置は変わらない。"""
    out, i, n = list(src), 0, len(src)

    def wipe(a, b):
        for k in range(a, min(b, n)):
            if out[k] != "\n": out[k] = " "
    while i < n:
        two = src[i:i + 2]
        if two == "//":
            j = src.find("\n", i); j = n if j < 0 else j
            wipe(i, j); i = j
        elif two == "/*":
            j = src.find("*/", i + 2); j = n if j < 0 else j + 2
            wipe(i, j); i = j
        elif src.startswith('"""', i):
            j = src.find('"""', i + 3); j = n if j < 0 else j
            if strings: wipe(i + 3, j)
            i = j + 3
        elif src[i] in "\"'":
            q, j = src[i], i + 1
            while j < n and src[j] != q and src[j] != "\n": j += 2 if src[j] == "\\" else 1
            if strings: wipe(i + 1, j)
            i = j + 1
        else:
            m = STOP.search(src, i + 1); i = m.start() if m else n
    return "".join(out)


def close(code, i):
    """code[i] の開き括弧に対応する閉じ括弧の位置。codeは文字列の中身を消したもの。"""
    pair = {"(": ")", "{": "}", "[": "]"}
    o, c, d = code[i], pair[code[i]], 0
    for k in range(i, len(code)):
        if code[k] == o: d += 1
        elif code[k] == c:
            d -= 1
            if not d: return k
    return -1


def split(text, seps):
    """括弧と文字列の外にある区切りで分ける。"""
    code, parts, d, last = blank(text, True), [], 0, 0
    for k, ch in enumerate(code):
        if ch in "([{": d += 1
        elif ch in ")]}": d -= 1
        elif ch in seps and d == 0: parts.append(text[last:k]); last = k + 1
    return [p.strip() for p in parts + [text[last:]]]


class Consts:
    def __init__(self): self.by, self.glob = {}, defaultdict(set)

    def add(self, cls, name, expr): self.by[(cls, name)] = expr; self.glob[name].add(cls)

    def ev(self, expr, cls, depth=0):
        """文字列の式を値にする。分からない部分は {?} にする。"""
        out = ""
        for p in split(expr, "+"):
            m = re.fullmatch(r'"((?:[^"\\]|\\.)*)"', p, re.S)
            if m: out += m[1]; continue
            m = re.fullmatch(r"(?:([\w.]+)\.)?(\w+)", p)
            hit = None
            if m and depth < 6:
                own = [m[1].split(".")[-1]] if m[1] else [cls]
                cand = [c for c in own if (c, m[2]) in self.by] or ([] if m[1] else sorted(self.glob.get(m[2], ())))
                if len(cand) == 1: hit = self.ev(self.by[(cand[0], m[2])], cand[0], depth + 1)
            out += hit if hit is not None else "{?}"
        return out


def annotations(src, code, i):
    """位置iから続く注釈を読む。[(名前, 引数, 位置)] と次の位置を返す。"""
    got = []
    while True:
        m = re.compile(r"\s*@(?!interface\b)([\w.]+)").match(code, i)
        if not m: return got, i
        i, arg = m.end(), ""
        p = re.compile(r"\s*\(").match(code, i)
        if p:
            e = close(code, p.end() - 1)
            if e < 0: return got, i
            arg, i = src[p.end():e], e + 1
        got.append((m[1].split(".")[-1], arg, m.start(1)))


def attr(arg, names):
    """注釈の引数から、名前付き（names）か無名の値の式を返す。"""
    for p in split(arg, ","):
        m = re.match(r"(\w+)\s*=(?!=)\s*(.*)", p, re.S)
        if m:
            if m[1] in names: return m[2]
        elif p and "value" in names: return p
    return None


def listed(expr):
    if expr is None: return []
    expr = expr.strip()
    return [x for x in split(expr[1:-1], ",") if x] if expr.startswith("{") else [expr]


def read(p):
    with open(p, encoding="utf-8", errors="replace") as h: return h.read()


def walk(base, ext):
    for d, subs, files in os.walk(base):
        subs[:] = sorted(s for s in subs if s not in ("node_modules", "target", "build", ".git"))
        for f in sorted(files):
            if f.endswith(ext): yield os.path.join(d, f)


def tsv(out, name, head, rows):
    with open(os.path.join(out, name), "w", encoding="utf-8") as w:
        w.write("\t".join(head) + "\n")
        for r in rows: w.write("\t".join(re.sub(r"\s+", " ", str(x)).strip() for x in r) + "\n")
    return len(rows)


def outcomes(body, bcode, cls, consts, methods, seen=()):
    """メソッドの本体のreturnから、返すビュー名・リダイレクト先の候補を集める。同じクラスの補助メソッドは中を見る。"""
    res = set()
    for m in re.finditer(r"\breturn\b", bcode):
        e = bcode.find(";", m.end())
        expr = body[m.end():e].strip()
        t = split(expr, "?:")
        for x in (t[1:] if len(t) >= 3 else t):
            x = x.strip()
            mm = re.match(r"new\s+(?:ModelAndView|RedirectView)\s*\((.*)\)", x, re.S)
            if mm: x = split(mm[1], ",")[0]
            call = re.match(r"(?:this\.)?(\w+)\s*\(", x)
            if call:
                if call[1] in methods and call[1] not in seen:
                    for b, c in methods[call[1]]: res |= outcomes(b, c, cls, consts, methods, seen + (call[1],))
                else: res.add("?" + call[1] + "()")
            elif x and x != "null":
                v = consts.ev(x, cls)
                res.add(v if v != "{?}" and not re.search(r"\s(?!::)|\s$", v.replace(" :: ", "::")) else "?" + x[:60])
    return res


def classify(verb, rest, ret, body, outs):
    if FILEHINT.search(body) or re.search(r"byte\[\]|Resource\b|StreamingResponseBody", ret): return "ファイル"
    if rest or ret.startswith(("ResponseEntity", "HttpEntity")): return "データ"
    views = [o for o in outs if not o.startswith(("redirect:", "forward:", "?"))]
    if any("::" not in v and "fragments/" not in v for v in views): return "画面"
    if views: return "断片"
    if any(o.startswith(("redirect:", "forward:")) for o in outs): return "転送"
    return "不明" if ret != "void" else "応答なし・直接書き込み"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root"); ap.add_argument("out")
    ap.add_argument("--java", default="src/main/java"); ap.add_argument("--res", default="src/main/resources")
    a = ap.parse_args()
    root = os.path.abspath(a.root); jdir, rdir = os.path.join(root, a.java), os.path.join(root, a.res)
    if not os.path.isdir(jdir): sys.exit(f"Javaのソースが見つからない: {jdir}")
    os.makedirs(a.out, exist_ok=True)
    rel = lambda p: os.path.relpath(p, root)

    # 1. 規模
    files, consts, pk = {}, Consts(), defaultdict(lambda: [0, 0, 0])
    for p in walk(jdir, ".java"):
        src = read(p); nc = blank(src); code = blank(src, True); files[p] = (src, nc, code)
        c = pk[os.path.relpath(os.path.dirname(p), jdir).replace(os.sep, ".")]
        c[0] += 1; c[1] += len(src.splitlines()); c[2] += sum(1 for l in nc.splitlines() if l.strip())
        cls = os.path.basename(p)[:-5]
        iface = re.search(r"\binterface\s+" + re.escape(cls) + r"\b", code)
        for m in re.finditer(r"\bString\s+(\w+)\s*=", code):
            pre = code[code.rfind("\n", 0, m.start()) + 1:m.start()]
            if ("static" in pre and "final" in pre) or iface:
                consts.add(cls, m[1], nc[m.end():code.find(";", m.end())].strip())
    rows = sorted(((k, *v) for k, v in pk.items()), key=lambda r: -r[2])
    tsv(a.out, "loc_packages.tsv", ["パッケージ", "ファイル数", "総行数", "空行・コメントを除く"], rows)
    print("# 1. 規模（src/main だけ。テストは含まない）")
    print(f"Java: {len(files)}ファイル、総行数 {sum(r[2] for r in rows)}、空行・コメントを除く {sum(r[3] for r in rows)}")
    for ext in (".html", ".js", ".css", ".sql"):
        fs = [read(p) for p in walk(os.path.dirname(jdir), ext)]
        if fs: print(f"{ext}: {len(fs)}ファイル、総行数 {sum(len(x.splitlines()) for x in fs)}")

    # 2. ルート
    routes, noperm, jobs, fl, exts, ents = [], [], [], [], [], {}
    KEY = re.compile(r"@(?:[\w.]+\.)?(%s)\b" % "|".join(MAP))
    for p, (src, nc, code) in files.items():
        cls = os.path.basename(p)[:-5]
        line = lambda i: code.count("\n", 0, i) + 1
        for m in re.finditer(r"@Table\s*\(", code):
            t = attr(nc[m.end():close(code, m.end() - 1)], ("name",))
            if t: ents[consts.ev(t, cls).lower()] = cls
        for m in re.finditer(r"@(Scheduled|Schedules|EventListener|TransactionalEventListener|Async|KafkaListener|RabbitListener|JmsListener|SqsListener)\b", code):
            an, i = annotations(nc, code, m.start())
            mm = re.compile(r"[^;{=]*?(\w+)\s*\(").match(code, i)
            jobs.append((m[1], f"{cls}.{mm[1] if mm else '?'}", an[0][1] if an else "", f"{rel(p)}:{line(m.start())}"))
        for m in re.finditer(r"\bimplements\b[^{]*\b(ApplicationRunner|CommandLineRunner|Job|Tasklet|SmartLifecycle)\b", code):
            jobs.append((m[1], cls, "起動時・ジョブ", f"{rel(p)}:{line(m.start())}"))
        for m in re.finditer(r"\b(schedule|scheduleAtFixedRate|scheduleWithFixedDelay|addCronTask|addFixedRateTask|newTrigger)\s*\(", code):
            jobs.append(("コードで登録", cls, m[1], f"{rel(p)}:{line(m.start())}"))
        lib = sorted(set(re.findall(r"import\s+(?:static\s+)?(com\.lowagie|org\.openpdf|com\.itextpdf|net\.sf\.jasperreports|org\.apache\.pdfbox|org\.apache\.poi|org\.apache\.commons\.csv|com\.opencsv|java\.util\.zip)\b", code)))
        if lib or re.search(r"text/csv", nc): fl.append(("クラス", cls, "・".join(lib) or "text/csv", rel(p)))
        for m in re.finditer(r"\b(RestTemplate|RestClient|WebClient|HttpClient|OkHttpClient|HttpServiceProxyFactory|JavaMailSender|FeignClient|HttpExchange|(?:Get|Post)Exchange|ImageAnnotatorClient|S3Client|AmazonS3|FirebaseMessaging)\b", code):
            if not code[code.rfind("\n", 0, m.start()) + 1:m.start()].strip().startswith("import"): exts.append((m[1], cls, f"{rel(p)}:{line(m.start())}"))

        cm = re.search(r"\b(?:class|interface)\s+" + re.escape(cls) + r"\b", code)
        if not cm: continue
        # クラスの注釈: 宣言の直前の ; か } か先頭まで戻って読む
        start = max((m.end() for m in re.finditer(r";[ \t]*\n", code[:cm.start()])), default=0)
        can = annotations(nc, code, start)[0]
        names = {n for n, _, _ in can}
        if not names & {"Controller", "RestController", "ControllerAdvice", "RestControllerAdvice"}:
            if KEY.search(code) and "interface" not in code[cm.start():cm.end()]: odd.append(f"{rel(p)}: ルートの注釈があるがコントローラーの注釈を読めない")
            continue
        base = [""]
        for n, g, _ in can:
            if n == "RequestMapping": base = [consts.ev(x, cls) for x in listed(attr(g, ("value", "path")))] or [""]
        cperm = "；".join(f"{consts.ev(g, cls)}" if n == "PreAuthorize" else f"{n}({g})" for n, g, _ in can if n in PERM)
        body0 = code.find("{", cm.end())
        methods, found = defaultdict(list), []
        i = body0 + 1
        # メンバーを順に読む（注釈 → 宣言 → 本体）
        end = close(code, body0)
        while 0 <= i < end:
            an, j = annotations(nc, code, i)
            k = j; ang = 0
            while k < end and code[k] not in "({;=":
                k += 1
            if k >= end: break
            if code[k] == "(":
                head = nc[j:k]; pe = close(code, k)
                nxt = re.compile(r"[^{;]*[{;]").match(code, pe + 1)
                if not nxt: break
                b = nxt.end() - 1
                if code[b] == "{":
                    be = close(code, b); mname = head.split()[-1] if head.split() else "?"
                    methods[mname].append((nc[b:be + 1], code[b:be + 1]))
                    found.append((an, head, mname, nc[k:pe], nc[b:be + 1], code[b:be + 1])); i = be + 1
                else: i = b + 1
            elif code[k] == "{":
                inner = code[j:k]
                if re.search(r"\b(class|record|enum|interface)\b", inner) and KEY.search(code[k:close(code, k)]): odd.append(f"{rel(p)}:{line(k)}: 入れ子の型の中にルートがある")
                i = close(code, k) + 1
            else:
                e = k
                while e < end and code[e] != ";": e = close(code, e) + 1 if code[e] in "({[" else e + 1
                i = e + 1
        n0 = len(routes)
        for an, head, mname, params, body, bcode in found:
            maps = [(n, g, pos) for n, g, pos in an if n in MAP]
            if not maps: continue
            ret = re.sub(r"^(public|protected|private|static|final|\s)+", "", head[:head.rfind(mname)]).strip()
            rest = "RestController" in names or any(n == "ResponseBody" for n, _, _ in an) or "ResponseBody" in names
            outs = set() if rest or ret not in ("String", "Object") and "View" not in ret else outcomes(body, bcode, cls, consts, methods)
            mp = "；".join(f"{consts.ev(g, cls)}" if n == "PreAuthorize" else f"{n}({g})" for n, g, _ in an if n in PERM)
            for n, g, pos in maps:
                verb = MAP[n] or "・".join(re.findall(r"\b(GET|POST|PUT|DELETE|PATCH|HEAD|OPTIONS)\b", attr(g, ("method",)) or "")) or "すべて"
                subs = [consts.ev(x, cls) for x in listed(attr(g, ("value", "path")))] or [""]
                extra = "、".join(f"{x}={attr(g, (x,))}" for x in ("params", "headers", "consumes") if attr(g, (x,)))
                kind = classify(verb, rest, ret, body, outs)
                for bs in base:
                    for s in subs:
                        path = "/" + "/".join(x.strip("/") for x in (bs, s) if x.strip("/"))
                        src_at = f"{rel(p)}:{line(pos)}"
                        # メソッドに注釈があれば、クラス側の注釈は上書きされる（Spring Securityの仕様）
                        r = (verb, path, kind, " | ".join(sorted(outs)), f"{cls}.{mname}", mp or cperm, "メソッド" if mp else ("クラス" if cperm else "なし"), extra, src_at)
                        routes.append(r)
                        if not (mp or cperm): noperm.append((verb, path, kind, r[4], src_at))
                        if kind == "ファイル": fl.append(("ルート", f"{verb} {path}", r[4], src_at))
        raw = sum(1 for m in KEY.finditer(code) if m.start() > cm.start())
        got = sum(1 for an, *_ in found for n, _, _ in an if n in MAP)
        if raw != got: odd.append(f"{rel(p)}: ルートの注釈 {raw}件のうち {got}件だけ読めた")
    for p, (src, nc, code) in files.items():
        for m in re.finditer(r"\b(addViewController|addRedirectViewController|RouterFunction)\b", code):
            if not code[code.rfind("\n", 0, m.start()) + 1:m.start()].strip().startswith("import"): odd.append(f"{rel(p)}:{code.count(chr(10), 0, m.start()) + 1}: 注釈以外で登録したルート（{m[1]}）。目視で補う")
    routes.sort(key=lambda r: (r[1], r[0]))
    tsv(a.out, "routes.tsv", ["メソッド", "パス", "種類", "ビュー・転送先", "処理", "権限", "権限の場所", "条件", "出典"], routes)
    tsv(a.out, "no_permission.tsv", ["メソッド", "パス", "種類", "処理", "出典"], noperm)
    kinds = defaultdict(int)
    for r in routes: kinds[("GET " if r[0] == "GET" else "GET以外 ") + r[2]] += 1
    print("# 2. 画面・API"); print(f"ルート: {len(routes)}（" + "、".join(f"{k} {v}" for k, v in sorted(kinds.items())) + f"）、権限の注釈なし: {len(noperm)}")

    # テンプレート
    tdir = os.path.join(rdir, "templates"); vrow, links = [], []
    tpl = {os.path.relpath(p, tdir)[:-5].replace(os.sep, "/"): p for p in walk(tdir, ".html")} if os.path.isdir(tdir) else {}
    byview, incl = defaultdict(set), defaultdict(set)
    for r in routes:
        for v in r[3].split(" | "):
            if v and not v.startswith(("redirect:", "?")): byview[v.split("::")[0].strip()].add(f"{r[0]} {r[1]}")
    alljava = "\n".join(nc for _, nc, _ in files.values())
    for t, p in tpl.items():
        for m in re.finditer(r"~\{\s*([\w/.-]+)\s*(?:::|\})", read(p)): incl[m[1].removesuffix(".html").lstrip("/")].add(t)
    for t in sorted(tpl):
        note = "" if byview[t] or incl[t] else ("Javaに名前がある" if f'"{t}' in alljava else ("error/ は既定で使われる" if t.startswith("error") else "未使用の候補"))
        vrow.append((t, "、".join(sorted(byview[t])), "、".join(sorted(incl[t])), len(read(tpl[t]).splitlines()), note))
    missing = sorted(v for v in byview if v not in tpl and "{?}" not in v)
    tsv(a.out, "views.tsv", ["テンプレート", "返すルート", "取り込むテンプレート", "行数", "備考"], vrow)
    print(f"テンプレート: {len(tpl)}（ルートが返す {sum(1 for r in vrow if r[1])}、取り込まれるだけ {sum(1 for r in vrow if not r[1] and r[2])}、未使用の候補 {sum(1 for r in vrow if r[4] == '未使用の候補')}）、ルートが返すのに無いテンプレート: {'、'.join(missing) or 'なし'}")

    # リンク切れの候補
    seg = lambda s: [x for x in s.strip("/").split("/") if x]
    pats = [(r[0], seg(r[1])) for r in routes]
    wild = lambda x: "{" in x or "*" in x or "$" in x
    def hit(path):
        q = seg(path)
        return any((len(s) == len(q) or (s and s[-1] == "**" and len(q) >= len(s) - 1)) and all(wild(x) or wild(y) or x == y for x, y in zip(s, q)) for _, s in pats)
    static = {d for d in os.listdir(os.path.join(rdir, "static"))} if os.path.isdir(os.path.join(rdir, "static")) else set()
    LINK = re.compile(r"""@\{(?=/)|\b(?:href|action|hx-get|hx-post|hx-put|hx-delete)="(?=/)|(?:fetch|htmx\.ajax|location\.href\s*=|location\.assign)\s*\(?\s*(?:'[A-Z]+'\s*,\s*)?['"`](?=/)""")
    total, froms = 0, []
    for p in list(tpl.values()) + list(walk(os.path.join(rdir, "static"), ".js")):
        t = re.sub(r"<!--.*?-->", lambda m: re.sub(r"[^\n]", " ", m[0]), read(p), flags=re.S)
        for m in LINK.finditer(t):
            stop, k, d, u = "}" if m[0] == "@{" else m[0][-1], m.end(), 0, ""
            while k < len(t):  # {id}・${…} の中の区切りは読み飛ばし、{x} に置き換える
                ch = t[k]
                if d == 0 and ch in stop + "?#(\n": break
                if ch == "{": d += 1
                if d == 0: u += ch
                if ch == "}": d -= 1; u += "{x}" if d == 0 else ""
                k += 1
            u = u.replace("$", "")
            if m[0] != "@{" and k + 1 < len(t) and t[k] == stop and re.match(r"\s*\+", t[k + 1:]): u += "{x}"
            if not seg(u): continue
            total += 1; froms.append((seg(u), rel(p)))
            if seg(u)[0] in static or seg(u)[0] == "webjars" or hit(u): continue
            links.append((u, f"{rel(p)}:{t.count(chr(10), 0, m.start()) + 1}"))
    tsv(a.out, "links_no_route.tsv", ["リンク先", "出典"], links)
    print(f"リンク: {total}、当たるルートが無い: {len(links)}（{len({x[0] for x in links})}種類。/logout 等、フレームワークが受けるものを含む）")

    # たどれない画面の候補。入口（トップ・ログイン）のテンプレートから、リンクと転送を順にたどって着かない画面。
    # 「どこかにリンクがある」だけで見ると、自分の印刷用の画面とだけ行き来する画面を見落とす
    uses, bylink = defaultdict(set), defaultdict(list)
    for t, ps in incl.items():
        for x in ps: uses[x].add(t)
    for q, f in froms: bylink[f].append(q)
    exact = lambda s, q: len(s) == len(q) and all(wild(x) or x == y for x, y in zip(s, q))
    rsegs = [(seg(r[1]), r) for r in routes]
    def goes(q):  # 変数の少ないルートが優先される（/x/new と /x/{id}）
        c = [(sum(map(wild, s)), r) for s, r in rsegs if exact(s, q)]
        return [r for n, r in c if n == min(x for x, _ in c)]
    todo = [r for r in routes if r[1] in ("/", "/login", "/home", "/index", "/dashboard")]
    seen_r, seen_t, alljs = set(), set(), [q for f, qs in bylink.items() if f.endswith(".js") for q in qs]
    if todo:
        for q in alljs: todo += goes(q)
    while todo:
        r = todo.pop()
        if r in seen_r: continue
        seen_r.add(r); ts = []
        for v in r[3].split(" | "):
            if v.startswith(("redirect:", "forward:")): todo += goes(seg(re.split(r"[?#]", v.split(":", 1)[1])[0]))
            else: ts.append(v.split("::")[0].strip())
        while ts:
            t = ts.pop()
            if t in seen_t or t not in tpl: continue
            seen_t.add(t); ts += uses[t]
            for q in bylink[rel(tpl[t])]: todo += goes(q)
    unl, scr = [], [(s, r) for s, r in rsegs if r[0] in ("GET", "すべて") and r[2] == "画面" and s]
    for s, r in scr:
        if r in seen_r or not todo and not seen_r: continue
        by = sorted({f for q, f in froms if exact(s, q)})
        var = sorted({f for q, f in froms if f not in by and len(q) == len(s) and all(wild(x) or wild(y) or x == y for x, y in zip(s, q))})
        unl.append((r[1], r[3], "、".join(by), "、".join(var), r[5], r[8]))
    tsv(a.out, "unlinked_screens.tsv", ["パス", "ビュー", "リンクのあるファイル（それ自体に着けない）", "変数を含むリンクだけが当たるファイル", "権限", "出典"], unl)
    print(f"入口からたどれない画面の候補: {len(unl)} / {len(scr)}（{'、'.join(x[0] for x in unl) or 'なし'}）" if seen_r else "入口からたどれない画面: 入口のルート（/・/login 等）が見つからず、調べていない")

    # 参照の多いクラス（名前で数える。同じ名前のクラスが別のパッケージにあると合算になる）
    words, pkg = {p: set(re.findall(r"\b[A-Z]\w*", code)) for p, (_, _, code) in files.items()}, lambda p: os.path.relpath(os.path.dirname(p), jdir).replace(os.sep, ".")
    refs = []
    for p, (_, _, code) in files.items():
        cls = os.path.basename(p)[:-5]; by = [q for q in files if q != p and cls in words[q]]
        k = re.search(r"@(RestControllerAdvice|ControllerAdvice|RestController|Controller|Service|Repository|Component|Configuration|Entity|Embeddable|MappedSuperclass)\b", code) or re.search(r"\b(enum|record|interface)\s+" + re.escape(cls) + r"\b", code)
        refs.append((cls, k[1] if k else "class", len(by), len({pkg(q) for q in by}), rel(p)))
    refs.sort(key=lambda r: (-r[2], r[0]))
    tsv(a.out, "class_refs.tsv", ["クラス", "種類", "参照するファイル数", "参照するパッケージ数", "ファイル"], refs)
    print("参照の多いサービス・部品: " + ("、".join(f"{r[0]} {r[2]}" for r in [r for r in refs if r[1] in ("Service", "Component", "class")][:15]) or "なし"))

    unk = []
    for t, p in tpl.items():
        s = read(p)
        for m in re.finditer(r"has(?:Any)?(?:Authority|Role)\(([^)]*)\)", s):
            for n in re.findall(r"'([^']+)'", m[1]):
                if not re.search(r"\b" + re.escape((n.removeprefix("ROLE_") if "Role(" in m[0] else n)) + r"\b", alljava): unk.append((n, f"{rel(p)}:{s.count(chr(10), 0, m.start()) + 1}"))
    tsv(a.out, "unknown_authorities.tsv", ["権限・役割", "出典"], unk)
    print(f"Javaに定義の無い権限の名前: {'、'.join(sorted({x[0] for x in unk})) or 'なし'}")

    unused, ndef = [], 0
    srcs = {p: blank(read(p)) for p in walk(jdir, ".java")}; used = defaultdict(set)  # 名前 → 使っているファイル
    for p, s in list(srcs.items()) + [(p, read(p)) for p in tpl.values()]:
        for w in set(re.findall(r"\b[A-Z][A-Z0-9_]+\b", s)): used[w].add(p)
    for p, s in srcs.items():
        cls = os.path.basename(p)[:-5]; names = []
        for m in re.finditer(r"\benum\s+(\w+)[^{]*\{", s):
            body = s[m.end():close(s, m.end() - 1)]; at = m.end()
            for part in split(body.split(";")[0] if "(" not in body.split(";")[0] or ";" in body else body, ","):
                w = re.match(r"\s*(?:@\w+(?:\([^)]*\))?\s*)*([A-Z][A-Z0-9_]*)\b", part)
                if w: names.append((m[1], w[1]))
        if re.search(r"(Permission|Authority|Authorities)$", cls): names += [(cls, m[1]) for m in re.finditer(r"static\s+final\s+String\s+([A-Z][A-Z0-9_]*)\s*=", s)]
        for c, w in names:
            ndef += 1
            # テンプレートの中は型が分からないので、同じ名前の有無だけを列に出す。同じ名前が別の列挙型・定数にもあるので、使う側は「型.名前」か、型を参照するファイルの中の名前で見る
            hits = [q for q in used[w] if q in srcs and q != p and (re.search(r"\b" + c + r"\s*\.\s*" + w + (r"\b|['\"]" + w + r"['\"]" if c == cls and c.startswith(("Perm", "Auth")) else r"\b"), srcs[q]) or (re.search(r"\bcase\b[^:>]*\b" + w + r"\b|static\s+[\w.]+\." + c + r"\.", srcs[q]) is not None))]
            if not hits: unused.append((c, w, "あり" if any(q not in srcs for q in used[w]) else "なし", f"{rel(p)}:{s[:re.search(r'\b' + w + r'\b', s).start()].count(chr(10)) + 1}"))
    tsv(a.out, "unused_constants.tsv", ["型", "名前", "テンプレートに同じ名前", "出典"], unused)
    uk = defaultdict(int)
    for u in unused: uk[u[0]] += 1
    print(f"列挙型の値と権限の定数: {ndef}、定義の外で使われていない候補: {len(unused)}（" + "、".join(f"{k} {v}" for k, v in sorted(uk.items(), key=lambda x: -x[1])[:12]) + "）")

    print("# 3. バッチ"); tsv(a.out, "jobs.tsv", ["種類", "処理", "引数", "出典"], jobs)
    jk = defaultdict(int)
    for j in jobs: jk[j[0]] += 1
    print("、".join(f"{k} {v}" for k, v in sorted(jk.items())) or "なし")
    print("# 4. 帳票・ファイル"); tsv(a.out, "files.tsv", ["種類", "名前", "手掛かり", "出典"], fl)
    print(f"ファイルを返すルート: {sum(1 for x in fl if x[0] == 'ルート')}、PDF・Excel・CSV・ZIPに触れるクラス: {sum(1 for x in fl if x[0] == 'クラス')}")
    print("# 5. 外部連携"); tsv(a.out, "external.tsv", ["部品", "クラス", "出典"], exts)
    print(f"外部呼び出しの部品を使うクラス: {len({x[1] for x in exts})}（{'、'.join(sorted({x[1] for x in exts}))}）")

    # 6. DB（Flywayを番号順に追う）
    print("# 6. DB")
    mdir = os.path.join(rdir, "db", "migration"); live, objs = {}, []
    key = lambda p: ([int(x) for x in re.findall(r"\d+", (re.match(r"V([\d._]+?)__", os.path.basename(p)) or ["", "999999"])[1])], os.path.basename(p))
    migs = sorted(walk(mdir, ".sql"), key=key) if os.path.isdir(mdir) else []
    N = r'(?:"?\w+"?\.)?"?(\w+)"?'
    ev = re.compile(rf"\bCREATE\s+(TEMP(?:ORARY)?\s+|UNLOGGED\s+)?TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?{N}|\bDROP\s+TABLE\s+(?:IF\s+EXISTS\s+)?([^;]+)|\bALTER\s+TABLE\s+(?:IF\s+EXISTS\s+)?(?:ONLY\s+)?{N}\s+RENAME\s+TO\s+{N}"
                    rf"|\bCREATE\s+(?:OR\s+REPLACE\s+)?(VIEW|MATERIALIZED\s+VIEW|FUNCTION|PROCEDURE|TRIGGER|SEQUENCE|TYPE|DOMAIN|EXTENSION)\s+(?:IF\s+NOT\s+EXISTS\s+)?{N}", re.I)
    for p in migs:
        s = re.sub(r"--[^\n]*|/\*.*?\*/", lambda m: re.sub(r"[^\n]", " ", m[0]), read(p), flags=re.S)
        for m in ev.finditer(s):
            at = f"{rel(p)}:{s.count(chr(10), 0, m.start()) + 1}"
            if m[2]:
                if not (m[1] or "").upper().startswith("TEMP"): live[m[2].lower()] = at
            elif m[3]:
                for t in m[3].split(","): live.pop(re.sub(r"\s.*", "", t.strip()).strip('"').split(".")[-1].lower(), None)
            elif m[4]: live[m[5].lower()] = live.pop(m[4].lower(), at) + f"（{m[4]}から改名）"
            elif m[6]: objs.append((re.sub(r"\s+", " ", m[6].upper()), m[7], at))
    jmig = [rel(p) for p in files if re.search(r"/V[\d_]+__\w+\.java$", p)]
    if jmig: odd.append("Javaで書いたマイグレーション: " + "、".join(jmig))
    tsv(a.out, "tables.tsv", ["テーブル", "作成したマイグレーション", "エンティティ"], [(t, at, ents.get(t, "")) for t, at in sorted(live.items())])
    tsv(a.out, "db_objects.tsv", ["種類", "名前", "出典"], objs)
    print(f"マイグレーション {len(migs)}本、テーブル {len(live)}、エンティティ {len(ents)}、DBオブジェクト {len(objs)}")
    print("エンティティの無いテーブル: " + ("、".join(sorted(set(live) - set(ents))) or "なし"))
    print("テーブルの無いエンティティ: " + ("、".join(sorted(set(ents) - set(live))) or "なし"))
    with open(os.path.join(a.out, "unparsed.txt"), "w", encoding="utf-8") as w: w.write("\n".join(odd) + ("\n" if odd else ""))
    print(f"# 機械的に読めなかったもの: {len(odd)}")
    for o in odd: print("  " + o)
    print(f"出力: {a.out}")


if __name__ == "__main__":
    main()
