# 言語ルール: PHP

> EC-CUBE 2.25.0の検証（2026-12）で作った叩き台。言語・ライブラリの挙動は、他の案件でも使える。<br>
> 代表箇所・現行のコードでの指定・テスト環境の値はEC-CUBE 2のものなので、自分の案件の値に読み替える。

接頭辞: `PHP-`。書式は`README.md`参照。<br>
現行にPHPのコードがある場合に適用する。<br>
ここに挙げた代表箇所は、EC-CUBE 2.25.0（`legacy/ec-cube2`）のもの。

パスは、特に断らない限り`legacy/ec-cube2/data/class/`からの相対パス。<br>
`smarty_extends/`で始まるものは`legacy/ec-cube2/data/`から、`html/`で始まるものは`legacy/ec-cube2/`からの相対パス。

## 確かめた版と方法

- 版: PHP 8.1.34（テスト環境の系列）と7.4.33（対応する下限）。<br>
  手元の`php:8.1-cli`・`php:7.4-cli`イメージで実行した。<br>
  どちらもmbstringを含む。
- 「7.4」「8.1」の書き分けが無い挙動は、両方で同じ結果。
- 確かめたのはPHP単体の挙動で、EC-CUBEの画面を通した確認はしていない。<br>
  画面での結果はテストで確かめる。
- 入力の受け取り（PHP-50〜53）は、同じイメージの組み込みサーバー（`php -S`）で確かめた。<br>
  Apacheでは確かめていない。

## 挙動を変える設定（php.ini）

| 設定 | 影響 | 現行のコードでの指定 | 設定ファイルが無い場合の値（上のイメージ） | テスト環境の値 |
|---|---|---|---|---|
| `max_input_vars`（受け取る入力の項目数の上限） | PHP-51 | 指定なし | 1000 | 1000（2026-12-23確認） |
| `post_max_size`（POST全体の上限） | PHP-52 | 指定なし（`html/.htaccess:14`はコメント） | 8M | 10M（同梱の構成の値）（2026-12-23確認） |
| `upload_max_filesize`（1ファイルの上限） | PHP-52 | `html/.htaccess:13`の5M。<br>`mod_php5`の条件内なのでPHP 7以降は効かない | 2M | 10M（同梱の構成の値）（2026-12-23確認） |
| `request_order`・`variables_order`（`$_REQUEST`の中身） | PHP-53 | 起動時に`$_REQUEST`を作り直す | `''`・`EGPCS` | 影響なし（作り直すため） |
| `error_reporting`・`display_errors` | PHP-60・61 | `helper/SC_Helper_HandleError.php:55-67`が上書き | 版の既定・`1` | `display_errors`はオフ。<br>`error_reporting`はコードの指定が効く（2026-12-23確認） |
| `date.timezone` | PHP-40 | `SC_Initial.php`が`Asia/Tokyo`に固定 | `''` | 影響なし（固定） |
| ロケール（OSに`ja_JP.UTF-8`があるか） | PHP-73 | `SC_Initial.php:191`の`setlocale` | 上のイメージには無い（`C`） | `ja_JP.UTF-8`は無い（`setlocale`は失敗し、環境の値のまま）（2026-12-23確認） |
| `mbstring.language`・`substitute_character` | PHP-23・72 | `mb_language('ja')`、`none`（`SC_Initial.php:181-188`） | — | コードの指定が効く |

## 1. 数値と丸め

