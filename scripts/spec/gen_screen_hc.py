#!/usr/bin/env python3
"""改修の画面HC（画面ハードコピー）の一覧 `画面HC.md` を作る。変わる画面を改修の前後で並べる。

使い方（リポジトリの直下で）:
  python3 -I scripts/spec/gen_screen_hc.py specs/<NNN-変更名>          # <変更>/images/*.hc.json を読み、<変更>/画面HC.md を書く
  python3 -I scripts/spec/gen_screen_hc.py --self-test

撮り方は `scripts/spec/numbered_screenshot.cjs`（tests/ で実行。1つの設定で、改修の前と後を撮る）:
  cd tests && node ../scripts/spec/numbered_screenshot.cjs ../specs/<変更>/images/<名前>.hc.json --phase 前   # 環境へ反映する前
  cd tests && node ../scripts/spec/numbered_screenshot.cjs ../specs/<変更>/images/<名前>.hc.json --phase 後   # 反映した後

設定は numbered_screenshot.cjs のもの（path・login・before・marks 等）に、一覧に出す次の項目を足す。
  "screen": "SCR-070 請求書一覧",   // 必須。画面のIDと名前
  "state":  "初期表示",             // 必須。画面の状態（初期表示・入力エラー等）
  "behavior": "B-01・B-02",         // 省略可。spec.md の振る舞い
  "note":   "支払期日の列が増える",  // 省略可。どこが変わるか
  "only":   "後"                    // 省略可。新しい画面は "後"、無くなる画面は "前"

出力の画像は `<設定の名前>_前.png`・`<設定の名前>_後.png`（設定と同じフォルダ）。
撮れていない画像があれば一覧に「未撮影」と書き、終了コード 1。
"""
import json
import sys
import tempfile
from pathlib import Path
from urllib.parse import quote


def build(change: Path):
    """(一覧の文章, 未撮影の一覧, 前後が同じ画像の一覧) を返す。"""
    images = change / "images"
    configs = sorted(images.glob("*.hc.json"))
    if not configs:
        raise SystemExit(f"設定がない: {images}/*.hc.json")
    items, missing, same = [], [], []
    for cfg_path in configs:
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        for key in ("screen", "state"):
            if not cfg.get(key):
                raise SystemExit(f"{cfg_path.name}: \"{key}\" がない")
        if cfg.get("only") not in (None, "前", "後"):
            raise SystemExit(f"{cfg_path.name}: \"only\" は \"前\" か \"後\"")
        name = cfg_path.name[: -len(".hc.json")]
        phases = [cfg["only"]] if cfg.get("only") else ["前", "後"]
        files = {p: images / f"{name}_{p}.png" for p in phases}
        missing += [f.name for f in files.values() if not f.exists()]
        identical = (len(files) == 2 and all(f.exists() for f in files.values())
                     and files["前"].read_bytes() == files["後"].read_bytes())
        if identical:
            same.append(name)
        items.append((cfg["screen"], cfg["state"], cfg, files, identical))

    items.sort(key=lambda i: (i[0], i[1]))
    cell = lambda s: str(s or "").replace("|", "\\|").replace("\n", "<br>")
    out = [f"# 画面HC（改修の前後）: {change.resolve().name}", "",
           "改修で変わる画面を、改修の前と後で並べる。`scripts/spec/gen_screen_hc.py`が作る（手で直さず、設定を直して作り直す）。", "",
           "| No | 画面 | 状態 | 振る舞い | 変わる所 |", "|---|---|---|---|---|"]
    for no, (screen, state, cfg, _, identical) in enumerate(items, 1):
        note = cfg.get("note") or ""
        if identical:
            note = f"{note}（**前後の画像が同じ**）"
        out.append(f"| {no} | {cell(screen)} | {cell(state)} | {cell(cfg.get('behavior'))} | {cell(note)} |")
    for no, (screen, state, cfg, files, _) in enumerate(items, 1):
        out += ["", f"## {no}. {screen}（{state}）", ""]
        for phase, label, absent in (("前", "改修前", "（新しい画面。改修前は無い）"), ("後", "改修後", "（無くなる画面。改修後は無い）")):
            out += [f"### {label}", ""]
            f = files.get(phase)
            if f is None:
                out.append(absent)
            elif not f.exists():
                out.append(f"**未撮影**（`images/{f.name}`）")
            else:
                out.append(f"![{screen} {state} {label}](images/{quote(f.name)})")
            out.append("")
        while out[-1] == "":
            out.pop()
    return "\n".join(out) + "\n", missing, same


def self_test():
    with tempfile.TemporaryDirectory() as d:
        images = Path(d) / "images"
        images.mkdir()
        conf = lambda **kw: json.dumps(kw, ensure_ascii=False)
        (images / "a.hc.json").write_text(conf(screen="SCR-001 一覧", state="初期表示", note="列|追加"), encoding="utf-8")
        (images / "b.hc.json").write_text(conf(screen="SCR-002 新規", state="初期表示", only="後"), encoding="utf-8")
        (images / "c.hc.json").write_text(conf(screen="SCR-003 同じ", state="初期表示"), encoding="utf-8")
        for name, data in (("a_前", b"1"), ("b_後", b"2"), ("c_前", b"3"), ("c_後", b"3")):
            (images / f"{name}.png").write_bytes(data)
        text, missing, same = build(Path(d))
        assert missing == ["a_後.png"], missing
        assert same == ["c"], same
        assert "**未撮影**（`images/a_後.png`）" in text
        assert "（新しい画面。改修前は無い）" in text
        assert "列\\|追加" in text and "前後の画像が同じ" in text
        assert f"images/{quote('a_前.png')}" in text
    print("self-test: ok")


def main(argv):
    if argv == ["--self-test"]:
        self_test()
        return 0
    if len(argv) != 1:
        print(__doc__)
        return 2
    change = Path(argv[0])
    text, missing, same = build(change)
    (change / "画面HC.md").write_text(text, encoding="utf-8")
    print(f"書いた: {change / '画面HC.md'}")
    if same:
        print(f"前後の画像が同じ: {', '.join(same)}（反映の前に撮り直していないか、変わる状態まで操作できているかを確かめる）")
    if missing:
        print(f"未撮影: {', '.join(missing)}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
