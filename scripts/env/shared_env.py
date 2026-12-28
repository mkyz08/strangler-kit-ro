#!/usr/bin/env python3
"""現行のテスト環境（1つのDBを共有する）を、同時に1人だけが使うようにし、使った後に基準の状態へ戻ったかを確かめる。

使い方（プロジェクトのルートで）:
  # 環境を使うコマンドを、1人ずつ動かす（ほかの人が使っていれば、誰がいつから使っているかを出して待つか止まる）
  python3 -I scripts/env/shared_env.py run --who "SCR-047 テスト" [--wait 秒] -- bash -c 'cd tests && npx playwright test --grep @SCR-047'
  python3 -I scripts/env/shared_env.py who                 # 今だれが使っているか

  # 基準の状態の控えを取る・今の状態と比べる（DB製品によらない。SQLを標準入力で受け取るコマンドを渡す）
  python3 -I scripts/env/shared_env.py baseline-save  --queries env/legacy/baseline.tsv --sql-cmd "<SQLを流すコマンド>"
  python3 -I scripts/env/shared_env.py baseline-check --queries env/legacy/baseline.tsv --sql-cmd "<SQLを流すコマンド>"

- run: 使っている間だけロックを持つ。終了コードは動かしたコマンドのもの。使用中で動かせなかったときは75。
  中断（強制終了を含む）してもロックは残らない（OSのファイルロックのため、消し忘れを手で消す必要が無い）。動かしたコマンドが背景に残したプロセスはロックを持たない。
  同じ機械の、同じプロジェクトのフォルダの中だけで効く（別の機械・別の写しから同じDBを使う場合は、--lock で同じファイルを指すか、人が決める）。
- --queries: 1行に「名前<TAB>SQL」。件数だけでなく、テストで変える設定の値、採番の現在値、目印の残り（0件）も入れる。`#`の行は飛ばす。
  パスワード・ハッシュ・キーの列は選ばない（控えに値が残る）。結果の行の順が決まらないSQLには ORDER BY を付ける。
- 名前を「参考:」で始めた行は、違っても「参考」として値を出すだけで、違う項目に数えない（使うと必ず進む採番の現在値等。黙って進むのを見落とさないため）。
- --also "名前=コマンド": SQLで見えないもの（アプリが保管する添付・ロゴのファイル等）を、コマンドの標準出力で控えて比べる。何度でも書ける。
  テストが変えるアプリの設定（環境変数で切り替える機能等）とコンテナの状態も入れる（途中で打ち切ると残る。パスワード・鍵は出さない）。
  save と check に同じものを渡す。引数が長くなるので、呼び出すスクリプトを1つ作り、疎通テストと基準を作り直すスクリプトもそれを呼ぶ（別々に書くと、項目を足したときに片方が古いまま残る）。例: --also "保管ファイル=docker compose -f env/legacy/compose.yaml exec -T app sh -c 'cd /data && find . -type f | sort'"
- 控えは --queries と同じ場所の `<名前>.expected.json`。既にあれば上書きしない（基準を作り直したときだけ --force）。
- baseline-check: 違うものを「基準」「今」で出し（複数行の結果は違う行だけ）、1つでも違えば終了コード1。復元の**前**に流す（戻した後では後始末の漏れが見えない）。
- 問い合わせには、テストを流すと必ず増える表（ログインのセッション・アクセスの記録等）を入れない（入れるなら`WHERE`で除く）。
  毎回「違う」と出ると、本当の後始末の漏れを見落とす。除いた表は`baseline.tsv`に`#`の行で理由と一緒に書く。
- --sql-cmd の例: `docker compose -f env/legacy/compose.yaml exec -T db psql -X -qAt -v ON_ERROR_STOP=1 -U <利用者> -d <DB>`。
  SQLのエラーで0以外を返す設定にする（psqlは`ON_ERROR_STOP=1`）。パスワードはコマンドの文字列に書かず、環境変数や設定ファイルで渡す。
"""
import argparse
import concurrent.futures
import difflib
import datetime
import fcntl
import hashlib
import json
import os
import shlex
import subprocess
import sys
import tempfile
import time

BUSY = 75


def project_root():
    """今のフォルダから上へ、CLAUDE.md のある所を探す（tests/ から流しても同じロックになるように）。"""
    d = cwd = os.path.realpath(os.getcwd())
    while not os.path.exists(os.path.join(d, "CLAUDE.md")):
        up = os.path.dirname(d)
        if up == d:
            return cwd
        d = up
    return d


def lock_path(a):
    if a.lock:
        return a.lock
    key = hashlib.sha256(project_root().encode()).hexdigest()[:12]
    return os.path.join(tempfile.gettempdir(), f"legacy-env-{os.getuid()}-{key}.lock")


def try_lock(f):
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except BlockingIOError:
        return False