| ID | 挙動 | 仕様書への書き方 | テスト観点 |
|---|---|---|---|
| PHP-01 | **`round`は0から遠い方への四捨五入**（`round(2.5)`=3、`round(-2.5)`=-3）。<br>`floor(-2.5)`=-3、`ceil(-2.5)`=-2、`(int)-2.5`=-2（0の方向）。<br>`floor`・`ceil`・`round`の戻り値は小数型。<br>該当: `helper/SC_Helper_TaxRule.php:540-562`（端数処理。） | 端数処理の設定値（1=四捨五入、2=切り捨て、3=切り上げ）と、丸める単位（1個・明細・合計）を書く | 端数が.5の値。<br>負の値が来うる計算は負の値も |
| PHP-02 | **小数の計算は誤差を持ったまま`floor`・`ceil`に渡る**。<br>`100*(29/100)`の`floor`は28（10進なら29）、`100*(57/100)`は56。<br>`100*(7/100)`の`ceil`は8（10進なら7）。<br>`(int)(0.29*100)`=28、`(int)(19.99*100)`=1998。<br>該当: `util/SC_Utils.php:781-787`（ポイント。）、`helper/SC_Helper_TaxRule.php:220-227`（税額） | 「価格×率を端数処理」と書くだけにせず、掛け算の順（率÷100を先にするか）を書く | 10進なら割り切れる価格と率の組（100円×29%、100円×7%の切り上げ） |
| PHP-03 | **`(int)`は切り捨てて数値にし、読めない文字列は0**。<br>`'1.9'`→1、`'-1.9'`→-1、`'12abc'`→12、`'abc'`・`''`・`'１２'`（全角）→0、`'1,000'`→1、`'1e3'`→1000。<br>入力チェックの前に`(int)`する箇所では、不正な値がエラーにならず0や切り捨てた値で計算される。<br>該当: `pages/admin/order/LC_Page_Admin_Order_Edit.php:689-697`（受注の金額・数量・税率）、`helper/SC_Helper_TaxRule.php:222`（価格） | どの時点で整数にするか、チェックと計算のどちらが先かを書く | 小数・全角数字・桁区切り付き・空の入力で、エラー表示と計算結果の両方を見る |
| PHP-04 | **`is_numeric`は`'1e3'`・`'-1'`・`'+1'`・`'.5'`・`'1.'`・前の空白を数値とする**。<br>後ろの空白（`'1 '`）は7.4では偽、8.1では真。<br>全角数字と空文字は偽。<br>該当: `util/SC_Utils.php:313-320`（`sfIsInt`。）、`SC_CheckError.php:568-584`（`NUM_POINT_CHECK`） | 「数値チェック」と書かず、使っている関数と通る文字列の範囲を書く | `-1`・`1.5`・`1e3`・末尾の空白 |
| PHP-05 | **数値でない文字列の計算**は版で違う。<br>`'abc'+1`・`''*3`は、7.4では警告して0扱い、8.1では`TypeError`（システムエラー画面）。<br>`'12abc'+1`はどちらも13（注意か警告が出る）。<br>0で割ると、7.4は警告して`INF`、8.1は`DivisionByZeroError`。<br>該当: `SC_CartSession.php:287`（カートの数量の加算）、`helper/SC_Helper_TaxRule.php:122-126` | 計算に入る値が空・非数値になる経路があれば、版と結果を書く | 空・非数値の入力、分母が0になるデータ |
| PHP-06 | **`number_format`は四捨五入して3桁区切りにする**。<br>画面の修飾子`n2s`は先に`(float)`するので、`null`・空・`'abc'`は「0」、`'1,000'`は「1」になる。<br>`n2s`を通さず`number_format('')`を呼ぶと、7.4は警告、8.1は`TypeError`。<br>該当: `smarty_extends/modifier.n2s.php:40`、`SC_Product.php:315-325` | 値が無いとき「0」と出るのか、空欄になるのか（テンプレート側の条件）を書く | 金額が未設定（`NULL`）の商品・受注の表示 |

## 2. 比較と真偽

