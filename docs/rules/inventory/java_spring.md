# 棚卸しガイド: Java（Spring MVC / Spring Boot）＋Thymeleaf

> **位置づけ: 叩き台（2026-12-24、balakaの検証でAIが作成。人のレビュー前）。** 確かめたのはbalaka（Spring Boot 4.1・Java 25）だけ。

対象: サーバーがHTMLを組み立てる、注釈（`@Controller`・`@GetMapping`等）でルートを決めるSpringのアプリ。<br>
Struts・XMLで設定する古いSpring MVC・JSF・JSPには対応しない（ルートの見つけ方が違う。`§2`の「対応しない書き方」）。

`python3 -I scripts/inventory/java_spring.py <legacyのルート> <出力ディレクトリ> [--java src/main/java] [--res src/main/resources]`

複数のモジュール（Maven・Gradleの子プロジェクト）に分かれていれば、モジュールごとに`--java`・`--res`を変えて流す。

## 1. 規模の計測

- 総行数と、空行・コメントを除いた行数の両方が出る（`loc_packages.tsv`）。目安（`docs/rules/scale_mode.md`）は総行数で比べる。
- 数えるのは`src/main`だけ。テスト（`src/test`）、`target/`・`build/`、生成されたコード（`target/generated-sources`、MapStruct・QueryDSL・jOOQ）は除く。
- 層ごとのパッケージ（`controller`・`service`・`entity`）で分かれていると、行数からは業務の領域が分からない。サブシステムは、URLの最初の部分とメニューの分類で分ける。

## 2. 画面の見つけ方

- `routes.tsv`の「種類」で分ける: `画面`（1枚のテンプレート）・`断片`（`::`か`fragments/`。HTMX等で画面の一部だけを返す）・`データ`・`ファイル`・`転送`。
- **ルートの数は画面の数ではない**。新規・編集のGETと、検証エラーで同じ画面に戻るPOSTは、同じテンプレート（`xxx/form`）を返す。テンプレートを軸にまとめる。
- 画面を持たないPOST（承認・削除等）は、そのボタンがあるテンプレートの単位に入れる。
- 1行ずつの検索では落とすもの（スクリプトは対応済み）: クラス側の`@RequestMapping`、定数のビュー名（`return VIEW_FORM;`）、同じクラスの補助メソッド経由の戻り値、三項演算子、完全修飾の注釈。
- **対応しない書き方**: `RouterFunction`・`addViewController`（`unparsed.txt`に出る）、XMLの設定、別のクラスのメソッドが決めるビュー名（「ビュー・転送先」が`?`で始まる行）。目視で補う。
- `links_no_route.tsv`は、当たるルートが無いリンク（リンク切れの候補）。`/logout`等、フレームワークが受けるものは除いて読む。
- `unlinked_screens.tsv`は、入口（`/`・`/login`等）からリンクと転送を順にたどって着けない画面。メールのリンク・中継サーバー・外のアプリから開く画面（再設定・端末の認証・初期設定）も出るので、
  出どころを確かめて分ける。JavaScriptの変数で組み立てるリンクは追えない（「変数を含むリンクだけが当たるファイル」の欄を見る）。
- `class_refs.tsv`は、クラスごとの参照の数。業務をまたぐサービス・部品を、共通部品の一覧と突き合わせる（`spec-common`ステップ1）。
- **権限**: `routes.tsv`の「権限の場所」が`クラス`・`メソッド`・`なし`。メソッドの注釈はクラスの注釈を置き換える（`docs/rules/lang/java.md` JV-50）。
  `なし`（`no_permission.tsv`）は、フィルターの設定（`SecurityFilterChain`の`requestMatchers`）でログインが要るかを確かめてから書く。
- `unknown_authorities.tsv`は、テンプレートで使っているのにJavaに定義の無い権限の名前。誰にも表示されないメニュー・ボタンの候補。

## 3. バッチの見つけ方

- `jobs.tsv`の`Scheduled`・`ApplicationRunner`・`CommandLineRunner`・Quartz・Spring Batch（`Job`・`Tasklet`）。
- **起動時にも同じ処理が動くことがある**（`ApplicationReadyEvent`の購読。止まっていた間の分を取り戻す）。アプリを起動し直すとデータが変わるので、テスト環境の手順にも書く。
- `cron`の値は設定ファイル・環境変数で変わる（`${名前:既定}`）。タイムゾーンはJVMの設定。
- `EventListener`・`Async`はバッチではない。リクエスト仕様書の「後続の処理」に書く。

## 4. 帳票の見つけ方

- `files.tsv`の`ルート`（ファイルを返すルート）と`クラス`（PDF・Excel・CSV・ZIPのライブラリを使うクラス）を突き合わせる。
- 同じ内容のPDF・Excelは1つの帳票にまとめる。写真・添付書類のダウンロードは帳票ではない。
- **印刷用のHTML**（`…/print`のルート、`layouts/print`）は、種類が`画面`で出る。ブラウザの印刷で紙・PDFにする帳票なので落とさない。

## 5. 外部連携の見つけ方

- `external.tsv`を起点にし、`application.properties`・`@ConditionalOnProperty`で有効化の条件を確かめる。
- 呼ばれる側は、`/api/`のルートと、`no_permission.tsv`のPOST（Webhook・トークンの発行）から探す。

## 6. DBアクセスの見つけ方

- `tables.tsv`はFlywayのSQL（`db/migration/V…`）を番号順に追った最終形。エンティティ（`@Table`）の無いテーブル、テーブルの無いエンティティが、読み落としの手掛かりになる。
- 対応しない: Liquibase、Javaで書いたマイグレーション（`unparsed.txt`に出る）、`@Table`の無いエンティティ（クラス名から決まる）、`ddl-auto=create`・`update`だけの現行。
- SQLはリポジトリの`@Query`（JPQL・`nativeQuery`）、メソッドの名前（`findByStatusAndDate`）、`Specification`・`JdbcTemplate`に散らばる。メソッドの名前もSQLとして読む。

## 7. ユーザーに確認すべきこと（ソースからは分からない）

- 本番のプロファイル（`SPRING_PROFILES_ACTIVE`）と、環境変数・外の設定ファイルで上書きしている値。
- 本番のJVMのタイムゾーン・既定のロケール、アプリの台数（複数なら`@Scheduled`が台数分動く）。
- 有効にしている外部連携・機能の切り替え。
- 利用者の役割と、実際に使っている帳票。
- **配備の資料**（`deploy/`・nginx・コンテナの設定）: 認証・応答ヘッダー・回数制限・ファイルの大きさの上限は、中継サーバーの側にもあることがある。アプリのソースと合わせて読む。
