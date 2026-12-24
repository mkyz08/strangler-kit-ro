# 言語ルール: Smarty 5（EC-CUBE 2の画面出力）

> EC-CUBE 2.25.0の検証（2026-12）で作った叩き台。言語・ライブラリの挙動は、他の案件でも使える。<br>
> 代表箇所・現行のコードでの指定・テスト環境の値はEC-CUBE 2のものなので、自分の案件の値に読み替える。

接頭辞: `SM-`。現行にSmartyのテンプレート（`.tpl`）がある場合に適用する。書式は`README.md`参照。

> 叩き台（2026-12-23）。Smarty v5.8.4の本体と、現行の`SC_View.php`・`SC_Helper_SmartyEscape.php`・`data/smarty_extends/`を
> PHP 8.1で読み込んで実行し、確かめた。<br>
> EC-CUBEの画面は動かしていない。<br>
> 表の「未確認」と、SM-40・SM-41・SM-43・SM-51は、ソースを読んだだけの内容。<br>
> 他のプロジェクトで使う場合は、登録している修飾子・フィルタ・エスケープの設定が同じかを先に確かめる。

パスは`legacy/ec-cube2/`からの相対パスで、`T/`は`data/Smarty/templates/`を指す。<br>
区切り記号は`<!--{`と`}-->`（`data/class/SC_View.php:47-48`）。<br>
例の`{…}`は区切り記号を略した書き方。

## 前提: 出力の経路は2種類ある

| 経路 | 自動エスケープ | `script_escape` | 使う所 |
|---|---|---|---|
| 画面の出力（`SC_Display`経由。プレビュー等は個別に有効化） | 有効（`SMARTY_AUTO_ESCAPE`を`false`で定義すると無効） | 掛かる | 公開側・管理画面（`data/class/SC_Display.php:141-147`、`data/class/SC_View.php:142-147`） |
| Viewを直接作る出力 | **無効** | 掛かる | メール本文、RSS（`data/class/helper/SC_Helper_Mail.php:97`、`data/class/pages/rss/LC_Page_Rss_Products.php:71`） |

## 1. 出力とエスケープ

| ID | 挙動 | 仕様書への書き方 | テスト観点 |
|---|---|---|---|
| SM-10 | 画面の出力は、修飾子が無くてもHTMLの特殊文字を変換する。<br>素のSmartyの既定（変換しない）と違う。<br>例: `T/default/site_main.tpl:24`（`h`あり）、`T/default/shopping/payment.tpl:36`（修飾子なし）。<br>設定: `data/class/SC_View.php:117-133` | 「`h`が無いから生で出る」と書かない。<br>経路（上の表）を確かめる | 値に`<`・`&`・`"`を含め、画面に文字としてそのまま見える |
| SM-11 | 値に元からある実体参照（`&amp;`・`&nbsp;`）は、もう一度変換されて文字として見える。<br>`h`を2回重ねても同じ。<br>`h`・`escape`済みの出力は、互換の変換が`nofilter`を足すので1回だけになる（`data/class/helper/SC_Helper_SmartyEscape.php:421-429`）。<br>`assign`で`h`を掛けた値を後で出すと2回になる（`T/admin/products/product_class_confirm.tpl:56`。値が数値のIDなら見た目は変わらない） | HTMLや実体参照を含む値を出す項目は、文字で見えるのか、解釈されるのかを書く | `&amp;`という文字列を登録し、画面の表示が`&amp;`のまま |
| SM-12 | `nofilter`の出力は、自動エスケープも`script_escape`も掛からない。<br>例: `T/admin/home.tpl:32-33`（`$info.title`・`$info.body`）、`T/default/site_frame.tpl:52`（`$tpl_javascript`） | 生で出る項目を列挙し、値の出どころ（固定・管理者の入力・利用者の入力）を書く | HTMLのタグを含む値がタグとして解釈される（安全な装飾タグで確かめる） |
| SM-13 | `nofilter`を書かなくても生で出る出力がある（`script_escape`は掛かる）: `nl2br`・`nl2br_html`で終わる（`h`なし）、`sfGetChecked`等の固定の文字列を返す修飾子、`tpl_onload`・`tpl_javascript`・`tpl_strnavi`・`tpl_error`・`GLOBAL_ERR`・`tpl_bread_crumbs`等の決まった変数（`data/class/helper/SC_Helper_SmartyEscape.php:106-168`、`482-488`）。<br>`h`を伴う`h\|nl2br`は変換してから改行する | `\|nl2br`だけの出力は「HTMLをそのまま解釈する」と書く | `<b>x</b>`と改行を含む値で、太字になるか文字で見えるか |
| SM-14 | 名前が`arrErr`の変数と、名前に`err`・`msg`・`mess`を含む変数は、修飾子が無ければ、変換した後に`<br>`だけを戻す（`SC_Helper_SmartyEscape.php:134`、`534-601`、`946-951`）。<br>例: `T/default/products/detail.tpl:252`、`T/default/shopping/payment.tpl:141`。<br>名前で決まるので、エラーでない変数も対象になる | 複数のエラー文言は改行して出ることを書く | 2件のエラーが2行になる。<br>文言に入力値が入る場合は、`<`が文字で見える |
| SM-15 | `script_escape`は変換より**先**に、生の値に掛かる（修飾子の無い出力）。<br>`h`のある出力では`h`の**後**に掛かるため、`<script>`やイベント属性の形は文字のまま見え、`javascript:`だけが`#script escaped#`になる。<br>メール本文にも掛かる（`data/smarty_extends/modifier.script_escape.php:19-50`、`data/class/SC_View.php:93`、`SC_Helper_SmartyEscape.php:401-405`） | 置き換わる文字列は、出力の書き方（`h`の有無）とあわせて書く | `javascript:`と`<script>`の両方を含む値で、画面とメール本文の表示を確かめる |
| SM-16 | `<script>`要素の中の、修飾子が無い（または`default`だけの）出力は、JavaScriptの文字列向けに`\x27`等へ置き換える。<br>`h`を付けた出力は実体参照になり、JavaScriptの文字列に`&#039;`等がそのまま入る。<br>引用符の無い位置に`null`を出すと空になり、構文が壊れる（`SC_Helper_SmartyEscape.php:579-586`、`963-985`）。<br>例: `T/default/shopping/payment.tpl:36` | 画面の動きが使う値と、その置き方（引用符の中か）を書く | `'`・`\`・改行を含む値で、ボタン等の動きが壊れない |
| SM-17 | `onclick`等の**属性の中**のJavaScriptは、SM-16の対象外。<br>`'<!--{$x\|h}-->'`は、ブラウザが`&#039;`を`'`に戻してから実行するため、`'`を含む値で構文が壊れる（ブラウザでの動きは未確認）。<br>例: `T/admin/system/bkup.tpl:89`（`h`だけ）。<br>`escape:'javascript'`を重ねた例: `T/admin/order/product_select.tpl:233` | 属性のJavaScriptに値を埋める操作は、`escape:'javascript'`の有無を書く | `'`を含む名前の行で、その操作（削除・選択）が動く。<br>動かなければ現行のバグとして扱う |

