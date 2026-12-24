#!/usr/bin/env python3
"""NestJSのソースから、(1) 権限の指定が無いエンドポイント、(2) 失敗が握りつぶされるイベントの購読 の候補を一覧にする（読むだけ）。

使い方: python3 -I scripts/inventory/nestjs_guards.py <サーバのsrc> <出力ディレクトリ> [--perm 名前,名前] [--public 名前,名前]
  --perm:   権限の指定に使うデコレータの名前を足す（既定: RequirePermission・Permission(s)・Role(s)・CheckPolicies・CheckAbilities・RequireAbility）
  --public: 認証を外す印の名前を足す（既定: Public・PublicRoute・SkipAuth）
出力:
  endpoint_guards.tsv   エンドポイント1件1行。判定は「指定なし・ガードなし」「指定なし」「指定だけ（ガードなし）」「あり」「公開」
  event_subscribers.tsv `@OnEvent`の購読1件1行。suppressErrors の指定、投げ直さない catch の数
どちらも候補。全体のガード（APP_GUARD）・親クラス・独自のまとめのデコレータ（applyDecorators）・メソッドの中の検査は見ていないので、
ソースで確かめてから仕様書・台帳に書く。読めなかったデコレータがあれば件数を出し、終了コード1にする。"""
import os
import re
import sys

VERBS = ("Get", "Post", "Put", "Patch", "Delete", "All", "Head", "Options")
PERM = {"RequirePermission", "Permission", "Permissions", "Role", "Roles", "CheckPolicies", "CheckAbilities", "RequireAbility"}
PUBLIC = {"Public", "PublicRoute", "SkipAuth"}
MODS = r"(?:(?:public|private|protected|static|async|override|readonly|abstract|declare|get|set)\s+)*"


def mask(t):
    """コメントを空白に、文字列の中身を x にする（長さと改行は変えない）。（コメントだけ消した文, 文字列も消した文）を返す。"""
    code, plain, i, n = list(t), list(t), 0, len(t)
    while i < n:
        two = t[i:i + 2]
        if two in ("//", "/*"):
            e = t.find("\n", i) if two == "//" else t.find("*/", i + 2)
            e = n if e < 0 else e + (0 if two == "//" else 2)
            for j in range(i, e):
                if t[j] != "\n": code[j] = plain[j] = " "
            i = e
        elif t[i] in "'\"`":
            q, j = t[i], i + 1
            while j < n and t[j] != q and not (t[j] == "\n" and q != "`"): j += 2 if t[j] == "\\" else 1
            for k in range(i + 1, min(j, n)):
                if t[k] != "\n": plain[k] = "x"
            i = j + 1
        else: i += 1
    return "".join(code), "".join(plain)


def close(p, i):
    """開き括弧の位置から、対応する閉じ括弧の次の位置。"""
    d = 0
    for j in range(i, len(p)):
        if p[j] in "([{": d += 1
        elif p[j] in ")]}":
            d -= 1
            if d == 0: return j + 1
    return len(p)


def decorators(code, p, i):
    """位置 i から続くデコレータの並び [(名前, 引数, 位置)] と、その次の位置。"""
    out = []
    while True:
        m = re.compile(r"\s*@([\w.]+)").match(p, i)
        if not m: return out, i
        at, i, arg = p.index("@", m.start()), m.end(), ""
        g = re.compile(r"\s*\(").match(p, i)
        if g:
            e = close(p, g.end() - 1); arg = code[g.end():e - 1].strip(); i = e
        out.append((m[1], re.sub(r"\s+", " ", arg), at))


def members(code, p, i, end):
    """クラスの中身を、（デコレータ, 名前, 本体の開始, 終わり）に分ける。"""
    while i < end:
        ds, i = decorators(code, p, i)
        m = re.compile(r"\s*" + MODS + r"(\[?[\w#$]+\]?)").match(p, i)
        if not m or m.end() > end:
            i += 1
            if ds: yield ds, "?", i, i
            continue
        j, body = m.end(), None
        while j < end:
            c = p[j]
            if c in "([": j = close(p, j); continue
            if c == "{":
                e = close(p, j)
                # 戻り値の型・初期値の { } の後に本体が続くことがある
                if re.compile(r"\s*(\{|\[\]|[|&>])").match(p, e) and body is None: j = e; continue
                body = j; j = e; break
            if c == ";": j += 1; break
            j += 1
        yield ds, m[1], body if body is not None else j, j
        i = j


def classes(code, p):
    for m in re.finditer(r"\bclass\s+(\w+)", p):
        b = p.find("{", m.end())
        if b < 0: continue
        # class の前のデコレータ: 直前の文の終わりから読む
        s = max(p.rfind(";", 0, m.start()), 0)
        first = p.find("@", s, m.start())
        ds = []
        while first >= 0:
            ds, e = decorators(code, p, first)
            if re.fullmatch(r"\s*(export\s+)?(default\s+)?(abstract\s+)?", p[e:m.start()]): break
            ds = []; first = p.find("@", max(e, first + 1), m.start())
        yield m[1], ds, b + 1, close(p, b) - 1


