# Implementation Plan（実装計画）: [FEATURE]

**Branch**（ブランチ）: `[###-feature-name]` | **Date**: [DATE] | **Spec**: [link]

**Input**（入力）: Feature specification from `/specs/[###-feature-name]/spec.md`

**Note**（注）: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary（要約）

[Extract from feature spec: primary requirement + technical approach from research]

## Technical Context（技術の前提）

<!--
  ACTION REQUIRED: Replace the content in this section with the technical details
  for the project. The structure here is presented in advisory capacity to guide
  the iteration process.

  本プロジェクトの規約（strangler-kit-ro の改修）:
  現行システムの技術は `docs/01_現行アーキテクチャ概要.md` と `docs/02_共通機能仕様書.md` に書いてある。この節には
  「現行アーキテクチャに従う」と書き、**それと異なる点（新しく使う技術・現行の作りから外れる点）だけ**を理由とともに書く。
  入力として、spec.md の「振る舞いの変更前と変更後」の出典・「影響範囲」に挙げた現行仕様書（画面仕様書・リクエスト仕様書・テーブル定義書等）と、
  影響する単位のテスト仕様書（03_test_spec.md）を読む。
-->

**Language/Version**: [e.g., Python 3.11, Swift 5.9, Rust 1.75 or NEEDS CLARIFICATION]

**Primary Dependencies**: [e.g., FastAPI, UIKit, LLVM or NEEDS CLARIFICATION]

**Storage**: [if applicable, e.g., PostgreSQL, CoreData, files or N/A]

**Testing**: [e.g., pytest, XCTest, cargo test or NEEDS CLARIFICATION]

**Target Platform**: [e.g., Linux server, iOS 15+, WASM or NEEDS CLARIFICATION]

**Project Type**: [e.g., library/cli/web-service/mobile-app/compiler/desktop-app or NEEDS CLARIFICATION]

**Performance Goals**: [domain-specific, e.g., 1000 req/s, 10k lines/sec, 60 fps or NEEDS CLARIFICATION]

**Constraints**: [domain-specific, e.g., <200ms p95, <100MB memory, offline-capable or NEEDS CLARIFICATION]

**Scale/Scope**: [domain-specific, e.g., 10k users, 1M LOC, 50 screens or NEEDS CLARIFICATION]

## Constitution Check（憲法との適合）

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

[Gates determined based on constitution file]

<!--
  本プロジェクトの規約: constitution の全原則について、適合・N/A・逸脱を表で示す。特に次を必ず含める。
  - 正本（現行仕様書）の改訂を canon-delta.md（`docs/templates/speckit_canon_delta_template.md`から作る）に書いたか。各行が spec.md の B-xx を指し、
    `check_change.py specs/<変更>/canon-delta.md --before`が「問題なし」（B-xx を指す書き換えが無いという警告は、正本を変えない振る舞いか確かめる）か
  - canon-delta.md を書いて spec.md に無い変化（承認していない振る舞い）が見つかったら、canon-delta.md に書かずに spec.md の B-xx を足して承認を受け直したか
  - 改修の対象の単位がすべて「完了」か（「保留」の単位が影響範囲にあれば、ユーザーの確認を得たか）
  - 期待値を変えるテストが spec.md の「テストへの影響」と一致し、それ以外のテストの期待値を変えないか
  - DB のスキーマ・プロシージャを変える場合、テストの DB の基準の状態の作り直しを計画に含めたか
  - 正本が出典として行番号を引いているファイル（`<ファイル>:<行>`。インストール用SQLのような大きなファイルは特に）を変える場合、
    行数を保つ（既存の行の中で変える）か、出典を追従させるかを決めたか（行を足すと、後ろの行を引く他の単位の出典がすべてずれる）
  - データを変える操作（ボタン・リクエスト）を足す場合、既存の権限の確かめが、いつ（初回表示だけか、ポストバックごとか）、何を読んで
    （DBか、ログインのCookie・セッションか）行われるかを出典で確かめ、足す操作で確かめ直すか・拒否したときに画面に何を出すかを決めたか
  - 自動テストにしない観点の理由が、Cookieの差し替え・画面の書き換えで作れる送信でないか（作れるなら自動テストにする）。手動の手順は実機で一度試したか
  - 改修前の現行で、変えるテストが失敗することを確かめる手順を含めたか（テストの各確認が改修の効果を見分けられるか。
    改修前の失敗は最初に食い違う確認しか示さないので、後ろの確認が効くかは個別に考える）
-->

## Project Structure（構成）

### Documentation (this feature)（この改修の文書）

```text
specs/[###-feature]/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── canon-delta.md       # 正本の書き換え（本プロジェクトの規約。plan で作る。check_change.py が適用・照合する）
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)（ソース）
<!--
  本プロジェクトの規約: 改修するソースは `src/` 配下（CLAUDE.md の「改修の工程」の節。`legacy/` は元の現行ソースで
  参照専用。現行の環境への反映の方法もそこに書いてある）。変更するファイルを実際のパスで挙げる。
  画面の契約（項目・操作・メッセージ）は新しく screens.md 等を作らず、現行の画面仕様書を改訂して使う。
-->
<!--
  ACTION REQUIRED: Replace the placeholder tree below with the concrete layout
  for this feature. Delete unused options and expand the chosen structure with
  real paths (e.g., apps/admin, packages/something). The delivered plan must
  not include Option labels.
-->

```text
# [REMOVE IF UNUSED] Option 1: Single project (DEFAULT)
src/
├── models/
├── services/
├── cli/
└── lib/

tests/
├── contract/
├── integration/
└── unit/

# [REMOVE IF UNUSED] Option 2: Web application (when "frontend" + "backend" detected)
backend/
├── src/
│   ├── models/
│   ├── services/
│   └── api/
└── tests/

frontend/
├── src/
│   ├── components/
│   ├── pages/
│   └── services/
└── tests/

# [REMOVE IF UNUSED] Option 3: Mobile + API (when "iOS/Android" detected)
api/
└── [same as backend above]

ios/ or android/
└── [platform-specific structure: feature modules, UI flows, platform tests]
```

**Structure Decision**（構成の決定）: [Document the selected structure and reference the real
directories captured above]

## Complexity Tracking（逸脱の理由）

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| [e.g., 4th project] | [current need] | [why 3 projects insufficient] |
| [e.g., Repository pattern] | [specific problem] | [why direct DB access insufficient] |
