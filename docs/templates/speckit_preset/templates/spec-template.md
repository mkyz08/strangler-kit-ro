# Feature Specification: [FEATURE NAME]

**Feature Branch**: `[###-feature-name]`

**Created**: [DATE]

**Status**: Draft

**Input**: User description: "$ARGUMENTS"

## 現行仕様からの変更 *(mandatory)*

<!--
  本プロジェクトの規約（strangler-kit-ro の改修）:
  - 正本は `docs/` の現行仕様書とテスト。この spec.md は改修の差分だけを書く。
  - 「変更前」は現行仕様書の該当箇所を、ファイル名と節を添えて引用する（記憶や推測で書かない）。
  - 対象の単位は `docs/仕様単位一覧.md` で「完了」のものに限る。
  - 下の User Scenarios・Requirements は「変更後」の挙動だけを書き、変わらない挙動は書かない（現行仕様書を引く）。
-->

### 影響する現行仕様

`docs/`を語で検索して洗い出す（直す台帳ID、直すバグの言い回し、旧い文言、クエリの値・項目名、**変わる前の値・属性そのもの**（`type="text"`・件数`57/57`等）、
同じ判定の別の書き方（`≠0`・`<>0`・`!= 0`・「0でない」等）、**機能を足すときは変わる前の状態の否定の言い回し**（「〜は無い」「〜できない」「非表示」）と別の呼び方（並べ替え／並び替え／ソート）。
課題ID・部品名だけでは、確認済みのチェックリストのような別の言い回しの行を拾えない）。
「「変更前 / 変更後」のNo」の列は、変更表に行を足すたびに直す（`--before`が、Noが変更表にあり文書が合うこと、変更表のどの行もどこかから引かれていることを確かめる）。
`python3 -I scripts/spec/check_change.py <このspec.md> --search 語…`で、下の「変更前 / 変更後」のどの行も触れていない行が0になるまで足す
（一般的な語で他の単位の行が大量に出るときは、それらを見てから`--scope affected`で表に挙げた文書に絞る）。
改訂履歴の節・表が無い文書（古いテンプレートで作ったテスト仕様書等）に行を足すときは、書式の準備として節を足すことを tasks に入れる（`--before`が見出しの無さ・列の数の違いを知らせる）。
画像・サンプル等の文章でない成果物（撮り直しが要るもの）も挙げる。

| 文書 | 箇所（章・No・ID） | 種類（変更/追加/削除/撮り直し） | 「変更前 / 変更後」のNo |
|---|---|---|---|
| `docs/screens/SCR-003_<画面名>/02_request_spec.md` | `REQ-SCR-003-02` §3 No.2 | 変更 | 1 |

### 変更前 / 変更後

**正本に入る文章そのもの**を書く（要約しない。承認した差分と正本に入る文章を一致させるため）。改訂のときは
`scripts/spec/check_change.py`で、この表のとおりに正本を書き換えて照合する（`--before`・`--apply`・`--after`）。
書き方は同スクリプトの先頭の説明: セルの中の`|`は`\|`、`（削除）`・`（追加）`（文書に`（表の末尾: <見出し>）`）・`（変更なし）`（文章そのものを確かめて変えないと決めた箇所）、
同じ文章が他の行にもある台帳・一覧は文書に`（行: <ID>）`。本文の変更後には「（改訂 YYYY-MM-DD: <変更ID>）」を含め、各文書の改訂履歴の行も
`（追加）`で書く。実装・実行の後でないと書けない値（全件の実行の結果等）は`<後で書く: …>`とし、正本に適用する前に埋める。
複数行の文章・新しい節は、変更後を`（下の文章）`にして「### 変更後の文章（複数行）」の`#### No.<番号>`のコードブロックに書く（新しい節は文書に`（節の末尾: <見出し>）`）。
`plan.md`・`research.md`で決めた作りの判断（方式・上限・あえて変えなかったもの）は、単位の仕様書（`01_current_spec.md`）の「設計上の判断（改修）」の表に`（追加）`の行で足す（理由が正本に残るように）。
実装の後、`--citations --src <改修するソース>`で、改修で行がずれた正本の出典を洗い出し、訂正の行を足す。

| No | 文書 | 変更前（正本の文章） | 変更後（書き換え後の文章） |
|---|---|---|---|
| | | | |

### 変更後の文章（複数行）

変更後が`（下の文章）`の行の文章。無ければこの節を消す。

#### No.<番号>

```markdown
（正本に入る文章そのもの）
```

### 調べて変えない箇所

`--search`で当たったが、変えないと決めた行。文書と、その行に含まれる語（行の目印。その行だけに当たる語を選ぶ）を書く。
文書ごと関係が無いとき（他の単位のテーブル定義書等）は目印を`*`にする。`--citations`が「読み直す」と出した出典を読み直して変えないと決めたときは、
出典そのもの（`ProductsBLL.vb:184-201`等）を目印に書く（`--citations`がその出典を出さなくなる）。`--search`はここに書いた行を「未対応」に出さず、
`--before`・`--after`は目印が文書にまだあるかを確かめる。「変更前 / 変更後」の表に`（変更なし）`で全文を書くより短く済む
（Kartrisの改修004では、`（変更なし）`の21行をここへ移すと表が68行から47行になった）。