## 2. 値の表示

| ID | 挙動 | 仕様書への書き方 | テスト観点 |
|---|---|---|---|
| SM-20 | 未定義の変数・無いキー・`null`・`false`は空、`true`は`1`、`0`は`0`と出る。<br>配列をそのまま出すと`Array`になる（警告をログに書く）。<br>未定義の変数・無いキー・`null`のプロパティは、警告もログも出ない（`data/class/SC_View.php:92`）。<br>修飾子の中のPHPの警告はログに書くだけで、画面は続く（`data/class/helper/SC_Helper_HandleError.php:125-134`） | 表示が空になる条件を書く。<br>変数名の誤りも空になるだけなので、テンプレートの名前とPHPの代入を突き合わせる | 値が無いデータで、欄が空か代わりの文言か。<br>値があるデータで、空でないこと |
| SM-21 | `default`は`null`と空文字だけを代替値にする。<br>`0`・`"0"`・`false`はそのまま（`false`は空に見える）。<br>例: `T/default/forgot/index.tpl:39`（入力が空なら`$tpl_login_email`） | 代替値が出る条件を「未設定か空文字」と書く | 空文字と`0`の両方 |
| SM-22 | `n2s`は`number_format((float)値)`で、小数は0桁（四捨五入）、3桁区切り。<br>`null`・空・文字は`0`、`"1,234"`は`1`、`"12abc"`は`12`になる（`data/smarty_extends/modifier.n2s.php:19-41`）。<br>`n2s`の後の`default:0`は効かない（`T/default/frontparts/bloc/login_header.tpl:84`）。<br>例: `T/admin/order/edit.tpl:353` | 金額・ポイントの欄は「値が無いと`0`」と書く。<br>区切り済みの値を通していないか確かめる | `null`、`0`、1000以上、小数のある値 |
| SM-23 | `date_format`は、`null`・空・`0000-00-00`なら空。<br>**日付として読めない文字列は現在日時**になる。<br>`2026-02-30`は`2026/03/02`に繰り上がる。<br>時差の付いた値はPHPのタイムゾーンに直す。<br>例: `T/default/mypage/history.tpl:32`、`T/admin/order/index.tpl:383`（`default:"未発送"`と併用） | 空のときの表示を書く。<br>読めない値が入り得る項目（入力し直しの画面等）は未確定事項にする | 日付が空のデータ。<br>日時の期待値はDBの値から`Asia/Tokyo`で作る |
| SM-24 | `date_format`の書式は、`%`があれば`strftime`、無ければ`date`の記号として読む。<br>両方が現行にある（`T/sphone/frontparts/bloc/news.tpl:31`は`%Y年 %m月 %d日`、`T/default/mypage/index.tpl:61`は`Y/m/d H:i`）。<br>PHP 8.1で`strftime`は非推奨だが動く（PHP 9で無くなる） | 画面ごとの表示の形を実際の見た目で書く（端末で違う） | PCとスマートフォンの両方で形を確かめる |
| SM-25 | `nl2br`は改行の前に`<br />`を足す。<br>`nl2br_html`は、行がタグで終わるときは足さない（`data/smarty_extends/modifier.nl2br_html.php:21-42`）。<br>例: `T/admin/order/edit.tpl:347` | HTMLを許す項目は、どちらの修飾子かを書く | 改行を含む値、行末がタグの値 |
| SM-26 | `truncate:N`は文字数（マルチバイト対応）で数え、`...`を含めて`N`文字以内にする。<br>空白があると、その手前の語の切れ目で切る。<br>例: `T/default/rss/index.tpl:41`、`T/admin/customer/index.tpl:147` | 省略する桁数と`...`を書く | N文字ちょうどとN+1文字（全角） |
| SM-27 | `sfCutString:N`は、第2引数が`false`なら文字数、省略か`true`なら**バイト数**。<br>`N+1`文字（バイトは`N+2`）以下は切らず、超えると先頭`N`に`...`を足す。<br>バイト指定で全角の途中を切ると、画面の出力では欄全体が空になる（`data/class/util/SC_Utils.php:1030-1076`）。<br>画面のテンプレートで全角が入り得る箇所は`false`指定（`T/admin/products/category_tree_fork.tpl:35`）、バイト指定は日時の欄（`T/admin/system/bkup.tpl:88`） | 切る条件を「`N+1`文字を超えたら」と書く | `N+1`文字は切れず、`N+2`文字で切れる |

