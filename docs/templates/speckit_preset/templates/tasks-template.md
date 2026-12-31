---

description: "Task list template for feature implementation"
---

# Tasks（作業一覧）: [FEATURE NAME]

**Input**（入力）: Design documents from `/specs/[###-feature-name]/`

**Prerequisites**（先に要るもの）: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**（テスト）: The examples below include test tasks. Tests are OPTIONAL - only include them if explicitly requested in the feature specification.

**Organization**（まとめ方）: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`（行の書き方）

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions（パスの決まり）

- **Single project**: `src/`, `tests/` at repository root
- **Web app**: `backend/src/`, `frontend/src/`
- **Mobile**: `api/src/`, `ios/src/` or `android/src/`
- Paths shown below assume single project - adjust based on plan.md structure

<!--
  ============================================================================
  IMPORTANT: The tasks below are SAMPLE TASKS for illustration purposes only.

  The /speckit-tasks command MUST replace these with actual tasks based on:
  - User stories from spec.md (with their priorities P1, P2, P3...)
  - Feature requirements from plan.md
  - Entities from data-model.md
  - Endpoints from contracts/

  Tasks MUST be organized by user story so each story can be:
  - Implemented independently
  - Tested independently
  - Delivered as an MVP increment

  DO NOT keep these sample tasks in the generated tasks.md file.
  ============================================================================
-->

## Phase 1: Setup (Shared Infrastructure)（準備）

**Purpose**（目的）: Project initialization and basic structure

- [ ] T001 Create project structure per implementation plan
- [ ] T002 Initialize [language] project with [framework] dependencies
- [ ] T003 [P] Configure linting and formatting tools

---

## Phase 2: Foundational (Blocking Prerequisites)（土台）

**Purpose**（目的）: Core infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

Examples of foundational tasks (adjust based on your project):

- [ ] TXXX 画面が変わる改修: **実装を環境へ反映する前に**、変わる画面の状態ごとに設定（`specs/<変更>/images/<名前>.hc.json`。書き方は`scripts/spec/gen_screen_hc.py`の冒頭）を作り、改修前の画面HCを撮る（`cd tests && node ../scripts/spec/numbered_screenshot.cjs ../specs/<変更>/images/<名前>.hc.json --phase 前`）。反映の後は撮り直せない。秘密の値・個人情報が写らないことを確かめる
- [ ] T004 Setup database schema and migrations framework
- [ ] T005 [P] Implement authentication/authorization framework
- [ ] T006 [P] Setup API routing and middleware structure
- [ ] T007 Create base models/entities that all stories depend on
- [ ] T008 Configure error handling and logging infrastructure
- [ ] T009 Setup environment configuration management

**Checkpoint**（区切り）: Foundation ready - user story implementation can now begin in parallel

---

## Phase 3: User Story 1 - [Title] (Priority: P1) 🎯 MVP（利用者の場面）

**Goal**（狙い）: [Brief description of what this story delivers]

**Independent Test**（単独で確かめる方法）: [How to verify this story works on its own]

### Tests for User Story 1 (OPTIONAL - only if tests requested) ⚠️（この場面のテスト）

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T010 [P] [US1] Contract test for [endpoint] in tests/contract/test_[name].py
- [ ] T011 [P] [US1] Integration test for [user journey] in tests/integration/test_[name].py

### Implementation for User Story 1（この場面の実装）

- [ ] T012 [P] [US1] Create [Entity1] model in src/models/[entity1].py
- [ ] T013 [P] [US1] Create [Entity2] model in src/models/[entity2].py
- [ ] T014 [US1] Implement [Service] in src/services/[service].py (depends on T012, T013)
- [ ] T015 [US1] Implement [endpoint/feature] in src/[location]/[file].py
- [ ] T016 [US1] Add validation and error handling
- [ ] T017 [US1] Add logging for user story 1 operations

**Checkpoint**（区切り）: At this point, User Story 1 should be fully functional and testable independently

---

## Phase 4: User Story 2 - [Title] (Priority: P2)（利用者の場面）

**Goal**（狙い）: [Brief description of what this story delivers]

**Independent Test**（単独で確かめる方法）: [How to verify this story works on its own]

### Tests for User Story 2 (OPTIONAL - only if tests requested) ⚠️（この場面のテスト）

- [ ] T018 [P] [US2] Contract test for [endpoint] in tests/contract/test_[name].py
- [ ] T019 [P] [US2] Integration test for [user journey] in tests/integration/test_[name].py

### Implementation for User Story 2（この場面の実装）

- [ ] T020 [P] [US2] Create [Entity] model in src/models/[entity].py
- [ ] T021 [US2] Implement [Service] in src/services/[service].py
- [ ] T022 [US2] Implement [endpoint/feature] in src/[location]/[file].py
- [ ] T023 [US2] Integrate with User Story 1 components (if needed)

**Checkpoint**（区切り）: At this point, User Stories 1 AND 2 should both work independently

---

## Phase 5: User Story 3 - [Title] (Priority: P3)（利用者の場面）

**Goal**（狙い）: [Brief description of what this story delivers]

**Independent Test**（単独で確かめる方法）: [How to verify this story works on its own]

### Tests for User Story 3 (OPTIONAL - only if tests requested) ⚠️（この場面のテスト）

- [ ] T024 [P] [US3] Contract test for [endpoint] in tests/contract/test_[name].py
- [ ] T025 [P] [US3] Integration test for [user journey] in tests/integration/test_[name].py

### Implementation for User Story 3（この場面の実装）

- [ ] T026 [P] [US3] Create [Entity] model in src/models/[entity].py
- [ ] T027 [US3] Implement [Service] in src/services/[service].py
- [ ] T028 [US3] Implement [endpoint/feature] in src/[location]/[file].py

**Checkpoint**（区切り）: All user stories should now be independently functional

---

[Add more user story phases as needed, following the same pattern]

---

## Phase N-1: 正本（現行仕様書・テスト・台帳・一覧類）への反映（本プロジェクトの規約。省略しない）

**Purpose**（目的）: 改修の完了 = 正本の更新まで（constitution・`docs/rules/modification_with_speckit.md` §3 の7〜9）。正本は 正本の書き換え.md の「変更前 / 変更後」の表のとおりに書き換え、その場で作文しない。この Phase はメインのセッションが行う（`implementer`には任せない）

- [ ] TXXX 改修したコードが読むクエリ・入力ごとに、正本の画面仕様書§9（隠れた仕様）とリクエスト仕様書§3（不正値・最終応答の一覧）の行を引き、実機で1回ずつ確かめる（テストの無い組み合わせの退行を見つける。結果を tasks.md の該当タスクに書く。`docs/rules/modification_with_speckit.md` §3.1「実装の確認の範囲」）
- [ ] TXXX 改修したコードの単体・結合のテストを書き、合格と、わざと入れた誤りで落ちることを確かめる（`docs/rules/test_density.md` §4）
- [ ] TXXX `scripts/metrics/change_size.py`で改修の規模を数え、呼び出し元の影響を`規模の判断.tsv`に書いて、再実施する単位を決める（`docs/rules/test_density.md`）
- [ ] TXXX 改修で加えた・直したテストのうち、時刻・並行（同時の操作）・再送を含むものを`--repeat-each=5`で流し、`03_test_spec.md`の実行結果に回数を書く（該当が無ければ「対象なし」。全件の実行では代わりにならない。`docs/rules/test_execution.md` §2）
- [ ] TXXX 改修で無くした振る舞いのテストは消し、`03_test_spec.md`の行は「廃止（改修NNN）」と理由を残す（テストケースの番号は使い回さない）
- [ ] TXXX 影響する範囲のテストの実行（全件が30分以内なら全件。`docs/rules/test_execution.md` §1.1。流さない単位と理由をこのタスクに書く）。改修の対象でないテストの失敗は意図しない影響として原因を調べる（期待値を直して合格させない）
- [ ] TXXX 実行の記録を渡して`規模とテスト結果.md`と`docs/改修の規模とテスト結果.md`を作る。試験密度が目標より低い警告は、テストを足すか、理由を完了の承認で示す
- [ ] TXXX 正本の書き換え.md の`<後で書く: …>`（テストの実行の結果等）を埋める
- [ ] TXXX 実機で確かめる値（基準のデータでの件数・表示等）を確かめ、画像・サンプルを撮り直す（正本の書き換え.md「影響する現行仕様」の撮り直し。spec.md「画面の変更前と変更後」の画像も差し替える）。実機と spec.md の振る舞い（B-xx）が食い違えば spec.md を直し、利用者に報告して承認を受け直す
- [ ] TXXX 画面が変わる改修: テストのデータと基準の状態を改修前と同じにして、同じ設定で改修後を撮り（`--phase 後`）、`python3 -I scripts/spec/gen_screen_hc.py specs/<変更>`で`画面HC.md`を作る（未撮影 0。「前後の画像が同じ」は理由を確かめる）。画像を開いて、変わる所が写り、ほかが変わっていないことを確かめる
- [ ] TXXX テーブルを足した改修: テーブル定義書（`docs/templates/table_definition_template.md`）と`docs/テーブル一覧.md`の行を作り、CRUD図を作り直し、基準の状態の照合（`env/legacy/baseline.tsv`）に表を足して控えを取り直す（足さないと消し残しを見落とす）。定期実行・バッチと同じく、正本の書き換えの表には出ない
- [ ] TXXX 改修で行がずれた正本の出典を洗い出す: `python3 -I scripts/spec/check_change.py specs/<変更>/正本の書き換え.md --citations --src src/<名前>`。出たものは 正本の書き換え.md に訂正の行を足す（範囲の中で行が増減したものは、ソースを読んで範囲を決める）
- [ ] TXXX research.md の判断を、単位の仕様書の「設計上の判断（改修）」に足す行が 正本の書き換え.md にあり、spec.md の B-xx の「理由・決めたこと」と食い違わないことを確かめる（無ければ足す）
- [ ] TXXX 正本に適用する: `python3 -I scripts/spec/check_change.py specs/<変更>/正本の書き換え.md --before` → `--apply` → `--after`（すべて「問題なし」。`--before`の B-xx の警告が残れば理由を tasks.md に書く）
- [ ] TXXX 適用と仕上げの後に`python3 -I scripts/spec/check_readability.py <改訂した単位のフォルダ>`を流し、警告0にする（節の全文の置き換えは、要点の折りたたみ・画面の画像・図を落とすことがある。`git diff`で消えた行も見る）
- [ ] TXXX spec.md「正本への影響（要約）」に、正本の書き換え.md の文書ごとの件数と主な中身（B-xx）を書く
- [ ] TXXX 洗い出しの漏れが無いことを確かめる: 正本の書き換え.md「影響する現行仕様」の語で`--search`し、「未対応 0」
- [ ] TXXX 改訂した正本のレビュー: `spec-reviewer` に、改訂した単位の仕様書・テスト仕様書・テストと改修後のソースの整合を確かめさせ、`04_checklist.md` に「改修 <変更ID> の確認」の節を足させる

---

## Phase N: 仕上げと取り込み

- [ ] TXXX 変更のブランチに、ソース（`src/`）・テスト・正本・specs の変更をまとめてコミットする
- [ ] TXXX quickstart.md の手順どおりに確かめられることを確認し、利用者の完了の承認を受ける
- [ ] TXXX 承認の後、利用者の指示を受けてブランチを main へ取り込む（ソース・正本・テストが同じコミットで入る）

---

## Dependencies & Execution Order（依存と実行の順）

### Phase Dependencies（フェーズの依存）

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational phase completion
  - User stories can then proceed in parallel (if staffed)
  - Or sequentially in priority order (P1 → P2 → P3)
- **Polish (Final Phase)**: Depends on all desired user stories being complete

### User Story Dependencies（場面どうしの依存）

- **User Story 1 (P1)**: Can start after Foundational (Phase 2) - No dependencies on other stories
- **User Story 2 (P2)**: Can start after Foundational (Phase 2) - May integrate with US1 but should be independently testable
- **User Story 3 (P3)**: Can start after Foundational (Phase 2) - May integrate with US1/US2 but should be independently testable

### Within Each User Story（場面の中の順）

- 本プロジェクトの規約: 各ユーザーストーリーは「テストの期待値の変更・追加（spec.md の「テストへの影響」のとおり。
  改修前の現行で失敗することを確かめる）」→「src/ の改修」→「現行の環境への反映」→「その単位のテストの実行」の順にする
- Tests (if included) MUST be written and FAIL before implementation
- Models before services
- Services before endpoints
- Core implementation before integration
- Story complete before moving to next priority

### Parallel Opportunities（並行できる作業）

- All Setup tasks marked [P] can run in parallel
- All Foundational tasks marked [P] can run in parallel (within Phase 2)
- Once Foundational phase completes, all user stories can start in parallel (if team capacity allows)
- All tests for a user story marked [P] can run in parallel
- Models within a story marked [P] can run in parallel
- Different user stories can be worked on in parallel by different team members

---

## Parallel Example: User Story 1（並行の例）

```bash
# Launch all tests for User Story 1 together (if tests requested):
Task: "Contract test for [endpoint] in tests/contract/test_[name].py"
Task: "Integration test for [user journey] in tests/integration/test_[name].py"

# Launch all models for User Story 1 together:
Task: "Create [Entity1] model in src/models/[entity1].py"
Task: "Create [Entity2] model in src/models/[entity2].py"
```

---

## Implementation Strategy（進め方）

### MVP First (User Story 1 Only)（最小の形を先に）

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Test User Story 1 independently
5. Deploy/demo if ready

### Incremental Delivery（段階的な引き渡し）

1. Complete Setup + Foundational → Foundation ready
2. Add User Story 1 → Test independently → Deploy/Demo (MVP!)
3. Add User Story 2 → Test independently → Deploy/Demo
4. Add User Story 3 → Test independently → Deploy/Demo
5. Each story adds value without breaking previous stories

### Parallel Team Strategy（並行して進める場合）

With multiple developers:

1. Team completes Setup + Foundational together
2. Once Foundational is done:
   - Developer A: User Story 1
   - Developer B: User Story 2
   - Developer C: User Story 3
3. Stories complete and integrate independently

---

## Notes（注意）

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Verify tests fail before implementing
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- Avoid: vague tasks, same file conflicts, cross-story dependencies that break independence