| 文書 | 行の目印（その行に含まれる語。`*`は文書全体） | 変えない理由 |
|---|---|---|
| | | |

### 影響範囲

一覧類と現行ソースから調べた結果（`docs/テーブル一覧.md`のCRUD、`docs/画面一覧.md`、`docs/帳票一覧.md`、`docs/メッセージ一覧.md`、
`docs/コード値一覧.md`、`docs/02_共通機能仕様書.md`、`docs/tables/`の「値の設定元」）。一覧類はDBを変えない改修の影響（呼び出し元、同じ条件を持つ別の処理）を拾えないので、
変える箇所の名前・クエリの値・条件式で現行ソース（グラフがあれば`docs/rules/source_graph.md`）も検索する。

| 調べた一覧 | 影響する単位・項目 | 影響の内容 | 対応（この改修で変える/変えない理由） |
|---|---|---|---|
| | | | |

### テストへの影響

| テストケース | 扱い（期待値を変更/追加/削除/変更なし） | 理由（「変更前 / 変更後」のNo） |
|---|---|---|
| | | |

- 改修の対象でないテストは「変更なし」であり、改修後も全件パスすること。
- 直す課題台帳の項目（`FND-…`）と、外す`@legacy-bug`タグ:

## User Scenarios & Testing *(mandatory)*

<!--
  IMPORTANT: User stories should be PRIORITIZED as user journeys ordered by importance.
  Each user story/journey must be INDEPENDENTLY TESTABLE - meaning if you implement just ONE of them,
  you should still have a viable MVP (Minimum Viable Product) that delivers value.

  Assign priorities (P1, P2, P3, etc.) to each story, where P1 is the most critical.
  Think of each story as a standalone slice of functionality that can be:
  - Developed independently
  - Tested independently
  - Deployed independently
  - Demonstrated to users independently
-->

### User Story 1 - [Brief Title] (Priority: P1)

[Describe this user journey in plain language]

**Why this priority**: [Explain the value and why it has this priority level]

**Independent Test**: [Describe how this can be tested independently - e.g., "Can be fully tested by [specific action] and delivers [specific value]"]

**Acceptance Scenarios**:

1. **Given** [initial state], **When** [action], **Then** [expected outcome]
2. **Given** [initial state], **When** [action], **Then** [expected outcome]

---

### User Story 2 - [Brief Title] (Priority: P2)

[Describe this user journey in plain language]

**Why this priority**: [Explain the value and why it has this priority level]

**Independent Test**: [Describe how this can be tested independently]

**Acceptance Scenarios**:

1. **Given** [initial state], **When** [action], **Then** [expected outcome]

---

### User Story 3 - [Brief Title] (Priority: P3)

[Describe this user journey in plain language]

**Why this priority**: [Explain the value and why it has this priority level]

**Independent Test**: [Describe how this can be tested independently]

**Acceptance Scenarios**:

1. **Given** [initial state], **When** [action], **Then** [expected outcome]

---

[Add more user stories as needed, each with an assigned priority]

### Edge Cases

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right edge cases.
-->

- What happens when [boundary condition]?
- How does system handle [error scenario]?

## Requirements *(mandatory)*

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right functional requirements.
-->

### Functional Requirements

- **FR-001**: System MUST [specific capability, e.g., "allow users to create accounts"]
- **FR-002**: System MUST [specific capability, e.g., "validate email addresses"]
- **FR-003**: Users MUST be able to [key interaction, e.g., "reset their password"]
- **FR-004**: System MUST [data requirement, e.g., "persist user preferences"]
- **FR-005**: System MUST [behavior, e.g., "log all security events"]

*Example of marking unclear requirements:*

- **FR-006**: System MUST authenticate users via [NEEDS CLARIFICATION: auth method not specified - email/password, SSO, OAuth?]
- **FR-007**: System MUST retain user data for [NEEDS CLARIFICATION: retention period not specified]

### Key Entities *(include if feature involves data)*

- **[Entity 1]**: [What it represents, key attributes without implementation]
- **[Entity 2]**: [What it represents, relationships to other entities]

## Success Criteria *(mandatory)*

<!--
  ACTION REQUIRED: Define measurable success criteria.
  These must be technology-agnostic and measurable.
-->

### Measurable Outcomes

- **SC-001**: [Measurable metric, e.g., "Users can complete account creation in under 2 minutes"]
- **SC-002**: [Measurable metric, e.g., "System handles 1000 concurrent users without degradation"]
- **SC-003**: [User satisfaction metric, e.g., "90% of users successfully complete primary task on first attempt"]
- **SC-004**: [Business metric, e.g., "Reduce support tickets related to [X] by 50%"]

## Assumptions

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right assumptions based on reasonable defaults
  chosen when the feature description did not specify certain details.
-->

- [Assumption about target users, e.g., "Users have stable internet connectivity"]
- [Assumption about scope boundaries, e.g., "Mobile support is out of scope for v1"]
- [Assumption about data/environment, e.g., "Existing authentication system will be reused"]
- [Dependency on existing system/service, e.g., "Requires access to the existing user profile API"]