## 3. 条件・繰り返し・変数

| ID | 挙動 | 仕様書への書き方 | テスト観点 |
|---|---|---|---|
| SM-30 | `{if}`の比較はPHPの比較。<br>`null == ""`は真、`null == 0`は真、`0 == ""`と`"abc" == 0`は偽（PHP 8）、`"1" == "1.0"`は真。<br>文字列`"0"`と空の配列は偽。<br>例: `T/default/mypage/history.tpl:88`、`T/default/products/detail.tpl:248`（`===`。型が違うと偽） | 表示の条件は、比べる値の型（DBから来る文字列か数値か）を確かめて書く | `null`・空・`0`で出し分けを確かめる |
| SM-31 | `count($x)`・`$x\|@count`は、`null`と空文字で`0`、配列でない値で`1`。<br>例: `T/default/cart/index.tpl:68`、`T/default/mail_templates/order_mail.tpl:93`。<br>`strlen`はバイト数（全角1文字=3）で、`null`は0（`T/admin/order/index.tpl:391`は`>= 1`の空判定） | 「2件以上のときだけ出る」等の件数の条件を書く | 1件と2件 |
| SM-32 | `foreach`は、空の配列・`null`で`foreachelse`を出す（`T/sphone/products/list.tpl:114`）。<br>`$smarty.foreach.<名前>.first`・`last`・`iteration`（1始まり）・`index`（0始まり）は`name=`を付けた繰り返しで使う（`T/default/products/list.tpl:126`、`T/default/cart/index.tpl:44`） | 0件の表示、先頭・末尾だけの表示を書く | 0件・1件・複数件 |
| SM-33 | `section`は添字`0,1,2…`で回す。<br>配列のキーが連番でないと中身が空になる。<br>`max=`で件数を打ち切る（`T/sphone/frontparts/bloc/news.tpl:27`は3件、`T/sphone/mypage/index.tpl:51`は`$dispNumber`件）。<br>0件は`sectionelse`（`T/admin/order/product_select.tpl:236`） | 端末ごとの表示件数の上限を書く | 上限+1件のデータ。<br>途中の行を削除した後の表示 |
| SM-34 | `include`した子は親の変数を読める。<br>子の中の`assign`と、`include`の引数は親に戻らない。<br>例: `T/default/site_main.tpl:42`（`items=`を渡す） | ブロックや部品が使う変数の出どころを書く | — |
| SM-35 | `include`の`file=`が空・存在しないと例外になり、画面全体がシステムエラーになる（例外になることは実行で確認。画面は未確認。）。<br>例: `T/default/site_main.tpl:42`（DBから決まるパス） | レイアウトやブロックの設定でパスが変わる画面は、その設定を前提条件に書く | 初期データの配置で表示できる |

