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
- **現行DB・言語・ファイル形式の隠れ仕様**: 現行DB製品固有の挙動（Oracleの空文字=NULL、照合順序による並び順等）、
  言語・フレームワークの既定の挙動（VB.NETの`CInt`の偶数丸め、WebFormsのイベントの発生順等）と、ファイル入出力の形式（文字コード・BOM・改行・固定長の桁）を、ID付きのルール集（`docs/rules/`）で仕様書とテストの
  観点に落とし込みます。

## 構成

```
.
├── README.md
├── VERSION                 ← キットの版
├── CHANGELOG.md            ← 変更履歴（版ごとの変更）
├── BACKLOG.md              ← 残件（キットに追加する予定のもの）
├── LICENSE
├── docs/
│   ├── templates/          ← テンプレート一式（本ツールの中核）
│   │   ├── CLAUDE.template.md              新しいプロジェクトの CLAUDE.md の雛形
│   │   ├── project_plan_template.md        全体計画書（docs/00_全体計画書.md）
│   │   ├── test_foundation_template.md     テスト基盤設計書（docs/03_テスト基盤設計書.md）
│   │   ├── architecture_overview_template.md 現行アーキテクチャ概要（docs/01_現行アーキテクチャ概要.md）
│   │   ├── screen_list_template.md         画面一覧・メニュー構成・全体の画面遷移
│   │   ├── report_list_template.md         帳票一覧
│   │   ├── common_spec_template.md         共通機能仕様書（docs/02_共通機能仕様書.md）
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
│   │   ├── test_request_template.md        テストを作るエージェントへの依頼文
│   │   ├── spec_checklist_template.md      完了チェックリスト
│   │   ├── units_inventory_template.md     仕様単位一覧・進捗管理表
│   │   ├── inventory_request_template.md   棚卸しの調査を分担するエージェントへの依頼文
│   │   ├── tables_inventory_template.md    テーブル一覧（CRUD）・DBオブジェクト一覧
│   │   ├── findings_register_template.md   課題台帳
│   │   ├── pattern_guide_template.md       パターンガイド
│   │   ├── glossary_template.md            用語集（業務用語・画面の表示・内部の名前）
│   │   ├── handover_template.md            引き継ぎドキュメント
│   │   ├── speckit_constitution_template.md 改修につなげる場合のみ: Spec Kit constitution の案
│   │   ├── speckit_canon_delta_template.md 改修につなげる場合のみ: 改修の正本の書き換え 正本の書き換え.md（変更前/変更後・調べて変えない箇所）
│   │   ├── speckit_claude_section_template.md 改修につなげる場合のみ: CLAUDE.md に足す「改修の工程」の節
│   │   ├── speckit_implementer_agent_template.md 改修につなげる場合のみ: 実装とテストのサブエージェント implementer
│   │   ├── speckit_business_decisions_template.md 改修につなげる場合のみ: 業務判断の記録
│   │   └── speckit_preset/ 改修につなげる場合のみ: Spec Kit のプリセット（spec・plan・tasks のテンプレートと speckit-specify の実行前ガード。更新で消えない）
│   └── rules/              ← ルール集
│       ├── db/             現行DB固有の挙動（common.md / oracle.md / sqlserver.md / postgresql.md / mysql.md）
│       ├── lang/           現行の言語・フレームワーク固有の挙動（vbnet.md / aspnet_webforms.md / php.md / smarty.md / typescript.md / java.md）
│       ├── file_output.md  ファイル入出力（CSV・固定長・Excel・PDF・メール。日本語の文字コード・フォント）
│       ├── japanese_text.md 日本語の文字と日本の業務（テストに入れる日本語のデータ、消費税の端数・インボイス・和暦・締め日）
│       ├── inventory/      技術別の棚卸しガイド（dotnet_framework.md / php_dolibarr.md / php_pageclass.md / nestjs_react.md / java_spring.md）
│       ├── scale_mode.md   規模モード（標準 / 大規模）
│       ├── approval_gates.md 承認ゲートのまとめ方
│       ├── crud_matrix.md  CRUD図
│       ├── writing_style.md 人間が読める書き方（名前に意味を添える・要点・文ごとの改行・用語集）
│       ├── modification_with_speckit.md 改修につなげる場合のみ: 完成後の改修の進め方（GitHub Spec Kit）
│       ├── test_execution.md テストの実行範囲（全件は節目の1回）と安定確認（連続実行は不安定になりやすいテストだけ）
│       └── source_graph.md 現行ソースのグラフ（graphify。試行中）
├── scripts/
│   ├── setup/              ← 前提ツールの確認（check-prerequisites.sh。確認だけでインストールはしない）、案件の写しとキットの照合（check_kit_sync.py）
│   ├── inventory/          ← 技術別の棚卸しスクリプト（dotnet.sh / php_dolibarr.sh / php_pageclass.py / nestjs_react.sh＋nestjs_guards.py / java_spring.py）、候補の割り当ての点検（check_assignment.py）、調査の報告の保存（save_report.py）
│   ├── env/                ← テスト環境の共有（shared_env.py: 同時に1人だけが使うロック、基準の状態の照合）
│   ├── spec/               ← 一覧類の生成・補助（fill_table（TSVから一覧の表を作る） / gen_crud / gen_messages（文言の抽出〈DB・resx・JSON・直書き〉と、出典の行との照合） / gen_tables_dolibarr（Dolibarr型のDDL） / gen_tables_mssql＋mssql_catalog.sql（SQL Server） / gen_tables_pg＋pg_catalog.sql（PostgreSQL） / gen_tables_mysql＋mysql_catalog.sql（MySQL・MariaDB） / java_entities（JPAのエンティティとDBの列の突き合わせ） / sync_table_units（定義書の利用単位をテーブル一覧に合わせる） / check_tables（定義書と骨格の照合） / check_schema / annotate_names / split_sentences / numbered_screenshot（番号入りの画面イメージ） / check_readability（読みやすさの点検） / list_cases（値ごとに展開したテストの中身の一覧） / check_mermaid（図の点検） / check_change（改修の差分を正本に適用・照合））
│   ├── metrics/            ← 単位ごとの現行のコード量（有効行）・E2Eの件数・試験密度の表（legacy_code_and_tests.py）、改修の規模・テスト対象量・試験密度の記録（change_size.py）
│   └── ledger/             ← 台帳・一覧類の定型の追記・更新（ledger.py: 課題の採番・一括登録、単位のステータスとテスト件数、テーブル一覧、承認の記録、点検）
└── .claude/
    ├── agents/             ← サブエージェント（legacy-analyzer, test-engineer, spec-reviewer）
    └── skills/             ← ワークフロー（kickoff-spec, spec-common, spec-db, setup-test-env, spec-screen,
                                spec-batch, spec-report, verify-spec, handover-spec）
```