| ID | 挙動 | 仕様書への書き方 | テスト観点 |
|---|---|---|---|
| PHP-10 | **`==`の数値と文字列の比較は版で違う**。<br>`0=='abc'`・`0==''`は7.4で真、8.1で偽。<br>`1=='1abc'`は7.4で真、8.1で偽。<br>`'1 '=='1'`は7.4で偽、8.1で真。<br>`'abc'>100`は7.4で偽（0として比較）、8.1で真（文字列として比較）。<br>両版とも`'1'=='01'`・`'10'=='1e1'`は真、`null==''`・`null==0`は真、`null=='0'`は偽。<br>該当: `SC_CheckError.php:470-495`（`MAX_CHECK`）、`SC_CheckError.php:320-343`（`DIFFERENT_CHECK`は`1`と`01`を同じとする。） | 数値でない値が比較に届く経路があれば、テスト環境の版（8.1）の結果を書き、7.4と違うことを添える | 数値の欄に文字を入れたときのエラー文言。<br>`1`と`01` |
| PHP-11 | **`empty`は`'0'`・`0`・`0.0`・`[]`・`null`・`''`を「空」とする**。<br>`'0.0'`・`'00'`・半角空白1つは空でない。<br>`if ($x)`も同じ。<br>一方、共通関数`isBlank`は`'0'`を空としない（全角空白だけの値は空）。<br>該当: `pages/products/LC_Page_Products_Review.php:118`（商品名が`0`だと「商品が無い」扱い）、`pages/admin/products/LC_Page_Admin_Products_ProductClass.php:813`、`util/SC_Utils.php:1700-1735`（`isBlank`） | `empty`と`isBlank`のどちらで判定するかを書く。<br>`0`が「未入力」になる項目を書く | 値が`0`の入力・データ |
| PHP-12 | **`isset`はキーがあっても値が`null`なら偽**。<br>空文字は真。<br>画面の入力欄は空でも送られるので、`isset($_POST[...])`は「入力がある」の判定にならない。<br>該当: `pages/admin/products/LC_Page_Admin_Products_Review.php:314-326`（検索の開始日・終了日） | 「指定されたら」と書かず、キーの有無か、値が空かを書き分ける | 欄を空にした送信と、値を入れた送信 |
| PHP-13 | **`in_array`・`array_search`は既定で`==`比較**。<br>`in_array(0, ['a'])`は7.4で真、8.1で偽。<br>`in_array(null, [0])`は両版で真。<br>`array_search`は見つかった位置が0でも返すので、`=== false`で判定していないと先頭が「無い」になる。<br>該当: `SC_FormParam.php:186`（項目に無いキーを捨てる判定）、`pages/admin/LC_Page_Admin.php:156`（管理画面の接続元IPの制限） | 一覧に無い値を拒否する処理は、型の違う値での結果を書く | 一覧に無い値・空の値 |
| PHP-14 | **`switch`は`==`で比べる**。<br>`switch('1.0')`は`case '1'`に一致し、`switch(null)`は`case 0`に一致する。<br>`switch(0)`は7.4では`case 'abc'`にも一致し、8.1では一致しない。<br>該当: `pages/shopping/LC_Page_Shopping.php:376`（商品種別ごとの遷移先）、`pages/admin/order/LC_Page_Admin_Order_Status.php:90-99`（一括の対応状況の変更） | どの`case`にも当たらない値が`default`で何をするかを書く（`default`が「更新」なら、想定外の値も更新になる） | 選択肢に無い値の送信 |

## 3. 文字列