def holder(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read().strip() or "（名前の記録なし）"
    except OSError:
        return "（名前の記録なし）"


def run(a):
    cmd = a.cmd[1:] if a.cmd[:1] == ["--"] else a.cmd
    if not cmd:
        sys.exit("動かすコマンドが無い（-- の後に書く）")
    path = lock_path(a)
    f = open(path, "a+", encoding="utf-8")
    limit = time.monotonic() + a.wait
    told = False
    while not try_lock(f):
        if time.monotonic() >= limit:
            print(f"環境は使用中: {holder(path)}。コマンドは動かしていない", file=sys.stderr)
            return BUSY
        if not told:
            print(f"環境は使用中: {holder(path)}。最大{a.wait}秒待つ", file=sys.stderr)
            told = True
        time.sleep(1)
    f.seek(0)
    f.truncate()
    f.write(f"{a.who}（{datetime.datetime.now():%Y-%m-%d %H:%M:%S}から）")
    f.flush()
    try:
        return subprocess.run(cmd).returncode
    except FileNotFoundError as e:
        print(f"コマンドを動かせない: {e}", file=sys.stderr)
        return 127
    finally:
        f.seek(0)
        f.truncate()
        f.close()


def who(a):
    path = lock_path(a)
    # テストの写しなど別のフォルダから流すと、別のロックを見て「だれも使っていない」と出る。どれを見たかを添える
    print(f"見ているロック: {a.lock or project_root()}", file=sys.stderr)
    if not os.path.exists(path):
        print("だれも使っていない")
        return 0
    with open(path, "a+", encoding="utf-8") as f:
        print("だれも使っていない" if try_lock(f) else f"使用中: {holder(path)}")
    return 0


def read_queries(path):
    out = {}
    for no, line in enumerate(open(path, encoding="utf-8").read().splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        name, sep, sql = line.partition("\t")
        if not sep or not sql.strip():
            sys.exit(f"{path}:{no} 「名前<TAB>SQL」の形でない")
        if name in out:
            sys.exit(f"{path}:{no} 名前「{name}」が重なる")
        out[name] = sql.strip()
    if not out:
        sys.exit(f"{path} に問い合わせが1つも無い")
    return out


def measure(a):
    cmd, res = shlex.split(a.sql_cmd), {}
    qs = read_queries(a.queries)
    # 1項目ごとにコマンドを起動するので、読むだけの問い合わせを少しずつ並べて流す（接続の数を増やしすぎない）
    with concurrent.futures.ThreadPoolExecutor(4) as ex:
        done = list(ex.map(lambda q: subprocess.run(cmd, input=q.rstrip(";") + ";\n", capture_output=True, text=True), qs.values()))
    for name, r in zip(qs, done):
        if r.returncode:
            sys.exit(f"「{name}」の問い合わせに失敗: {r.stderr.strip()[:400]}")
        res[name] = r.stdout.strip()
    for x in a.also:
        name, sep, c = x.partition("=")
        name = name.strip()
        if not sep or not name or not c.strip():
            sys.exit(f"--also は「名前=コマンド」の形で書く: {x}")
        if name in res:
            sys.exit(f"--also の名前「{name}」が重なる")
        try:
            r = subprocess.run(shlex.split(c), stdin=subprocess.DEVNULL, capture_output=True, text=True)
        except FileNotFoundError as e:
            sys.exit(f"「{name}」のコマンドを動かせない: {e}")
        if r.returncode:
            sys.exit(f"「{name}」のコマンドに失敗: {r.stderr.strip()[:400]}")
        res[name] = r.stdout.strip()
    return res


def expected_path(a):
    return os.path.splitext(a.queries)[0] + ".expected.json"


def baseline_save(a):
    p = expected_path(a)
    if os.path.exists(p) and not a.force:
        sys.exit(f"{p} が既にある。基準を作り直したときだけ --force")
    res = measure(a)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"{p} に{len(res)}項目を書いた")
    return 0


def show_diff(exp, now):
    """複数行の結果は違う行だけを出す（全部の行を2回出すと、違いを目で探すことになる）。"""
    e, n = exp.splitlines(), now.splitlines()
    if len(e) <= 1 and len(n) <= 1:
        return f"  基準: {exp}\n  今:   {now}"
    out, same = [], 0
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, e, n, autojunk=False).get_opcodes():
        if tag == "equal":
            same += i2 - i1
            continue
        out += [f"  基準: {x}" for x in e[i1:i2]] + [f"  今:   {x}" for x in n[j1:j2]]
    return "\n".join(out + [f"  （ほかの{same}行は同じ）"])


def baseline_check(a):
    p = expected_path(a)
    if not os.path.exists(p):
        sys.exit(f"{p} が無い。基準の状態で baseline-save を先に流す")
    exp, now = json.load(open(p, encoding="utf-8")), measure(a)
    bad = [n for n in now if n not in exp or exp[n] != now[n]]
    info = [n for n in bad if n in exp and n.startswith("参考:")]
    bad = [n for n in bad if n not in info]
    gone = [n for n in exp if n not in now]
    for n in bad:
        print(f"違う: {n}")
        print(show_diff(exp[n], now[n]) if n in exp else f"  基準: （控えに無い）\n  今:   {now[n]}")
    for n in info:
        print(f"{n}（違う項目に数えない）")
        print(show_diff(exp[n], now[n]))
    for n in gone:
        print(f"問い合わせが無くなった: {n}（控えにはある）")
    print(f"基準と同じ {len(now) - len(bad) - len(info)}項目、違う {len(bad) + len(gone)}項目" + (f"、参考の違い {len(info)}項目" if info else ""))
    return 1 if bad or gone else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="sub", required=True)
    p = sub.add_parser("run")
    p.add_argument("--who", required=True, help="担当の名前（単位IDと作業）")
    p.add_argument("--wait", type=int, default=0, help="使用中のとき待つ秒数（既定: 待たずに止まる）")
    p.add_argument("--lock")
    p.add_argument("cmd", nargs=argparse.REMAINDER)
    p.set_defaults(func=run)
    p = sub.add_parser("who")
    p.add_argument("--lock")
    p.set_defaults(func=who)
    for name, fn in (("baseline-save", baseline_save), ("baseline-check", baseline_check)):
        p = sub.add_parser(name)
        p.add_argument("--queries", required=True)
        p.add_argument("--sql-cmd", required=True)
        p.add_argument("--also", action="append", default=[], metavar="名前=コマンド", help="SQLで見えないものを、コマンドの標準出力で比べる")
        if fn is baseline_save:
            p.add_argument("--force", action="store_true")
        p.set_defaults(func=fn)
    a = ap.parse_args()
    sys.exit(a.func(a))


if __name__ == "__main__":
    main()
