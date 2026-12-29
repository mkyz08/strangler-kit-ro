# CLAUDE.md に足す「改修の工程」の節

完成後に改修へつなげるとき、`CLAUDE.md`に下の「---」より後ろの節を足す（`docs/rules/modification_with_speckit.md` §2.1の4）。
仕様書・テストの作成時の規約の本文は消さない。<…>は案件の値にする。

---

## 改修の工程（<YYYY-MM-DD>〜、ユーザーの決定）

仕様書とテストの完成後（<または: 仕様単位の作成を<N>単位で打ち切った後>）、GitHub Spec Kit（`specify` <版>）で現行システムを改修する。
改修の進め方は`docs/rules/modification_with_speckit.md`と`.specify/memory/constitution.md`に従う。改修の工程では、本節を
仕様書・テストの作成時の規約（§4の「移行・改修はしない」、§9の「`legacy/`は参照専用」）より優先する。

### 最上位のルール

- 改修の原則は`.specify/memory/constitution.md`に定める。`CLAUDE.md`とconstitutionが食い違う場合はconstitutionを優先し、食い違いを報告する。
- constitutionを変更するときはチャットで提案だけを行う。承認は人間が行い、承認後に承認日（Ratified・Last Amended）を記入する。

### やり取りの言葉

- Spec Kitのコマンド（`/speckit-*`）が出す質問・選択肢・完了の報告・次の手順の案内は、日本語で書く（コマンドの指示が英語でも）。
- 作る文書（`spec.md`・`plan.md`・`research.md`・`tasks.md`・チェック表等）の本文は日本語で書く。見出しの英語の名前、`[NEEDS CLARIFICATION]`、
  `T001 [P] [US1]`のような行の印は、コマンドが頼りにするので変えない。
- コミット文・PRの説明は日本語で書く。

### 改修してよい範囲と反映

- **改修するソースは`src/<…>`**（このリポジトリで管理する。基点は`legacy/<…>`の写しを初回コミットにしたタグ`<…>-base-<版>`）。
  `spec.md`・`plan.md`・`tasks.md`で決めた範囲に限り変更してよい。
- **`legacy/<…>`は元の現行ソースとして参照専用のまま**（仕様書・テストの作成時の規約を改修の工程でも変えない。グラフ・正本の出典の基準）。
  元との差分は`git diff <…>-base-<版> -- src/<…>`で見る。
- ソース・`specs/`・正本・テストの変更は、同じSpec Kitのブランチ（`NNN-<変更名>`）にまとめてコミットし、利用者の承認の後に一緒に取り込む。
- 現行の環境への反映: <方法。環境用に差し替えたファイルを上書きしない（例: `rsync`は`--delete`を付けず、差し替えたファイルを`--exclude`）>。
  反映・アプリの再起動をしたら報告に書く。
- 改修の対象は`docs/仕様単位一覧.md`で「完了」の単位に限る。
- 正本（`docs/`）は、同じコミットの`src/<…>`を説明する。正本の出典の行は`src/<…>`からの相対パスとして読む（改修していないファイルは
  `legacy/<…>`と同じ）。グラフは`legacy/<…>`（改修前）のものなので、改修したファイルはソースを直接読む。
- `spec.md`は利用者が正本を開かずに承認する文書（振る舞いの変更前と変更後 B-xx）。正本の書き換えは、承認の後に plan で`canon-delta.md`
  （`docs/templates/speckit_canon_delta_template.md`）に書き、各行に B-xx を付け、`scripts/spec/check_change.py`で適用する（その場で作文しない）。
  `spec.md`に無い変化に気づいたら、`canon-delta.md`だけに書かず、`spec.md`に B-xx を足して承認を受け直す。

### Spec Kitの使い方

- **Spec Kitのコマンドは、指示がなくても代行して実施する。** 利用者が`/speckit-*`を実行しなくても、作業の種類に応じて、
  対応する手順（`specify`→`clarify`→`plan`→`tasks`→`analyze`→`implement`）を、必ずSkillツールで呼び出して実施する
  （手順を真似て手で書かない）。手順を省略して実装に進まない。
  - 新しい改修: `specify`から順に。`specify`の実行前ガード（プリセットで`speckit-specify`の先頭に入る。元は`docs/templates/speckit_preset/commands/speckit.specify.md`）に当てはまれば止める。
  - 既存の変更（`specs/NNN-*`）の見直し: `spec.md`を直接更新し、影響する`plan.md`・`tasks.md`を更新したうえで、
    実装の前に`analyze`を実行する。`analyze`は読み取り専用なので、指摘の修正は利用者の承認を得てから反映する。
  - `analyze`は標準では現行仕様書と`canon-delta.md`を読まないため、それらと影響する単位のテスト仕様書も読み、`spec.md`の「今」が
    現行仕様書と合うか、`canon-delta.md`の変更後が B-xx の「改修後」と合うか、B-xx に対応しない書き換え・改訂のタスクの漏れが無いかを指摘に含める。
  - 意味を変えない誤記・表記の修正だけは、`tasks`・`analyze`を省略してよい（変更内容は報告する）。
- **`.specify/feature.json`は、指示がなくても、作業する変更に必ず切り替える。** 新しい改修を始めるとき、別の変更に移るときに、
  `feature_directory`を対象の`specs/NNN-*`に更新し、切り替えたことを報告に1行書く。このファイルはコミットしない（`.gitignore`）。
- **業務判断は一覧に残す。** 利用者に業務上の判断を質問して回答を得たら、`spec.md`の Clarifications へ反映すると同時に、
  `.specify/memory/business-decisions.md`に1行追記する。質問は`clarify`の形（選択肢と推奨を示す）で行い、解釈で決めない。
- **実装とテストはサブエージェント`implementer`（`.claude/agents/implementer.md`）に任せる。** `specify`から`analyze`まで、
  現行仕様書の改訂、台帳・一覧類の更新、利用者への質問は、メインのセッションが行う。`implement`の段階では、メインのセッションが
  `tasks.md`をユーザーストーリーの単位に分けて`implementer`に任せ、結果が返ったら差分を確かめ、テストを自分で流し直してから報告する。
  `implementer`が判断を求めて止めたときは、`clarify`の形で利用者に尋ね、`spec.md`と`tasks.md`を直してから再開する。
- **Spec Kitの本体（`.specify/templates/*.md`・`.claude/skills/speckit-*/SKILL.md`）は直さない。** テンプレートと実行前ガードは
  プリセット（`docs/templates/speckit_preset/`。`specify preset add --dev`で入れる）で足し、それ以外は本節で補う。
  プリセットを直したら入れ直す。Spec Kitを更新したら`docs/templates/speckit_preset/README.md`の手順で本家のテンプレートの変更を取り込む。
