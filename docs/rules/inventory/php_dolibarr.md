# 棚卸しガイド: PHP（手続き型ページ＋モジュール記述子。Dolibarr型）

> **位置づけ: 叩き台（2026-11-28、Dolibarr検証でAIが作成。ユーザーのレビュー待ち）。**

対象: フレームワークを使わず、PHPのファイルが1つのURLになる手続き型のWebアプリケーションで、機能をモジュールの記述子
（クラス）で宣言する構成。Dolibarr（`htdocs/core/modules/mod*.class.php`）で作った。同じ構成の他のPHPアプリ（モジュール記述子が
無いもの）にも1〜5章の大半は使える。規模の計測と一覧の候補抽出は
`scripts/inventory/php_dolibarr.sh <legacyのルート> <出力ディレクトリ>`で行える（以下の観点を機械的に数える）。

## 1. 規模の計測

- 行数は`.php`を数える（`.tpl.php`を含む）。JavaScript（`.js`）・CSS（`.css.php`を含む）は別に数える。
- **除外する**: 同梱の外部ライブラリ（Dolibarrは`htdocs/includes/`。TCPDF・PHPMailer・SwiftMailer・jQuery等）、`vendor/`（Composer）、
  翻訳（`htdocs/langs/`の`.lang`）、利用者の独自モジュールの置き場（`htdocs/custom/`）、モジュールの雛形（`modulebuilder/template/`）、
  開発用の道具・ユニットテスト（`dev/`・`test/`・`build/`）。
- インストーラ（`htdocs/install/`）は行数が多い（Dolibarrで約9万行）が業務機能ではない。行数に含めるかを明記する。
- 共通部品（`htdocs/core/`）は行数の大半（Dolibarrで約27%）を占める。仕様単位ではないが、共通機能仕様書の分量の見積りに使う。
- サブシステムの分け方は、トップのディレクトリ（＝モジュール）ごとの行数とページ数（`loc_by_dir.txt`）を基にする。

## 2. 画面の見つけ方

- **ページ**: 部品のディレクトリ（`class/`・`lib/`・`tpl/`・`ajax/`・`core/modules/`・`js/`・`css/`）以外のPHPファイルが、原則1つのURL＝1画面
  （`pages.txt`）。ルーティングの定義は無い。
- ファイル名で種類がほぼ決まる（`pages_by_basename.txt`）: `list.php`（一覧）、`card.php`（詳細・新規作成・編集・状態遷移を兼ねる）、
  `index.php`（モジュールのトップ）、`document.php`（添付ファイルタブ）、`contact.php`（連絡先タブ）、`info.php`・`agenda.php`・
  `messaging.php`・`note.php`（補助タブ）、`admin/*.php`（設定画面）、`stats/*.php`（統計）。
- **`card.php`は`$action`（`create`・`edit`・`add`・`update`・`confirm_*`）で多くの操作を兼ねる。** 利用者から見て同じオブジェクトを
  扱う1画面とし、操作はリクエスト仕様書で分ける。`$action`の一覧は`grep -o "action == '[a-z_]*'"`で数えられる。
- 1つのページが`type=`・`canvas`・`mode=`の引数で別の業務画面を兼ねる場合（例: 商品とサービス、法人と個人）は、利用者の操作単位で
  分割を検討する。
- `ajax/*.php`は画面ではない（画面から呼ばれる部品のリクエスト）。呼び出し元の画面のリクエスト仕様書に書く。
- 公開ページ（`htdocs/public/`）はログイン無しで使う画面。`define('NOLOGIN', 1)`等の定数で認証を外している。
- 認証・認可: 全ページが冒頭で読む起動処理（`main.inc.php`）、ログインの方式（`core/login/functions_*.php`）、ページ冒頭の権限チェック
  （`restrictedArea(`・`accessforbidden(`・`hasRight(`）。`grep -m1`でページごとの権限チェックを一覧にできる。
  `NOLOGIN`・`NOCSRFCHECK`・`NOTOKENRENEWAL`等の定数で、ページごとに共通の検査を外していることがある（数える）。
- メニュー: PHPのコード（Dolibarrは`core/menus/standard/eldy.lib.php`）とDB（`llx_menu`。モジュール記述子の`menu`配列から登録）の両方。

## 3. バッチの見つけ方

- コマンドラインのスクリプト（Dolibarrは`scripts/`）。`php_sapi_name() == 'cli'`の検査や`$argv`で判別する。
- **アプリ内のスケジュールジョブ**: モジュール記述子の`cronjobs`配列（`'jobtype' => 'method'`はクラスのメソッド、`'command'`はOSのコマンド）。
  モジュールの有効化時にDB（`llx_cronjob`）に登録され、1本の起動スクリプト（`scripts/cron/cron_run_jobs.php`、URL起動
  `public/cron/cron_run_jobs_by_url.php`）がまとめて実行する。1ジョブ＝1バッチとして数え、起動スクリプトは共通部品にする。