エージェント・SKILLの役割の詳細は `docs/templates/CLAUDE.template.md` を参照してください。

## 使い方

### 必要なもの

外部のSKILL・プラグインで必須のものはありません。次のツールが必要です。そろっているかは
`scripts/setup/check-prerequisites.sh`で確認できます（確認だけで、インストールはしません。`kickoff-spec`の最初にも流します）。

| 区分 | ツール | 用途 |
|---|---|---|
| 必須 | [Claude Code](https://claude.com/claude-code) | SKILLとサブエージェントの実行 |
| 必須 | Git、bashとGNUの`grep`・`find`（Linux・WSL・Git Bash） | 案件の管理、棚卸しスクリプト |
| 必須 | Python 3 | 一覧類の生成スクリプト（`scripts/spec/`） |
| 必須 | Node.js（LTS）とnpm | テスト（Playwright）。新しい版は環境により`libatomic`が要る |
| 必須（方式A） | DockerとDocker Compose | 現行の実行環境をコンテナで作る場合。既存のテスト環境（本番は不可）を使う場合は不要 |
| 必須 | PlaywrightのChromium | 画面のテスト（`npx playwright install chromium`） |
| 帳票がある場合 | `poppler-utils`（`pdftotext`・`pdfinfo`・`pdftoppm`）と`poppler-data` | PDF帳票の比較。`poppler-data`は日本語のPDFの文字の抽出に必要 |
| 推奨 | 日本語フォント（`fonts-noto-cjk`等） | 画面イメージ・帳票イメージの採取で日本語が豆腐（□）にならないように |
| 任意（試行中） | [graphify](docs/rules/source_graph.md)（CLIと`graphify-mcp`） | 現行ソースを探す入口（大規模モード） |
| 必須 | 対象システムのソース一式 | `legacy/`に置く |

### 全体の流れ

AIが作業し、人間は ◆ の承認ゲートで内容を確かめて承認・回答します。

```mermaid
flowchart TD
    A[準備<br/>キットのコピー・CLAUDE.md・legacy/ にソース] --> B["/kickoff-spec<br/>棚卸し・規模モード・単位一覧"]
    B --> C["/spec-common<br/>共通機能仕様書・メッセージ・コード値・用語集"]
    C --> G1{{◆ 共通機能の仕様レビュー}}
    G1 --> D["/spec-db<br/>テーブル定義書・DBオブジェクト"]
    D --> E["/setup-test-env<br/>現行の実行環境・テスト基盤"]
    E --> G2{{◆ テスト基盤レビュー}}
    G2 --> F["単位ごとのサイクル（Phase 2）<br/>/spec-screen・/spec-batch・/spec-report"]
    F -->|全単位が完了| H["/handover-spec<br/>全件の再実行・引き継ぎ"]
    H -.->|改修につなげる場合のみ| I[完成後の改修<br/>GitHub Spec Kit で仕様書とテストを更新]
```

### 単位ごとのサイクル（Phase 2）

画面・バッチ・帳票の1件ごとに、次のサイクルを回します。

```mermaid
flowchart LR
    S1[仕様書を作る<br/>legacy-analyzer] --> S2[画面イメージを採る<br/>test-engineer]
    S2 --> G1{{◆ 仕様レビュー<br/>未確定事項に回答}}
    G1 -->|差し戻し| S1
    G1 -->|承認| S3[テストを作り<br/>現行で全件パス<br/>test-engineer]
    S3 -->|仕様書の誤り| S1
    S3 --> S4[レビュー<br/>spec-reviewer]
    S4 -->|指摘| S3
    S4 --> G2{{◆ 完了判定}}
    G2 -->|承認| S5[完了<br/>一覧・台帳の更新]
```

大規模モードでは、似た単位を「パターン」（検索一覧・登録編集など）にまとめます。パターンごとに参照単位を1つ先に仕上げ、
そこから作るパターンガイド（`docs/patterns/`）に沿って残りの単位を進めます。

### 手順

**0. 準備**

1. このリポジトリの `.claude/`・`docs/templates/`・`docs/rules/`・`scripts/` を、対象プロジェクトのルートにコピーする。
   ```bash
   cp -r strangler-kit-ro/{.claude,scripts} my-project/
   mkdir -p my-project/docs && cp -r strangler-kit-ro/docs/{templates,rules} my-project/docs/
   ```
   写した版（`VERSION`）は、次の `CLAUDE.md` の「導入したキットの版」に書く。
2. 次の2つのテンプレートをコピーし、プロジェクト概要・利用目的を埋める（AIに頼んでもよい）。
   - `docs/templates/CLAUDE.template.md` → プロジェクトルートの `CLAUDE.md`
   - `docs/templates/project_plan_template.md` → `docs/00_全体計画書.md`
3. 対象のレガシーソース一式を `legacy/` に置く（AIは参照だけで、書き換えない）。
4. プロジェクトのルートで Claude Code を起動する。

**1. 全体の棚卸し（Phase 1）**: `/kickoff-spec`

- AIがソースの規模を測り、標準モードか大規模モードかを提案します。人間はそれを決め、対象範囲を絞るか（大規模の場合）も決めます。
- できるもの: 仕様単位一覧（画面・バッチ・帳票・外部連携とIDの採番）、画面一覧と全体の画面遷移、帳票一覧、テーブル一覧、
  課題台帳、現行アーキテクチャ概要。

**2. 共通の仕様（Phase 1.2〜1.3）**: `/spec-common` → `/spec-db`

- `/spec-common` は、全画面に共通する仕組みを1回だけ仕様書にします。認証・権限・エラー処理・採番・メール等で、ほかにメッセージ一覧・
  コード値一覧・共通部品の仕様・用語集を作ります。◆ 人間がレビューし、未確定事項に答えます。
- `/spec-db` は、テーブル定義書とDBオブジェクト仕様書を作ります。

**3. テストの土台（Phase 1.5）**: `/setup-test-env`

- 現行を動かす方式を決めます（Docker Compose で再現するか、既存のテスト環境か）。あわせて、テストの決めごと（データの作り方・
  ログイン・時刻・メール等の外部依存）を一覧で確認します。◆ 人間が既定値でよいか判断して承認します。
- AIが `env/legacy/`（実行環境）と `tests/`（Playwright の雛形）を作り、現行に対して疎通テストを通します。

**4. 単位ごとの仕様書とテスト（Phase 2）**: `/spec-screen SCR-001`・`/spec-batch BAT-001`・`/spec-report RPT-001`

- 上の「単位ごとのサイクル」を回します。人間がするのは2か所です。
  - ◆ 仕様レビュー: 仕様書の要点と画面イメージを見て、未確定事項に答え、承認する。
  - ◆ 完了判定: テストの件数・結果、テストで分かった仕様書の訂正、テストしなかった観点を確かめて、承認する。
- 進み具合は `docs/仕様単位一覧.md`、見つかったバグ・脆弱性は `docs/課題台帳.md`（課題台帳）で追えます。

**5. 仕上げ（Phase 3）**: `/handover-spec`

- 全単位が完了してから実行します。全件のテストを流し直し、引き継ぎドキュメント（`docs/04_引き継ぎ.md`）を作ります。
- テストの再実行や、移行後のシステムなど別の環境に流すときは `/verify-spec` を使います。

**6. 完成後の改修（改修につなげる場合のみ）**

- 本キットの対象は、現行仕様書とテストの完成までです。ここで終わる案件もあります。
- 完成後に現行システムの改修へつなげる場合は、GitHub Spec Kit で行い、改修のたびに現行仕様書とテストを更新します
  （`docs/rules/modification_with_speckit.md`。Spec Kit 以外の進め方は本キットでは扱いません）。
  constitution の案は、`handover-spec` で「改修につなげる」と答えたときだけ `docs/speckit_constitution.md` に作ります。
- 改修1件の流れ: `specify`→`clarify`→`plan`→`tasks`→`analyze`→`implement` を、利用者がコマンドを打たなくてもAIが順に進めます。
  `spec.md` には、何がどう変わるかを業務の場面ごとの「振る舞いの変更前と変更後」の表（B-01…）で書き、正本を開かずに ◆ 人間が承認します。
  正本（現行仕様書・テスト仕様書・台帳・一覧類）の文章の書き換えは、plan で `正本の書き換え.md` に書いて各行に B-xx を付け、
  実装とテストはサブエージェント `implementer` が行い、正本は `scripts/spec/check_change.py` で表のとおりに書き換えて照合します
  （その場で作文しません。B-xx に対応しない書き換えはエラーになります）。改修で決めた設計上の判断は、各仕様書の「設計上の判断（改修）」の節に残します。◆ 完了を人間が承認してから、
  ソースと正本を一緒に取り込みます。
- Spec Kit のテンプレートと実行前のガードは、プリセット（`docs/templates/speckit_preset/`）で入れるので、Spec Kit を更新しても消えません。

### 進めるときのこつ

- **AIは承認ゲートで止まります。** 内容を確かめ、「承認する」か、直してほしい点・未確定事項への回答を返してください。
- **成果物は人間が読む正本です。** 物理名・IDには意味を添え、各仕様書の冒頭に要点を置き、表示（GitHub・プレビュー）で文ごとに改行されるよう文の区切りに `<br>` を入れます（`docs/rules/writing_style.md`）。
  読みにくい点があれば遠慮なく指摘してください。ルールに足していきます。
- **長い作業は途中で区切ってよいです。** 状態は一覧類と各単位のチェックリストに残るので、新しいセッションでも続きから再開できます。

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

## キットの改善を取り込むとき

案件での検証で得た知見をキット本体（ルール集・テンプレート・SKILL・エージェント定義・スクリプト）に入れるときは、次を守ります。

- **出典は名前と言葉で書く**: 「Kartrisの検証（顧客一覧の画面）で」のように、検証した対象と画面・処理を言葉で書きます。案件の中の番号
  （単位ID・課題台帳のID・改善提案の番号）は、キットを読む人には意味が分からないので書きません。
- **案件の固有の作りを一般の挙動として書かない**: 現行のアプリが自分で作った部品・表示・関数の名前を、言語・フレームワーク・DB製品の
  挙動のように書きません。例として出すときは「例: <対象>の<名前>」と明記し、ルールの本文は一般の言葉で書きます。
- **案件の値を入れない**: 接続先・パス・ポート・利用者名・テストデータの値・案件で決めた方針（言語・規模モード等）は入れません。
  方針は「〜の場合は」という条件付きの一般のルールにします。
- **READMEも直す**: ファイル・節・スクリプトの機能を足したら、このREADMEの構成の図と手順も同じコミットで直します
  （直さないと、READMEだけが古いまま残ります）。
- **変更履歴に足す**: 同じコミットで `CHANGELOG.md` の「未リリース」の節に1行足します（追加・変更・修正・削除のどれかに分けて）。

## 版とリリース

キットの版は `VERSION` に書き、リリースのときに Git のタグ（`v1.0.0` の形）と GitHub Release を作ります。変更は `CHANGELOG.md` に記録します。
案件に導入するときは、写した版を案件の `CLAUDE.md` の「導入したキットの版」に書いてください（後でキットの改善を取り込むとき、差分を追えるように）。
キットの新しい版を案件に写した後は、案件のルートで
`python3 -I <キット>/scripts/setup/check_kit_sync.py --kit <キット>` を流し、部品ごとに「同じ・取り込み漏れ（キットの古い版のまま）・
写しで変えた・写しに無い」を確かめてから、案件の `CLAUDE.md` の版を書き換えます。

| 版 | 上げるとき |
|---|---|
| MAJOR | 案件の成果物の形が変わり、既にある案件で作り直し・移し替えが要る（テンプレートの章立て・ファイル名・テストの規約の変更等） |
| MINOR | 既にある案件がそのまま使える追加（ルール・スクリプトの機能・SKILLの手順・対応する技術） |
| PATCH | 誤記・スクリプトのバグの修正 |

リリースの手順: `CHANGELOG.md` の「未リリース」を版の番号と日付に改め、`VERSION` を書き換えてコミットし、タグを付けて push し、
その版の節を本文にして GitHub Release を作ります。

## 想定対象システム

レガシーWebシステム（画面に加えて、バッチ・帳票（PDF・Excel・CSV）・外部連携を含む）。規模に応じて
「標準モード」（目安: 〜5万行・画面〜30程度）と「大規模モード」を切り替えます（`docs/rules/scale_mode.md`）。
特定の言語・フレームワークには依存しません。サーバーで画面を組み立てる作り（サーバーサイドレンダリング）でも、画面とAPIが分かれた作り（SPA）でも、
Controller/View/Service（またはModel）といった層構造を`legacy-analyzer`が読み解いて仕様書にします。

技術別に用意しているものは次のとおりです。ルール集には叩き台のものがあります（確かめた範囲は各ファイルの冒頭）。
表に無い技術でも使えます。その場合は、棚卸しガイドとルール集の叩き台を作るかを`kickoff-spec`で確認します。

| 種類 | 対応する技術 | 場所 |
|---|---|---|
| 棚卸しガイドとスクリプト | ASP.NET（WebForms・MVC、.NET Framework。C#・VB.NET）、PHP（Dolibarr型、EC-CUBE 2型）、TypeScript（NestJS・React）、Java（Spring MVC・Thymeleaf） | `docs/rules/inventory/`、`scripts/inventory/` |
| 言語・フレームワークのルール集 | VB.NET、ASP.NET WebForms、PHP、Smarty、TypeScript、Java | `docs/rules/lang/` |
| 現行DBのルール集 | Oracle、SQL Server、PostgreSQL、MySQL（MariaDB） | `docs/rules/db/` |
| テーブル定義書の骨格の生成 | SQL Server・PostgreSQL・MySQL・MariaDB（カタログから）、Dolibarr型のDDL | `scripts/spec/` |

.NET FrameworkのシステムはWindowsでしか動かないため、テストを流す環境はWindows（既存のテスト用サーバー・VM）に用意します。

テストを現行で流すには、現行を動かせる環境（コンテナで再現するか、既存のテスト環境）が必要です。用意できない場合も
仕様書とテストは作れますが、テストは「未検証」になり、仕様書の誤りをテストで見つけることはできません。