## 4. EC-CUBE独自の修飾子・関数・フィルタ

| ID | 挙動 | 仕様書への書き方 | テスト観点 |
|---|---|---|---|
| SM-40 | `sfCalcIncTax:税率:端数処理`は税込の金額を返す（計算は）。<br>数量を掛けてから丸めるのではなく、テンプレートの式の順で計算する（`T/admin/order/edit.tpl:432`、`437`は税込単価×数量） | 単価と小計の計算の順をテンプレートの式どおりに書く | 端数が出る単価で数量2以上 |
| SM-41 | `sfNoImageMainList`は、ファイル名が空か`/`で終わるとき`noimage_main_list.jpg`にする（`data/class/util/SC_Utils.php:1504-1511`。`T/admin/products/index.tpl:246`）。<br>ファイルの有無は見ない | 画像が無いときの表示を書く | 画像の無い商品 |
| SM-42 | `html_options`・`html_radios`・`html_checkboxes`は、表示名をHTML変換する（元からの実体参照はそのまま）。<br>`script_escape`は掛からない。<br>`selected`が`null`・空文字なら、キー`0`の項目は選ばれない。<br>例: `T/default/frontparts/form_personal_input.tpl:80`（`default`で初期値）、`118` | 選択肢の出どころと初期選択を書く | 未入力の初期表示で何が選ばれているか。<br>値`0`の選択肢の再表示 |
| SM-43 | コンパイル前の互換の置換で、`include_php`→`include_php_ex`等を読み替える（`data/class/SC_View.php:358-364`）。<br>`include_php_ex`はPHPのブロックを読み込んで実行し、ファイルが無ければ何も出さない。<br>同じファイルは1回だけ実行する（`data/smarty_extends/function.include_php_ex.php:15-34`。`T/default/site_main.tpl:40`） | ブロックが出ない条件（配置・ファイルの有無）を書く | 同じブロックを2か所に置く設定では片方だけ出る（要否は単位で判断） |

使えるのは、Smartyの組み込みと`SC_View`が登録した修飾子・関数だけ（`data/class/SC_View.php:49-90`）。<br>
登録の無い名前はコンパイルエラーになる（SM-60）。

## 5. コンパイル・反映・端末

| ID | 挙動 | 仕様書への書き方 | テスト観点 |
|---|---|---|---|
| SM-50 | コンパイル結果は、テンプレートの更新日時がコンパイル結果より**新しい**ときだけ作り直す（`SMARTY_FORCE_COMPILE_MODE`は`false`。`data/class/SC_View.php:99`）。<br>更新日時が古いままのファイルに差し替えても反映されない。<br>テンプレート設定の切り替えはコンパイル結果を消す（`data/class/pages/admin/design/LC_Page_Admin_Design_Template.php:291-292`） | デザインを書き換える画面は、反映の条件を書く | 管理画面でブロック等を編集し、公開側に反映される。<br>環境でファイルを差し替えるときは`data/Smarty/templates_c/`を消す |
| SM-51 | テンプレートは端末で別のフォルダ（PC`T/default/`、スマートフォン`T/sphone/`、管理`T/admin/`）。<br>コンパイル先も別（`data/class/SC_SiteView.php:31`、`SC_SmartphoneView.php:31`、`SC_AdminView.php:31`）。<br>書き方（件数の上限、書式、エスケープの修飾子）は端末で違う | PCとスマートフォンの両方のテンプレートを読み、違いを書く | 対象端末（PC・スマートフォン）の両方で流す |
| SM-52 | タグだけで終わる行（`if`・`foreach`・コメント・`assign`等）の直後の改行は出力されない。<br>値を出すタグの後の改行は残る。<br>メール本文の行の区切りに効く（`T/default/mail_templates/order_mail.tpl:93`） | メール本文は、テンプレートの行ではなく実際の出力の行で書く | メール本文は現行の出力を読み、行の並びを確かめてから期待値にする |

## 6. エラー

| ID | 挙動 | 仕様書への書き方 | テスト観点 |
|---|---|---|---|
| SM-60 | 構文の誤り、登録の無い修飾子・関数（例: `\|trim`、`file_get_contents()`）、型の合わない引数（`h`に配列）は例外になる。<br>画面の出力は全部できてから返すため、部分的な画面は出ず、システムエラー画面になると読める（画面は未確認。`data/class/SC_View.php:187`） | 管理画面でテンプレートを編集できる単位は、誤った内容を保存した後の表示を書く | 編集できる画面で、誤りを保存した後の公開側 |

## 参考: 現行で該当が少ない・使っていないもの

`number_format`（修飾子）、`count_characters`、`sfDispDBDate`、`{literal}`、`{php}`は、PC・スマートフォン・管理のテンプレートに使用箇所が無い。<br>
携帯電話向け（`T/mobile/`）は対象外。
