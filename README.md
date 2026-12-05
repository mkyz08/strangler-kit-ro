# 現新橋 RO（strangler-kit-ro）

レガシーWebシステムの**現行仕様書**と、**現行システムに対して実行できるテスト**を、
[Claude Code](https://claude.com/claude-code) のエージェント・SKILLを使ってAI主体で作るためのツールキットです。

[現新橋（strangler-kit）](https://github.com/mkyz08/strangler-kit)から派生したもので、本家が
「現状分析→新システムの設計→実装→現新比較」で移行まで行うのに対し、本キットは**移行を行わず**、
現行を正しく記述した仕様書と、それを現行で確かめたテストだけを作ります（RO = read only。現行を読むだけで、
作り替えない）。

作ったテストは、将来の移行・改修で「業務結果が変わっていないこと」を確かめる受け入れテストの土台になります。

## 特徴

- **詳細な現行仕様書**: 本家の設計書の章立て（画面・API・DB・バッチ・帳票・外部連携・共通基盤）を、現行の記述に向け直して
  使います。システム全体では、画面一覧・メニュー構成・全体の画面遷移、帳票一覧、共通機能仕様書（認証・セッション・権限・エラー処理・
  入力チェック・採番・監査列・排他・ログ等）、メッセージ一覧、コード値一覧、テーブル定義書、DBオブジェクト仕様書、外部連携仕様書を
  作ります。画面ごとには、画面仕様書（レイアウト・項目定義・イベント）とリクエスト仕様書（パラメータ・チェックの順序・処理内容・
  SQL・応答）を分けて書きます。すべての記述に現行ソースの出典（`ファイル:行`）を付けます。
- **仕様書をテストで確かめる**: 現行ソースから読み取った仕様書を基にテストを作り、現行システムを実際に動かして
  全件パスさせます。テストが失敗したら、仕様書の読み違い・テストの誤り・環境の問題のどれかを特定してから直します。
  現行の出力を理由も確かめずに期待値へ写して合格させることはしません（それでは仕様書の誤りが見つからないため）。
  テストで見つかった仕様書の誤りは、訂正としてテスト仕様書に記録します。
- **現行の挙動をそのまま記述する**: 現行のバグも現行の挙動として仕様書・テストに書き、`@legacy-bug`タグと台帳IDで
  区別します。ただし認可チェックの欠如のようなセキュリティ上の欠陥は、記録はしてもテストで固定しません。
- **人間承認ゲート**: 単位ごとの仕様レビュー（仕様書の完成時。未確定事項への回答を含む）と完了判定（テスト・レビューの完了時）、
  共通機能仕様書とテスト基盤のレビューは必ず人間が承認します。AIが自己判断で先に進むことはありません。
- **不明点は推測しない**: レガシーコードから意図が読み取れない場合、AIは仕様を勝手に決めず「未確定事項」として
  記録し、人間に確認を求めます。確定していない項目はテストの期待値にしません。
- **別の環境に流せるテスト**: テスト（Playwright Test + TypeScript）は、画面操作（Page Object）と業務結果の期待値を分けて
  書き、接続先は環境変数で切り替えます。移行後のシステムに流す場合は、Page Objectと接続先を差し替えれば、期待値は
  そのまま使えます。業務結果は画面の表示だけでなく、DBの値・出力ファイルの中身で確かめます。
- **現行DB・ファイル形式の隠れ仕様**: 現行DB製品固有の挙動（Oracleの空文字=NULL、照合順序による並び順等）と、
  ファイル入出力の形式（文字コード・BOM・改行・固定長の桁）を、ID付きのルール集（`docs/rules/`）で仕様書とテストの
  観点に落とし込みます。

## 構成

```
.
├── README.md
├── docs/
│   ├── templates/          ← テンプレート一式（本ツールの中核）
│   │   ├── CLAUDE.template.md              新しいプロジェクトの CLAUDE.md の雛形
│   │   ├── project_plan_template.md        全体計画書（docs/00_project_plan.md）
│   │   ├── test_foundation_template.md     テスト基盤設計書（docs/03_test_foundation.md）
│   │   ├── screen_list_template.md         画面一覧・メニュー構成・全体の画面遷移
│   │   ├── report_list_template.md         帳票一覧
│   │   ├── common_spec_template.md         共通機能仕様書（docs/02_common_spec.md）
│   │   ├── message_list_template.md        メッセージ一覧
│   │   ├── code_list_template.md           コード値一覧
│   │   ├── table_definition_template.md    テーブル定義書
│   │   ├── db_object_template.md           DBオブジェクト仕様書（ビュー・プロシージャ・トリガー等）
│   │   ├── interface_spec_template.md      外部連携仕様書
│   │   ├── current_spec_template.md        画面仕様書
│   │   ├── request_spec_template.md        リクエスト仕様書（画面が送るリクエストのサーバー側の処理）
│   │   ├── current_spec_batch_template.md  バッチ仕様書
│   │   ├── current_spec_report_template.md 帳票仕様書
│   │   ├── current_spec_common_template.md 共通部品の仕様書
│   │   ├── test_spec_template.md           テスト仕様書・現行での実行結果
│   │   ├── spec_checklist_template.md      完了チェックリスト
│   │   ├── units_inventory_template.md     仕様単位一覧・進捗管理表
│   │   ├── tables_inventory_template.md    テーブル一覧（CRUD）・DBオブジェクト一覧
│   │   ├── findings_register_template.md   課題台帳
│   │   ├── pattern_guide_template.md       パターンガイド
│   │   ├── glossary_template.md            用語集（画面のラベル・内部の名前・業務用語）
│   │   ├── handover_template.md            引き継ぎドキュメント
│   │   ├── speckit_constitution_template.md 改修用の Spec Kit constitution の案
│   │   └── speckit_change_section_template.md 改修の spec.md に足す章（変更前/変更後・影響範囲・テストへの影響）
│   └── rules/              ← ルール集
│       ├── db/             現行DB固有の挙動（common.md / oracle.md / sqlserver.md）
│       ├── file_output.md  ファイル入出力（CSV・固定長・Excel・PDF）
│       ├── inventory/      技術別の棚卸しガイド（dotnet_framework.md / php_dolibarr.md）
│       ├── scale_mode.md   規模モード（標準 / 大規模）
│       ├── approval_gates.md 承認ゲートのまとめ方
│       ├── crud_matrix.md  CRUD図
│       ├── writing_style.md 人間が読める書き方（名前に意味を添える・要点・用語集）
│       ├── modification_with_speckit.md 完成後の改修の進め方（GitHub Spec Kit）
│       └── source_graph.md 現行ソースのグラフ（graphify。試行中）
├── scripts/
│   ├── inventory/          ← 技術別の棚卸しスクリプト（dotnet.sh / php_dolibarr.sh）
│   └── spec/               ← 一覧類の生成・補助（gen_crud / gen_messages / gen_tables / check_schema / add_findings / annotate_names）
└── .claude/
    ├── agents/             ← サブエージェント（legacy-analyzer, test-engineer, spec-reviewer）
    └── skills/             ← ワークフロー（kickoff-spec, spec-common, spec-db, setup-test-env, spec-screen,
                                spec-batch, spec-report, verify-spec, handover-spec）
```

エージェント・SKILLの役割の詳細は `docs/templates/CLAUDE.template.md` を参照してください。

## 使い方

1. このリポジトリの内容（`.claude/`, `docs/templates/`, `docs/rules/`, `scripts/`）を対象プロジェクトのルートにコピーする。
2. `docs/templates/CLAUDE.template.md` をプロジェクトルートに `CLAUDE.md` として、
   `docs/templates/project_plan_template.md` を `docs/00_project_plan.md` としてコピーし、
   プロジェクト概要・利用目的を埋める。
3. 対象のレガシーソース一式を `legacy/` に配置する。
4. `/kickoff-spec` を実行し、棚卸し（仕様単位一覧・画面一覧と全体の画面遷移・帳票一覧・テーブル一覧・現行アーキテクチャ概要）を行う（Phase 1）。
   続けて `/spec-common` で共通機能仕様書・メッセージ一覧・コード値一覧・共通部品の仕様を作り（Phase 1.2）、
   `/spec-db` でテーブル定義書・DBオブジェクト仕様書を作る（Phase 1.3）。
5. `/setup-test-env` を実行し、現行の実行環境（`env/legacy/`のDocker Compose、または既存のテスト環境）と
   テスト基盤（`tests/`）を作り、現行に対して疎通テストを通す（Phase 1.5）。
6. 単位ごとに `/spec-screen <SCR-ID>`・`/spec-batch <BAT-ID>`・`/spec-report <RPT-ID>` を実行し、
   「仕様書（画面は画面仕様書＋リクエスト仕様書）→仕様レビュー→テストの作成と現行での実行→レビュー→完了判定」のサイクルを回す（Phase 2）。
7. 全単位が完了したら、`/handover-spec` を実行し、全件の再実行と引き継ぎドキュメント（`docs/04_handover.md`）の作成を行う（Phase 3）。
   テストの再実行や、移行後のシステムなど別の環境に流すときは `/verify-spec` を使う。
8. 完成後の現行システムの改修は GitHub Spec Kit で行い、改修のたびに現行仕様書とテストを更新する
   （`docs/rules/modification_with_speckit.md`。constitution の案は `handover-spec` が `docs/speckit_constitution.md` に作る）。

単位ごとの成果物:

```
docs/screens/SCR-001_ログイン/
├── 01_current_spec.md   画面仕様書（レイアウト・項目定義・イベント・メッセージ・権限による表示）
├── 02_request_spec.md   リクエスト仕様書（パラメータ・サーバー側のチェック・処理内容・DBアクセス・応答）
├── 03_test_spec.md      テスト仕様書・現行での実行結果（仕様書の項目とテストの対応、仕様書の訂正）
├── 04_checklist.md      完了チェックリスト
└── images/              現行の画面のスクリーンショット
tests/specs/screens/SCR-001_ログイン.spec.ts   テスト本体（業務結果の期待値）
tests/pages/SCR-001_ログイン.ts                画面操作（Page Object）
```

途中で作成される計画書・仕様書・進捗管理表や、対象プロジェクトのソース・テスト（`legacy/` `env/` `tests/`）は、
このツールキット自体のリポジトリには含めていません。プロジェクトごとに別リポジトリで管理してください。

## 想定対象システム

レガシーWebシステム（画面に加えて、バッチ・帳票（PDF・Excel・CSV）・外部連携を含む）。規模に応じて
「標準モード」（目安: 〜5万行・画面〜30程度）と「大規模モード」を切り替えます（`docs/rules/scale_mode.md`）。
特定の言語・フレームワークには依存しません。サーバーサイドレンダリング型のWebシステムであれば、
Controller/View/Service（またはModel）といった層構造を`legacy-analyzer`が読み解いて仕様書にします。

テストを現行で流すには、現行を動かせる環境（コンテナで再現するか、既存のテスト環境）が必要です。用意できない場合も
仕様書とテストは作れますが、テストは「未検証」になり、仕様書の誤りをテストで見つけることはできません。
