# Feature Specification（変更仕様）: [FEATURE NAME]

**Feature Branch**（ブランチ）: `[###-feature-name]`

**Created**（作成日）: [DATE]

**Status**（状態）: Draft

**Input**（入力）: User description: "$ARGUMENTS"

> **この文書の読み方**: レビューと承認はこの spec.md だけで行う（正本〈`docs/`〉を開かなくてよい）。正本の文章をどう書き換えるかは
> [正本の書き換え.md](正本の書き換え.md)（plan の段階で作る）にあり、各書き換えは下の「振る舞いの変更前と変更後」の B-xx のどれかから来ている。
> 正本と食い違わないことは `scripts/spec/check_change.py` が確かめる。

<!--
  本プロジェクトの規約（strangler-kit-ro の改修）:
  - 正本は `docs/` の現行仕様書とテスト。spec.md は「何をどう変えるか」を人が判断して承認する文書で、正本を開かずに読めるように書く。
    正本に入る文章そのもの（変更前 / 変更後の表）は 正本の書き換え.md に書く（`docs/templates/speckit_canon_delta_template.md`。plan で作る）。
  - 対象の単位は `docs/仕様単位一覧.md` で「完了」のものに限る。
  - 「今（改修前）」は現行仕様書・現行ソースを読んで書き、出典（正本の箇所）を添える（記憶や推測で書かない）。ただし引用を並べるのではなく、
    業務の言葉で要約する（`docs/rules/writing_style.md`。ID・物理名には名前・意味を添える）。
  - 下の User Scenarios・Requirements は「変更後」の挙動だけを書き、変わらない挙動は書かない。
-->

## 改修の要点 *(mandatory)*

3〜5行で、誰の・何が・どう変わるか。直す課題台帳の項目（`FND-…`。件名を添える）と、直さないと決めた関連の項目。

- 

## 振る舞いの変更前と変更後 *(mandatory)*

改修の中身はこの表がすべて。1行が1つの変化（業務の場面の単位。正本の文書・節の単位ではない）。目安は数行〜十数行。
「変わらない」と決めたことも、読み手が気にする場面なら行にする（例: 管理ログは変わらない、公開側の操作は記録しない）。
画面の文言・値の書式・境界（件数・桁・期限）は、この表か下の「画面」「データ」の節に、実際の値で書く。
コード値は「保存する値（画面の表示名）」の形で書く（例: 操作`Update`（表示`Customer updated`））。表示名だけを書くと、DBの値の期待値を読み違える。
正本の書き換え.md の書き換えの行は、必ずこの表の B-xx のどれかに対応させる（`check_change.py --before`が確かめる）。

| ID | 場面 | 今（改修前） | 改修後 | 理由・決めたこと（業務判断 BD-xxx・作りの判断） | 出典（今の挙動。正本の箇所） |
|---|---|---|---|---|---|
| B-01 | | | | | |

## 画面の変更前と変更後

画面が変わる改修だけ。変わる部分の画面イメージ（改修前の`docs/screens/<ID>/images/`、改修後は実装の後に撮って差し替える）か、
項目・ボタン・表の列を表で書く。
前後を並べた画面HCは、実装の段階で`画面HC.md`（同じフォルダ）にできる。画面に出る文言（メッセージ・ラベル・表示名）は実際の文字列で一覧にする。無ければこの節を消す。

## データの変更

DB・ファイルが変わる改修だけ。新しい・変わるテーブルの列を論理名と意味で書き、何をいつ書くかを書く（物理の定義は data-model.md）。
DBのオブジェクトの件数の増減も書く。無ければこの節を消す。

## テストへの影響 *(mandatory)*

| テストケース | 扱い（期待値を変更/追加/削除/変更なし） | 何を確かめるか・理由（B-xx） |
|---|---|---|
| | | |

- 改修の対象でないテストは「変更なし」であり、改修後もパスすること（流す範囲は`docs/rules/test_execution.md` §1.1）。
- 直す課題台帳の項目（`FND-…`）と、外す`@legacy-bug`タグ:
- 自動テストにできない観点と、その確かめ方（「送信を作る必要がある」「権限の無い利用者は画面を開けない」は理由にならないことが多い。ブラウザのCookieの差し替え・画面の書き換え〈選択肢を足す等〉で作れる送信は自動テストにする。手動にするなら、その手順を一度実機で試す）:

## Clarifications（確認した事項）

（`/speckit-clarify`が足す。業務判断は`.specify/memory/business-decisions.md`にも1行足す）

## User Scenarios & Testing *(mandatory)*（利用者の場面とテスト）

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

### User Story 1 - [Brief Title] (Priority: P1)（利用者の場面）

[Describe this user journey in plain language]