- 既定で有効か（`'status' => 1`）、頻度（`frequency`・`unitfrequency`）、前提（`'test' =>`のモジュール有効の条件）を記録する。
- OSのcron（crontab）の設定はソースに無い。起動スクリプトをどの間隔で呼んでいるかはユーザーに確認する。
- 日付の基準: `dol_now('tzserver')`（実時刻＋サーバーの時差）を`$db->idate()`で整形すると、時差がもう一度足される（日本時間では+18時間になり、15時以降は翌日の日付で比べる）。`scripts/`のスクリプトに多い。基準日の計算はこの組み合わせを探して確かめる（Dolibarrの検証 BAT-008）。<br>
  画面では`dol_now('tzuserrel')`（実時刻＋利用者の時差）と入力した日付の比較を探す。日本時間の15時以降だけ「明日」の日付が未来と判定されない（Dolibarrの検証 SCR-062（請求詳細・登録編集））。<br>
  どちらかがあれば、15時の前と後の両方でテストを流す。どちらも無く、日付の判定が入力値と`dol_now()`だけなら、15時をまたぐ実行は要らない（根拠の行を`03_test_spec.md`に書く）。

## 4. 帳票の見つけ方

- 文書モデル（Dolibarrは`core/modules/<種類>/doc/pdf_*.modules.php`・`doc_generic_*_odt.modules.php`）。1ファイル＝1帳票の候補。
  既定のモデルはモジュール記述子の定数（`*_ADDON_PDF`）で分かる。利用者が設定で選べる別のモデルは、使っているかをユーザーに確認する。
- それ以外のPDF・Excel・CSVの生成: `new TCPDF`・`pdf_getInstance(`・`PhpSpreadsheet`・`fputcsv(`・`header('Content-Type: text/csv`・
  `Content-Disposition`を検索する。報告書（Dolibarrは`core/modules/rapport/`）、エクスポート形式（`core/modules/export/`）。
- 生成したファイルは保存してからダウンロードさせる構成が多い（データディレクトリ、`document.php?modulepart=`）。保存先とファイル名の
  規則を記録する。
- ODT等の雛形ファイル（`install/doctemplates/`）は、利用者が自分で用意したものが本番で使われている可能性がある。ユーザーに確認する。

## 5. 外部連携の見つけ方

- 自システムが公開するAPI: REST（Dolibarrは`api_*.class.php`、Restler）・SOAP（`webservices/server_*.php`、nusoap）。
- 外へ出る呼び出し: `curl_init`・`getURLContent(`（Dolibarrの共通関数）・`file_get_contents('http`・`SoapClient`・`ldap_connect`・`imap_open`・
  `ftp_connect`・`ssh2_connect`（`external_calls.txt`）。メール送信（Dolibarrは`CMailFile`）。
- 決済（Stripe・PayPal）、Webhook、Zapier、カレンダー（CalDAV）等の連携モジュールはモジュール記述子で列挙できる。
- 有効にしていない連携モジュールは本番で使っていない可能性が高い。本番で有効なモジュールの一覧をユーザーに確認する。

## 6. DBアクセスの見つけ方

- 接続設定: `conf/conf.php`（`$dolibarr_main_db_type`・`_host`・`_name`）。DB抽象化クラス（`core/db/`）とドライバ。
- ORMは無く、業務クラス・ページがSQLの文字列を組み立てて`$db->query()`する。テーブル名は接頭辞の変数（`MAIN_DB_PREFIX`）と連結されて
  いるので、`MAIN_DB_PREFIX."<テーブル>"`・`MAIN_DB_PREFIX.'<テーブル>'`で検索する。
- DDL: `install/mysql/tables/llx_*.sql`（1ファイル1テーブル）、`*.key.sql`（索引・外部キー）、版の移行は`install/mysql/migration/`。
  モジュールの有効化時に作るテーブル（記述子の`_load_tables()`）もこのディレクトリかモジュールの`sql/`にある。
- **複数のDB製品に対応する場合の注意**: Dolibarrでは、DDL・アプリのSQLはMySQLの構文で書かれ、PostgreSQLではドライバが実行時に変換する。
  PostgreSQLの実際のスキーマはソースに無いので、テスト環境のDBから取得して突き合わせる。PostgreSQL専用の関数・トリガーは
  `install/pgsql/functions/`。
- 追加項目（利用者がDBに列を足す仕組み。`*_extrafields`）と設定値（`llx_const`）は、本番のDBの中身で挙動が変わる。

## 7. ユーザーに確認すべきこと（ソースからは分からない）

- **本番で有効なモジュールと設定値**（`llx_const`）。同じ操作の結果がこれで変わる。
- **バッチの起動条件**: OSのcronから起動スクリプトを呼ぶ間隔、有効にしているスケジュールジョブ。
- 使っている文書モデル・ODTの雛形、帳票の利用者と重要度。
- 外部連携の相手（メールサーバー、API の利用者、決済、LDAP）。
- 追加項目（extrafields）・独自モジュール（`custom/`）の有無。
- 版（リリース版か開発版か）。本番のDB製品・バージョン・データ件数。
