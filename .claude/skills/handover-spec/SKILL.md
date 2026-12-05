---
name: handover-spec
description: 全仕様単位の完了後に1回、仕様書とテストを使う人（移行・改修・保守の担当者）向けの引き継ぎドキュメント（docs/04_handover.md）を作成する。仕様書・テストの索引、現行の実行環境とテストの実行方法、カバー範囲と限界、課題、改修（GitHub Spec Kit）の進め方、別の環境にテストを流す方法をまとめ、Spec Kitのconstitutionの案（docs/speckit_constitution.md）を作る。
---

# handover-spec

`docs/templates/handover_template.md`に従い、`docs/04_handover.md`を作成する。本書は各種仕様書・テスト仕様書・台帳の
要約と索引であり、正本ではない（詳細は参照先を正とする）。

## 実行手順

0. **前提確認**: `docs/units_inventory.md`の全単位のステータスが「完了」または「スコープ外」であることを確認する。
   それ以外の単位があれば一覧をユーザーに示し、進めてよいか確認する（未完了のまま作る場合は、本書の§1にその旨と一覧を書く）。

1. **全件の再実行**: `verify-spec`の手順で、現行の環境に対して全件（`npx playwright test`）を流し、全件パスすることを
   確かめる。失敗があれば原因を切り分け、直してから進む（直せないものは§5に書く）。

2. **集計**: CRUD図を生成し直し（`python3 -I scripts/spec/gen_crud.py docs`）、次を集める。
   - 単位ごとの仕様書・テスト仕様書・テストファイルの場所、テストケース数、`@legacy-bug`・`@exclusive`の件数。
   - 各`03_test_spec.md`の「テストしなかった観点」（未確定・セキュリティ上の欠陥・自動化できない観点）と手動確認の手順。
   - 各仕様書に残った未確定事項。
   - 仕様書の訂正（テストで見つかった仕様書の誤り）の件数と傾向（現行ソースの読み違いが起きやすい箇所）。
   - `docs/findings_register.md`の分類ごとの件数と主要な項目。

3. **作成**: `docs/04_handover.md`を作成する。特に§9「改修の進め方」（`docs/rules/modification_with_speckit.md`）と、§4「別の環境にテストを流す方法」（移行後のシステムで使う場合に、
   Page Object・接続先・データの作り方のどこを差し替えればよいか）を具体的に書く。

3.5 **Spec Kitのconstitutionの案**: `docs/templates/speckit_constitution_template.md`から`docs/speckit_constitution.md`を作る
   （システム名、テストの実行方法、プロジェクトの規約を埋める。承認者・レビューの体制はユーザーに確認する）。

4. 作成した内容をユーザーに提示する。以降、参照先（仕様書・テスト）が更新された場合は、全文を作り直さず該当箇所だけを
   差分更新する。