**Why this priority**（この優先度の理由）: [Explain the value and why it has this priority level]

**Independent Test**（単独で確かめる方法）: [Describe how this can be tested independently - e.g., "Can be fully tested by [specific action] and delivers [specific value]"]

**Acceptance Scenarios**（受け入れの場面）:

1. **Given** [initial state], **When** [action], **Then** [expected outcome]
2. **Given** [initial state], **When** [action], **Then** [expected outcome]

---

### User Story 2 - [Brief Title] (Priority: P2)（利用者の場面）

[Describe this user journey in plain language]

**Why this priority**（この優先度の理由）: [Explain the value and why it has this priority level]

**Independent Test**（単独で確かめる方法）: [Describe how this can be tested independently]

**Acceptance Scenarios**（受け入れの場面）:

1. **Given** [initial state], **When** [action], **Then** [expected outcome]

---

### User Story 3 - [Brief Title] (Priority: P3)（利用者の場面）

[Describe this user journey in plain language]

**Why this priority**（この優先度の理由）: [Explain the value and why it has this priority level]

**Independent Test**（単独で確かめる方法）: [Describe how this can be tested independently]

**Acceptance Scenarios**（受け入れの場面）:

1. **Given** [initial state], **When** [action], **Then** [expected outcome]

---

[Add more user stories as needed, each with an assigned priority]

### Edge Cases（境界・例外）

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right edge cases.
-->

- What happens when [boundary condition]?
- How does system handle [error scenario]?

## Requirements *(mandatory)*（要件）

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right functional requirements.
-->

### Functional Requirements（機能要件）

- **FR-001**: System MUST [specific capability, e.g., "allow users to create accounts"]
- **FR-002**: System MUST [specific capability, e.g., "validate email addresses"]
- **FR-003**: Users MUST be able to [key interaction, e.g., "reset their password"]
- **FR-004**: System MUST [data requirement, e.g., "persist user preferences"]
- **FR-005**: System MUST [behavior, e.g., "log all security events"]

*Example of marking unclear requirements:*

- **FR-006**: System MUST authenticate users via [NEEDS CLARIFICATION: auth method not specified - email/password, SSO, OAuth?]
- **FR-007**: System MUST retain user data for [NEEDS CLARIFICATION: retention period not specified]

### Key Entities *(include if feature involves data)*（主なデータ）

- **[Entity 1]**: [What it represents, key attributes without implementation]
- **[Entity 2]**: [What it represents, relationships to other entities]

## Success Criteria *(mandatory)*（成功の基準）

<!--
  ACTION REQUIRED: Define measurable success criteria.
  These must be technology-agnostic and measurable.
-->

### Measurable Outcomes（測れる結果）

- **SC-001**: [Measurable metric, e.g., "Users can complete account creation in under 2 minutes"]
- **SC-002**: [Measurable metric, e.g., "System handles 1000 concurrent users without degradation"]
- **SC-003**: [User satisfaction metric, e.g., "90% of users successfully complete primary task on first attempt"]
- **SC-004**: [Business metric, e.g., "Reduce support tickets related to [X] by 50%"]

## Assumptions（前提）

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right assumptions based on reasonable defaults
  chosen when the feature description did not specify certain details.
-->

- [Assumption about target users, e.g., "Users have stable internet connectivity"]
- [Assumption about scope boundaries, e.g., "Mobile support is out of scope for v1"]
- [Assumption about data/environment, e.g., "Existing authentication system will be reused"]
- [Dependency on existing system/service, e.g., "Requires access to the existing user profile API"]

## 影響範囲と正本への影響 *(mandatory)*

### 影響範囲

一覧類と現行ソースから調べた結果（`docs/テーブル一覧.md`のCRUD、`docs/画面一覧.md`、`docs/帳票一覧.md`、`docs/メッセージ一覧.md`、
`docs/コード値一覧.md`、`docs/02_共通機能仕様書.md`、`docs/tables/`の「値の設定元」）。一覧類はDBを変えない改修の影響（呼び出し元、同じ条件を持つ別の処理）を拾えないので、
変える箇所の名前・クエリの値・条件式で現行ソース（グラフがあれば`docs/rules/source_graph.md`）も検索する。
影響する単位に「保留」の単位が入る場合は、その単位のデグレードを検出できないことを書く。

| 調べた一覧 | 影響する単位・項目 | 影響の内容 | 対応（この改修で変える/変えない理由） |
|---|---|---|---|
| | | | |

### 正本への影響（要約）

正本の書き換えは [正本の書き換え.md](正本の書き換え.md)（plan で作る）。ここには文書ごとの件数と主な中身だけを書く（正本の書き換え.md を作った後に埋める）。

| 文書 | 件数 | 主な中身（B-xx） |
|---|---|---|
| | | |
