# 棚卸しガイド: PHP（入口ファイル＋ページクラス＋テンプレート。EC-CUBE 2型）

> **位置づけ: 叩き台（2026-12-23、EC-CUBE 2の検証でAIが作成。実案件では未確認）。**

対象: 汎用のフレームワークを使わず、公開ディレクトリの短い入口ファイルが、別ディレクトリのページクラスを`new`して`init()`・`process()`を呼ぶ構成のPHPアプリ。
EC-CUBE 2（`html/`と`data/class/pages/`）で作った。
規模と候補の抽出は`python3 -I scripts/inventory/php_pageclass.py <legacyのルート> <出力ディレクトリ>`で行う（1秒程度）。

## 1. 規模の計測

- `cloc --exclude-dir=vendor,node_modules data html templates`で、PHPとSmartyのテンプレートを分けて数える。
- **除外する**: `data/vendor/`（Composer）、`data/module/`（同梱の外部ライブラリ）、`html/install/`（インストーラ）。含めた場合はそう書く。
- `data/class_extends/`は中身の無い継承（利用者の改造の置き場）。**改造の有無を必ず確かめる**（差分があれば、それが本番の挙動になる）。

## 2. 画面の見つけ方

- **入口**: `html/**/*.php`（`install/`を除く）。1ファイル＝1つのURL。中身は`new LC_Page_…_Ex`だけなので、クラス名で本体に対応付ける（`entries.tsv`）。
- **入口の数は画面の数ではない。** 次を分けてから数える:
  - 完了ページ・確認ページが別ファイル（`complete.php`）: 入力の画面にまとめる。
  - 処理だけの入口（ログイン処理、並び替え、削除、再注文、ダウンロード）: 呼び出し元の画面にまとめる。
  - 部品（`frontparts/bloc/`）: 1つずつ画面にせず、主に表示される画面（TOPページ）か共通部品にまとめる。
  - 機械向けの出力（API・RSS・サイトマップ）: 外部連携にする。
  - 入口の無いページクラス（基底クラス・エラー画面）: 共通の画面として画面一覧に載せる。
- **操作（mode）**: `getMode()`の`case`で分かれる。1画面の操作の数の見積りに使う。`mode`の抽出には検索条件の`case`も混ざるので、
  リクエストの一覧はリクエスト仕様書を作るときに確かめる。
- **画面名**: 管理画面はクラスの`tpl_subtitle`、公開側は`tpl_title`か、DBの初期データ（`dtb_pagelayout`）の`page_name`。
- **端末の出し分け**: 同じクラスがPC・スマートフォン・携帯電話のテンプレートを切り替える。どの端末まで対象にするかをユーザーに確認する。
  判別の処理（`SC_Display::detectDevice()`）が実際に返す値も確かめる（EC-CUBE 2.25は携帯電話を返さず、携帯電話用テンプレートは使われない）。
- **ページの追加**: 管理画面からDBに登録したページ（`user_data/`）はソースに無い。本番の`dtb_pagelayout`を確認する。
- メニュー: 管理画面は各ディレクトリの`subnavi.tpl`（テンプレートに直書き。権限による出し分けは無い）。

## 3. バッチの見つけ方

- バッチの基底クラス（`SC_Batch`）の継承と、`html/`直下・`data/`のコマンドライン用の入口。**クラスはあるが入口が無いもの**を分けて記録する。
- Composerのコマンド（`ec-cube2/cli`等）が入口になることがある。`data/vendor/bin`はソースに無いので、環境を作った後に確かめる。

## 4. 帳票の見つけ方

- CSV: 共通のヘルパー（`sfDownloadCsv(<CSVの番号>)`）の呼び出し。出力する列は**DB（`dtb_csv`）の設定**なので、本番の設定を確認する。
- PDF: `SC_Fpdf`（FPDI。雛形のPDFに重ねて書く）。
- 上の共通処理を使わない出力もある（`sendResponseCSV`、`Content-Disposition`）。`outputs.txt`と突き合わせる。

## 5. 外部連携の見つけ方

- 外へ出る呼び出し: `HTTP_Request`・`file_get_contents`＋`stream_context_create`・`Mail::factory`（`external.txt`）。相手のURLは定数（`mtb_constants`）にある。
- 外から入る呼び出し: `api/`・`rss/`・`sitemap.php`・`upgrade/`。設定の定数で無効になっていることがある（既定値を記録する）。
- 決済モジュール・プラグインは後から追加される。**本番で入っているものはソースに無い**。

## 6. DBアクセスの見つけ方

- ORMは無い。`SC_Query`の`select`・`insert`・`update`・`delete`に表名の文字列を渡す。表名が変数・メソッドの引数のことがあるため、
  直接の呼び出しだけを拾うと漏れる。**多くはヘルパー（`SC_Helper_*`）の中で更新する**ので、画面→ヘルパーの呼び出しをたどって使用単位に含める。
- DDLはDB製品ごと（`html/install/sql/create_table_*.sql`）。製品で有無が違うテーブル（採番用）がある。論理名は`COMMENT ON`（`comment_set_pgsql.sql`）から取れる。
- 採番のシーケンスはDDLに無く、インストールの処理が作る。
- **設定値もDBにある**（`mtb_constants`）。画面の動作・外部の接続先・ログの場所がこれで決まり、キャッシュのPHPファイルに書き出される。

## 7. ユーザーに確認すべきこと（ソースからは分からない）

- 本番の`data/class_extends/`・テンプレートの改造、入っているプラグイン・決済モジュール、画面から追加したページ。
- 本番の`mtb_constants`・`dtb_csv`・`dtb_baseinfo`の値、DB製品とバージョン。
- バッチを起動するcronの設定、使っている外部連携の相手。
- 対象の端末（PC・スマートフォン・携帯電話）。
