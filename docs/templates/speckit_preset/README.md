# Spec Kitのプリセット（改修用）

改修につなげる場合のみ使う。現行仕様書とテストを正本とする改修のために、Spec Kitに次を足すプリセット
（`specify preset`の仕組み。`specify` 1.5.0で確認）。Spec Kitの本体のファイル（`.specify/templates/*.md`・
`.claude/skills/speckit-*/SKILL.md`）を直さないので、Spec Kitを更新しても消えない。

| ファイル | 内容 | 方式 |
|---|---|---|
| `commands/speckit.specify.md` | `speckit-specify`の実行前ガード（既存の変更の見直し、「完了」でない単位、挙動を変えない作業では新しい`specs/NNN`を作らずに止める）と、フォルダ名に日本語名を付ける決まり（`specs/NNN-<英語>_<日本語名>`。中のファイル名は変えない）。日本の業務の確認と、日本語の`checklists/requirements.md` | 本家のコマンドの前に足す（`strategy: prepend`）。本家の本文は持たない |
| `commands/speckit.clarify.md` | 日本の業務の観点（消費税の端数・締め日と休日・和暦・全角と桁数）を質問の分類に足し、日本語で聞く | 本家のコマンドの前に足す |
| `templates/spec-template.md` | 人が正本を開かずに承認できる章（改修の要点・振る舞いの変更前と変更後 B-xx・画面・データ・テストへの影響・影響範囲）。正本の書き換えは別の`canon-delta.md`（`../speckit_canon_delta_template.md`。plan で作る） | 本家のテンプレートを丸ごと差し替える |
| `templates/plan-template.md` | 技術的な文脈は現行アーキテクチャとの差分だけ、Constitution Checkの必須の行（canon-delta.md と B-xx の対応を含む）、改修するソースは`src/` | 同上 |
| `templates/tasks-template.md` | ユーザーストーリーの中の順序と、正本への反映・取り込みのフェーズ | 同上 |
| `base/*.md` | `templates/`を作ったときの本家のテンプレート（Spec Kit 1.5.0）。本家の変更を取り込むときの共通の祖先 | — |
| `sync-templates.sh` | Spec Kitの更新後に、本家のテンプレートの変更を`templates/`に取り込む（`git merge-file`による3者の突き合わせ） | — |

テンプレートの見出しは、コマンドが英語の名前を頼りにするので、英語を残して後ろに日本語を添える（`## Requirements（要件）`）。

## 入れる

```bash
specify preset add --dev docs/templates/speckit_preset
specify preset resolve spec-template      # 3つのテンプレートが strangler-kit-ro から解決されること
specify preset resolve speckit.specify    # [prepend] strangler-kit-ro が載っていること
```

- `--dev`は中身を`.specify/presets/strangler-kit-ro/`へ**写す**。このフォルダの中身を直したら、
  `specify preset remove strangler-kit-ro`→`specify preset add --dev docs/templates/speckit_preset`で入れ直す。
- `.specify/templates/overrides/`はプリセットより優先されるので置かない（以前の版で使っていたら消す）。
- `.specify/presets/`はコミットする（SKILLはここから作られる）。

## Spec Kitを更新したとき

```bash
specify self upgrade                               # または uv tool upgrade specify-cli
specify integration upgrade claude --force         # SKILL・本体のテンプレートを新しい版にする（ガードは自動で付き直る）
docs/templates/speckit_preset/sync-templates.sh .  # 本家のテンプレートの変更を見る（書き換えない）
docs/templates/speckit_preset/sync-templates.sh . --apply
```

- 衝突が無ければ、`templates/`に取り込まれ、`base/`が新しい本家に進む。
- 衝突（こちらが書き換えた行を本家も変えた）は`<<<<<<< ours`〜`>>>>>>> upstream`の印が残る。手で直した後、
  `cp .specify/templates/<名前>.md docs/templates/speckit_preset/base/`で祖先を進める。
- その後、上の手順で入れ直し、`specify preset resolve`と`grep 実行前ガード .claude/skills/speckit-specify/SKILL.md`で確かめる。
- 新しい版で確かめたら、`preset.yml`の`version`と、この文書の「Spec Kit 1.5.0」を更新する。