| ID | 挙動 | 仕様書への書き方 | テスト観点 |
|---|---|---|---|
| PHP-20 | **`strlen`・`substr`はバイト数、`mb_strlen`・`mb_substr`は文字数**（UTF-8で`あ`は3バイト、`𠮷`は4バイト・1文字）。<br>`substr`は文字の途中で切れる。<br>`sprintf`の幅指定と`str_pad`もバイト数で数える。<br>該当: `SC_CheckError.php:949-972`（`NUM_RANGE_CHECK`はバイト数）、`SC_CheckError.php:398-418`（`MAX_LENGTH_CHECK`は文字数。） | 桁数の単位（文字・バイト）を書く（`docs/rules/japanese_text.md` JA-21） | 全角・`𠮷`を含む、上限ちょうどと上限+1 |
| PHP-21 | **`trim`は全角空白を取らない**（半角空白・タブ・改行・NULだけ）。<br>`preg_replace`の`\s`は、`u`修飾子があれば全角空白にも一致し、無ければ一致しない。<br>共通の`trimParam`は全角空白も取るが、**途中に改行がある値では前後の全角空白が残る**（8.1・7.4で正規表現を実行して確認）。<br>該当: `SC_FormParam.php:492-522`、`SC_CustomerList.php:74`（会員検索は氏名の半角・全角の空白を除く）、`pages/admin/products/LC_Page_Admin_Products_Review.php:263`（レビュー検索は半角空白だけを`%`にする） | 除く空白の種類と、呼ぶ画面かどうか（自動では除かない）を書く | 全角空白の前後・途中。<br>改行を含む複数行の欄 |
| PHP-22 | **`mb_convert_kana`は指定した種類だけ変える**。<br>`a`は全角の英数記号を半角にし、`－`（U+FF0D）と`−`（U+2212）はどちらも半角`-`になる。<br>全角の`＼`・`～`・`＂`・`＇`と全角空白は変えない。<br>`K`だけだと濁点が分かれる（`ｶﾞ`→`カ゛`。`KV`で`ガ`）。<br>`C`は`ゔ`を変えない。<br>`n`はハイフンを変えない。<br>該当: `SC_FormParam.php:355`（指定は項目ごと。） | 項目ごとの変換指定と、DBに入る値（入力と違うこと）を書く | 半角カナの濁音、全角の英数とハイフン類、`ゔ` |
| PHP-23 | **文字コード変換で表せない文字は、置換文字の設定に従う**。<br>CSV出力は`?`にする。<br>UTF-8→CP932で`𠮷`・`😀`・`—`（U+2014）は`?`、`〜`（U+301C）は`～`と同じコードになり、`¥`（U+00A5）は`\`になる。<br>画面の要求の既定は「捨てる」（`substitute_character=none`）。<br>該当: `helper/SC_Helper_CSV.php:219-235`、`SC_Initial.php:181` | 変換する箇所ごとに、表せない文字が`?`になるか消えるかを書く | `𠮷`・絵文字・波ダッシュ・`¥`の出力 |
| PHP-24 | **不正なUTF-8に`u`修飾子の正規表現を使うと失敗する**（`preg_replace`は`null`、`preg_match`は`false`。例外にならない）。<br>`preg_match`の結果を真偽で見ると「一致しない」になる。<br>該当: `SC_FormParam.php:517`（`trimParam`）、`SC_CheckError.php:1837`（制御文字・不正な並びの拒否。） | 不正なバイト列が届く経路（CSV取込・API）があれば結果を書く | 通常の画面では作りにくい。<br>不正なバイトを含むCSV |
| PHP-25 | **幅で切る関数は全角を2と数える**。<br>`mb_strimwidth($s, 0, 68)`は全角34文字。<br>画面の`sfCutString`（文字数の指定）は、**指定+1文字までは切らず**、指定+2文字以上で指定の文字数＋`...`になる。<br>該当: `SC_Fpdf.php:189-199`（納品書の住所の折り返し）、`util/SC_Utils.php:1030-1075` | 折り返し・省略の単位と境界を書く | 指定ちょうど・+1・+2文字の名前。<br>全角と半角の混在 |

## 4. 配列

| ID | 挙動 | 仕様書への書き方 | テスト観点 |
|---|---|---|---|
| PHP-30 | **配列のキー`'1'`は整数1になり、`'01'`・`' 1'`は文字列のまま**。<br>`array_merge`は整数のキーを0から振り直し、`+`はキーを保って左を残す。<br>文字列のキーは、`array_merge`が右、`+`が左を残す。<br>該当: `SC_FormParam.php:591-596`（項目の削除後に番号を詰める）、`SC_Initial.php:506`（`$_REQUEST`の作り直し） | IDをキーにした配列を結合する箇所は、キー（ID）が保たれるかを書く | 数字の名前の項目、同じキーを持つ結合 |
| PHP-31 | **配列は入れた順に並ぶ**（キーの大小順ではない）。<br>DBの取得順を保つために、指定のIDの順で配列を作り直す処理がある。<br>数字の文字列の`sort`は数値の順になる。<br>該当: `SC_Product.php:197-204`（商品一覧の並び）、`pages/admin/order/LC_Page_Admin_Order_Pdf.php:141`（納品書の受注番号の順） | 一覧・帳票の並び順がSQLで決まるのか、PHPで並べ直すのかを書く | IDの順と表示順が違うデータ |

## 5. 日付

| ID | 挙動 | 仕様書への書き方 | テスト観点 |
|---|---|---|---|
| PHP-40 | **`mktime`は範囲外の値を繰り上げる**（2024年2月30日→3月1日、3月0日→2月29日、13月→翌年1月）。<br>月末や前月の計算はこの性質を使っている。<br>時刻はPHPのタイムゾーン（`Asia/Tokyo`固定）で、DBの時刻とは別。<br>該当: `util/SC_Utils.php:1080-1120`（締め日の期間）、`pages/admin/total/LC_Page_Admin_Total.php:306`（月次の集計）、`SC_SelectSql.php:135-139`（期間検索の終了日+1日） | 期間の両端（どの日の何時まで）と、締め日が月末を超える月の扱いを書く | 2月・30日の月の締め、年末年始 |
| PHP-41 | **存在しない日付の文字列は翌月へずれる**（`strtotime`・`new DateTimeImmutable`とも、`2024-02-30`→`2024-03-01`。13月は`strtotime`が`false`、`DateTimeImmutable`が例外）。<br>`'+1 month'`は1月31日→3月2日。<br>`sprintf('%04d-%02d-%02d', …)`は2月30日をそのまま作る。<br>該当: `SC_FormParam.php:170-181`（DBの日時を年月日の欄に分ける）、`util/SC_Utils.php:264-277`（検索の日付文字列） | 入力の日付を`checkdate`で確かめる画面かどうかを書く。<br>確かめない場合は、DBのエラーになるか、ずれて通るかを書く | 2月30日の入力 |
| PHP-42 | **解釈できない日付は`false`になり、`date`に渡すと1970年になる**。<br>`strtotime('')`は`false`、`date('Y-m-d', strtotime('1 day', strtotime('')))`は`1970-01-02`。<br>該当: `pages/admin/products/LC_Page_Admin_Products_Review.php:322-326`、`util/SC_Utils.php:1144-1150`（`sfDBDatetoTime`。退会後の再登録の制限に使う） | 日付が空・`NULL`のときの結果を書く | 日付が未設定のデータ、欄を一部だけ入れた検索 |
| PHP-43 | **`checkdate`は年を含めて判定する**（2023年2月29日は偽）。<br>定休日の登録は、2月29日は常に許し、他の日は**実行した年**で判定する。<br>該当: `pages/admin/basis/LC_Page_Admin_Basis_Holiday.php:200-212`、`SC_CheckError.php:1280-1303`（`CHECK_DATE`） | 年を持たない月日（定休日・祝日）の判定に使う年を書く | 2月29日・30日、4月31日 |

## 6. 入力と設定

| ID | 挙動 | 仕様書への書き方 | テスト観点 |
|---|---|---|---|
| PHP-50 | **送られる値の形はHTMLどおり**。<br>チェックしていないチェックボックスはキーごと送られない。<br>同じ名前（`[]`なし）は後の値が勝ち、`name[]`は配列になる。<br>名前の`.`・半角空白・閉じていない`[`は`_`に変わる。<br>該当: `pages/admin/products/LC_Page_Admin_Products_ProductClass.php:88`・`811-816`（未送信のチェックボックスを空文字の配列で埋める）、`SC_FormParam.php:110-125`（キーが無い項目は既定値） | チェックを外したときに、0になるのか、前の値が残るのか、空になるのかを書く | チェックを全部外して保存 |
| PHP-51 | **入力の項目数が`max_input_vars`（既定1000）を超えると、超えた分が黙って捨てられる**（上のイメージの実測では1001件目まで残った）。<br>行の多いフォームは、末尾の行や隠し項目が届かない。<br>該当: `pages/admin/products/LC_Page_Admin_Products_ProductClass.php`（商品規格の組み合わせの一括登録）、`pages/admin/order/LC_Page_Admin_Order_Edit.php`（受注明細） | 行数に上限の無いフォームは、1行あたりの項目数を書く | 項目数が上限を超える行数。<br>値は環境で確認 |
| PHP-52 | **POST全体が`post_max_size`を超えると、`$_POST`と`$_FILES`が空になる**（`php -S`で確認）。<br>画面側では`mode`もトークンも無いPOSTになる。<br>1ファイルが`upload_max_filesize`を超えた場合は、そのファイルだけがエラーになる（`UPLOAD_ERR_INI_SIZE`。未確認）。<br>該当: `pages/LC_Page.php:668-688`（POSTはトークンを検査し、不正はエラー画面）、`SC_UploadFile.php:597-615` | アップロードのある画面は、上限超で出る画面・文言を、サイズの段階ごとに書く | アプリの上限超、`upload_max_filesize`超、`post_max_size`超の3段階 |
| PHP-53 | **`$_REQUEST`はGETとPOSTを`array_merge`した値**（このアプリが起動時に作り直す。Cookieは含まず、同じ名前はPOSTが勝つ）。<br>`php.ini`が無いPHPの素の状態ではCookieも混ざる。<br>`mode`はURLでも指定できる。<br>該当: `SC_Initial.php:504-507`、`pages/LC_Page.php:643-652`（`getMode`） | GETでも動く操作（`mode`）を書く | GETで`mode`を付けた要求 |

## 7. エラーと制御

| ID | 挙動 | 仕様書への書き方 | テスト観点 |
|---|---|---|---|
| PHP-60 | **警告が出ても処理は続き、画面に何も出ない**（`error.log`に記録するだけ）。<br>未定義の変数・キーは`null`になる。<br>これは7.4では「注意」で記録されず、8.1では「警告」で記録される。<br>7.4では`strlen(配列)`・`count(null)`なども警告で続く。<br>`@`を付けた式の警告は記録されない。<br>該当: `helper/SC_Helper_HandleError.php:55-61`・`95-134` | 「エラーになる」と書く前に、止まるか続くかを確かめる。<br>続く場合は、何が`null`のまま保存・表示されるかを書く | 画面の表示だけでなく、DBの値を確かめる |
| PHP-61 | **8.1では型の合わない引数が`TypeError`になり、システムエラー画面になる**（`strlen(配列)`・`preg_match`に配列・`count(null)`・`checkdate`に非数値の文字列）。<br>`max([])`は`ValueError`。<br>7.4では警告で続行する。<br>内部関数への`null`（`strlen(null)`等）は8.1でも止まらない（非推奨の通知だけ）。<br>該当: `pages/LC_Page.php:643-652`、`helper/SC_Helper_HandleError.php:157-205`（捕まらない例外の受け皿） | テスト環境の版での結果を書き、版で変わることを添える | 文字の欄に`name[]=x`を送る。<br>0件のデータ |
| PHP-62 | **`exit`すると後の行も`finally`も実行されない**。<br>終了時の関数とオブジェクトの後始末は動く。<br>確定していないトランザクションは残らない。<br>`SC_Response_Ex::actionExit()`は、プラグインのフックを呼んでから`exit`する。<br>該当: `SC_Response.php:99-123`・`407-410`、`pages/LC_Page.php:676-685` | 途中で終了する分岐は、そこまでに確定した更新・送ったメール・出力を書く | 途中で終了する条件で、DBとメールを確かめる |

## 8. ファイル・CSV

| ID | 挙動 | 仕様書への書き方 | テスト観点 |
|---|---|---|---|
| PHP-70 | **`fgetcsv`の既定のエスケープ文字は`\`**。<br>`"a\"b"`は値`a\"b`（`\`も残る）。<br>`"a\",b`のように`\`で終わる引用符付きの値は閉じず、後ろの区切りや行まで1つの値になる。<br>引用符の中の改行は値の一部。<br>引用符の無い値の前後の空白は残る。<br>該当: `pages/admin/products/LC_Page_Admin_Products_UploadCSV.php:180`、`…UploadCSVCategory.php:202` | 取込で使える文字と、`\`・`"`の扱いを書く | 値の末尾の`\`、`"`、改行を含むCSV |
| PHP-71 | **`fgetcsv`は空行を`[null]`で返す**。<br>`empty([null])`は偽なので、`empty`で空行を飛ばす処理は効かない。<br>該当: `…UploadCSV.php:188-203`（不足する列を補ってデータ行として検査する）、`…UploadCSVCategory.php:209-218`（項目数の不一致になる） | 「空行は読み飛ばす」とコメントどおりに書かない。<br>空行の結果を書く | 途中と末尾に空行のあるCSV |
| PHP-72 | **取込の文字コード判定`auto`は、日本語設定ではASCII・JIS・UTF-8・EUC-JP・SJISで、CP932を含まない**。<br>CP932の`①`・`㈱`・`髙`・`﨑`は**黙って消える**（`①特価セット`→`特価セット`、`髙﨑`→空）。<br>`mb_detect_order`に`SJIS-win`を指定していても（`SC_Initial.php:207`）、`auto`には使われない。<br>UTF-8のファイルでは消えない。<br>該当: `util/SC_Utils.php:1002-1025`（`sfEncodeFile`）、呼び出しは`…UploadCSV.php:261`・`…UploadCSVCategory.php:177` | CSV取込の受け付ける文字コードと、機種依存文字の結果を書く（CSV出力はCP932なので、出力して取り込み直すと欠ける） | CP932の`①㈱髙﨑`を含むCSVの取込後のDBの値（`docs/rules/japanese_text.md` JA-03） |
| PHP-73 | **`fputcsv`は区切り・引用符・空白・改行・タブ・`\`を含む値だけを引用符で囲み、行末はLF**。<br>直前に`\`がある`"`は2重にしない。<br>`null`・`false`は空、`true`は`1`。<br>改行の書き換えは別の層で行う。<br>`fgetcsv`はロケールの影響を受けるとされる（`C`ロケールのUTF-8の読み込みは、上のイメージでは正しく読めた）。<br>該当: `helper/SC_Helper_CSV.php:222-231`・`264`・`353`、`pages/admin/system/LC_Page_Admin_System_Bkup.php:365-376` | 期待値はバイトで書く（引用符の有無・行末。） | 空白・カンマ・`"`・改行を含む値の出力 |

## 9. 乱数・ハッシュ

| ID | 挙動 | 仕様書への書き方 | テスト観点 |
|---|---|---|---|
| PHP-80 | **`password_hash`（bcrypt）は毎回違う値を作り、先頭72バイトだけを照合する**。<br>旧形式（HMAC-SHA256、`salt`が空なら`sha1`）のハッシュも照合する分岐がある。<br>該当: `util/SC_Utils.php:1807-1830` | ハッシュの値は書かない。<br>照合の方式と、旧形式の会員の扱いを書く | ハッシュの値を期待値にしない。<br>ログインの成否で確かめる |
| PHP-81 | **`uniqid`は時刻から作り、ファイル名・トークン類は実行のたびに変わる**。<br>アップロード画像の名前は`月日時分_uniqid`。<br>該当: `SC_UploadFile.php:131`・`574`、`util/SC_Utils.php:950-958`（会員の`secret_key`等） | 値そのものではなく、作り方（接頭辞・桁）を書く | 生成される名前・キーを固定値で期待しない |