def main():
    a, pos, i = sys.argv[1:], [], 0
    while i < len(a):
        if a[i] in ("--perm", "--public"):
            if i + 1 >= len(a): raise SystemExit(f"{a[i]} の値が無い")
            (PERM if a[i] == "--perm" else PUBLIC).update(x.strip() for x in a[i + 1].split(",") if x.strip()); i += 2
        elif a[i].startswith("--"): raise SystemExit(f"不明なオプション: {a[i]}")
        else: pos.append(a[i]); i += 1
    if len(pos) != 2 or not os.path.isdir(pos[0]): raise SystemExit(__doc__)
    src, out = pos; os.makedirs(out, exist_ok=True)
    eps, evs, seen_e, seen_v = [], [], 0, 0
    for d, ds, fs in os.walk(src):
        ds[:] = sorted(x for x in ds if x not in ("node_modules", "dist"))
        for f in sorted(fs):
            if not f.endswith((".ts", ".js")) or re.search(r"\.(spec|test|e2e-spec|d)\.", f): continue
            path = os.path.join(d, f)
            with open(path, encoding="utf-8", errors="replace") as h: t = h.read()
            if "@Controller" not in t and "@OnEvent" not in t: continue
            code, p = mask(t); rel = os.path.relpath(path, src)
            line = lambda x: p.count("\n", 0, x) + 1
            seen_v += len(re.findall(r"@OnEvent\s*\(", p))
            if re.search(r"@Controller\s*\(", p): seen_e += len(re.findall(r"@(?:" + "|".join(VERBS) + r")\s*\(", p))
            for cls, cds, b, e in classes(code, p):
                ctl = next((x for x in cds if x[0] == "Controller"), None)
                for mds, name, bs, be in members(code, p, b, e):
                    for v in [x for x in mds if x[0] == "OnEvent"]:
                        body = p[bs:be]; sil = 0
                        for c in re.finditer(r"\bcatch\s*(?:\([^)]*\))?\s*\{", body):
                            if "throw" not in body[c.end() - 1:close(body, c.end() - 1)]: sil += 1
                        for c in re.finditer(r"\.catch\s*\(", body):
                            if "throw" not in body[c.end() - 1:close(body, c.end() - 1)]: sil += 1
                        s = re.search(r"suppressErrors\s*:\s*(\w+)", v[1])
                        why = ([] if s and s[1] == "false" else ["suppressErrors: false の指定が無い（版の既定を確かめる）"]) + ([f"投げ直さない catch {sil}か所"] if sil else [])
                        evs.append((f"{rel}:{line(v[2])}", v[1].split(",")[0].strip(), f"{cls}.{name}", s[1] if s else "—", str(sil), "候補: " + "・".join(why) if why else "—"))
                    for v in [x for x in mds if x[0] in VERBS] if ctl else []:
                        g = [x[1] for x in cds if x[0] == "UseGuards"] + [x[1] for x in mds if x[0] == "UseGuards"]
                        pm = [f"{x[0]}({x[1]})" for x in cds + mds if x[0] in PERM]; pb = [x[0] for x in cds + mds if x[0] in PUBLIC]
                        judge = "公開" if pb else ("あり" if g else "指定だけ（ガードなし）") if pm else "指定なし" if g else "指定なし・ガードなし"
                        url = "/" + "/".join(x for x in (re.sub(r"['\"`]", "", ctl[1]).strip("/ "), re.sub(r"['\"`]", "", v[1]).strip("/ ")) if x)
                        eps.append((f"{rel}:{line(v[2])}", v[0].upper(), url, f"{cls}.{name}", "・".join(g) or "—", "・".join(pm) or "—", judge))
    for fn, head, rows in (("endpoint_guards.tsv", "場所\tMethod\tURL\tメソッド\tガード\t権限の指定\t判定", eps),
                           ("event_subscribers.tsv", "場所\tイベント\tメソッド\tsuppressErrors\t投げ直さないcatch\t判定", evs)):
        with open(os.path.join(out, fn), "w", encoding="utf-8") as h:
            h.write(head + "\n" + "".join("\t".join(r) + "\n" for r in rows))
    n = {}
    for r in eps: n[r[-1]] = n.get(r[-1], 0) + 1
    print(f"エンドポイント {len(eps)}件（" + "、".join(f"{k} {v}" for k, v in sorted(n.items())) + "）")
    print(f"イベントの購読 {len(evs)}件（握りつぶす候補 {sum(r[-1] != '—' for r in evs)}）")
    if (seen_e, seen_v) != (len(eps), len(evs)):
        print(f"読めなかったデコレータがある: エンドポイント {seen_e - len(eps)}件、購読 {seen_v - len(evs)}件（書き方が想定と違う。検索して目で補う）")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
