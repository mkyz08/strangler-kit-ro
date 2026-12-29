# 現行DB固有の挙動のルール: PostgreSQL

接頭辞: `PG-`。現行DBがPostgreSQLの場合に、`common.md`に加えて適用する。書式は`README.md`参照。

> 本キット（strangler-kit-ro）での読み方: 他のルール集と違い、本書は「現行DB → PostgreSQL」の移行の差分ではなく、
> **現行DB（PostgreSQL）がどう振る舞うか**を書く。「挙動」欄を現行の挙動として仕様書の「現行DB固有の挙動への依存」の章
> （画面はリクエスト仕様書§8、バッチ・帳票は「現行DB固有の挙動への依存」の節、テーブル定義書§6）にルールIDで書き、
> 「テスト観点」をテストに加える。「他のDB・アプリの想定との違い」欄は、アプリのコードや開発者が他のDB製品（MySQL・Oracle・
> SQL Server）の挙動を前提にしていて、現行の結果がその想定と食い違いやすい点（隠れ仕様・現行のバグの温床）である。
> 将来、別のDB製品に移す場合は、この欄が移行の注意点になる。

> 本ルール集はKartris検証（2026-12）でAIが作成した叩き台であり、実案件での確認を経ていない（Dolibarrの現行DB〈PostgreSQL 16〉で
> カタログの取得とテーブル定義書の骨格の生成だけを試した）。
> EC-CUBE 2の検証（PostgreSQL 18）では、PG-01・02・03・04・10・11・30・40・55・57に関わる挙動を、現行に流すテストで扱った。ほかのルールは実機で確かめていない。実案件で使う前に、現行DBのバージョン・照合順序・設定
> （`scripts/spec/pg_catalog.sql`の`info`）に照らしてレビューすること。

## 0. 最初に現行DBで確かめる設定

テーブル定義書の骨格（`scripts/spec/gen_tables_pg.py`）の定義元の行と、カタログの`info`に出る。以下のルールの多くは
この値で挙動が決まるので、`docs/01_現行アーキテクチャ概要.md`と共通機能仕様書に書き写す。

| 設定 | 確かめ方 | 影響するルール |
|---|---|---|
| バージョン | `SELECT version()` | PG-05（15以降の`NULLS NOT DISTINCT`）、PG-42（11以降のプロシージャ）・PG-59（15以降の`MERGE`） |
| DBの照合順序・文字の分類（`datcollate`・`datctype`）と提供元（libc・ICU） | `\l`、`pg_database.datlocprovider` | PG-01〜PG-04 |
| 文字コード | `SHOW server_encoding`、接続ごとの`client_encoding` | PG-34 |
| タイムゾーン（DBの既定、ロール・接続ごとの上書き） | `SHOW TimeZone`、`ALTER ROLE … SET timezone`、アプリの接続文字列 | PG-10〜PG-12 |
| 日付の書式（`DateStyle`） | `SHOW DateStyle` | PG-15 |
| `standard_conforming_strings` | `SHOW standard_conforming_strings` | PG-33 |
| 分離レベルの既定 | `SHOW default_transaction_isolation` | PG-51 |
| 拡張機能（`citext`・`pgcrypto`・`pg_trgm`・`unaccent`・`pg_cron`等） | `\dx` | PG-01、PG-62、PG-63 |
| スキーマの探索順 | `SHOW search_path` | PG-61 |

## 1. 照合順序・比較

| ID | 挙動 | 他のDB・アプリの想定との違い | テスト観点 |
|---|---|---|---|
| PG-01 | **文字列の比較は大文字小文字を区別する**（`=`・`LIKE`・`IN`・一意制約・`GROUP BY`・`DISTINCT`）。区別しないのは`ILIKE`・`lower()`/`upper()`で揃えた比較・`citext`型の列・非決定的なICU照合順序（`deterministic = false`）を指定した列だけ | MySQL・SQL Serverの既定の照合順序は区別しない。アプリが「メールアドレス・ログインIDは大文字小文字を同一視する」前提で書かれていると、現行は別人扱い・重複登録・ログイン失敗になる | 大文字小文字だけが違う値での検索・ログイン・重複登録。`lower()`の式索引（`UNIQUE (lower(email))`）がある列は、その一意制約が効くこと |
| PG-02 | **並び順は照合順序で決まる。** libcの照合順序（`en_US.utf8`・`ja_JP.utf8`等）はOSのglibcの版で並びが変わることがある（glibc 2.28の変更等）。Alpine版のイメージ（musl）では、`en_US.utf8`でも文字コードの順になる（balakaで実測）。本番のOSと違えば、並び順も違いうる。`C`照合順序はバイト順（大文字が小文字より前、記号の位置も違う）。列・式ごとに`COLLATE`で上書きできる（テーブル定義書§2の「照合順序」） | MySQL・SQL Serverの`_CI_`は大文字小文字を同一視して並べる。DBサーバーのOSの更新で並び順・索引の整合が変わる点はPostgreSQL固有 | 大文字・小文字・記号・数字・全角半角・日本語の混在データの並び順。同じ値の行の並び（PG-55） |
| PG-03 | **末尾の空白を区別する**（`varchar`・`text`。`'abc' = 'abc '`は偽）。`char(n)`だけは比較で末尾の空白を無視し、`char(n)`から`text`への変換で末尾の空白を取り除く | SQL Serverは末尾の空白を無視して比較する。`char(n)`の列とパラメーター（`text`）の比較が、型の解決によって空白込み・空白無視のどちらになるかを確かめる | 末尾に空白がある値での一致判定・重複登録。`char(n)`の列の長さ（`length()`は末尾の空白を数えない、`octet_length()`は数える） |
| PG-04 | `LIKE`のエスケープ文字の既定は`\`（`ESCAPE ''`で無効にできる）。`_`・`%`は検索語に含まれると任意の文字になる。`ILIKE`・`~*`（正規表現）はPostgreSQL固有 | MySQLと同じく`\`が既定だが、SQL Serverの`[...]`の文字クラスは無い。HibernateのJPQLの`like`では、`\`がエスケープとして働かないことがある（生成されるSQLを確かめる。balakaの検証）。アプリが検索語をエスケープせずに`LIKE '%' || ? || '%'`に入れていると、`_`・`%`・`\`を含む検索語で結果が変わる | `_`・`%`・`\`を含む検索語での部分一致検索 |
| PG-05 | **一意制約・一意索引は複数のNULLを許す**（NULL同士を重複とみなさない）。PostgreSQL 15以降は`UNIQUE NULLS NOT DISTINCT`で1件に限れる。複合の一意制約は、列のどれかがNULLなら重複しない（`common.md` DB-25） | SQL Serverは一意制約でNULLを1件しか許さない | NULLを2件登録できるか。複合キーの一部がNULLの行の重複登録 |

## 2. 日付・時刻

| ID | 挙動 | 他のDB・アプリの想定との違い | テスト観点 |
|---|---|---|---|
| PG-10 | **`timestamp`（`without time zone`）はタイムゾーンを持たず、入れた値をそのまま保存する。`timestamptz`（`with time zone`）はUTCに直して保存し、読むときに接続のタイムゾーン（`TimeZone`）で表示する。** 同じ列の値が、接続のタイムゾーンによって違う時刻で表示される。`timestamptz`と`timestamp`・`date`の比較・変換は接続のタイムゾーンで行われる | アプリ（JDBC・PHPのPDO等）が接続時にタイムゾーンを設定するか、サーバーの既定を使うかで結果が変わる。列ごとに`timestamp`と`timestamptz`が混在しているとずれが生じやすい（テーブル定義書§2の型で確かめる） | 日付の境界（0時前後）の登録・検索・表示。テストの接続のタイムゾーンを現行のアプリと同じにする（`docs/03_テスト基盤設計書.md`の時刻の扱い） |
| PG-11 | **`now()`・`CURRENT_TIMESTAMP`はトランザクションの開始時刻**（同じトランザクションの中では何度呼んでも同じ値）。文の開始時刻は`statement_timestamp()`、呼んだ時点の時刻は`clock_timestamp()` | MySQLの`NOW()`は文の開始時刻、SQL Serverの`GETDATE()`は呼んだ時点。長いトランザクション（バッチ）の中で登録した行の時刻がすべて同じになる | バッチで複数行を登録したときの登録日時。時刻の順で並べる処理（同じ時刻の行の並び。PG-55） |
| PG-12 | `CURRENT_DATE`・`now()::date`は接続のタイムゾーンでの日付 | DBサーバーのOSのタイムゾーンではない。アプリの`LocalDate.now()`等とDBの`CURRENT_DATE`が違う日付になることがある | 0時前後（タイムゾーンの差の時間帯）に「今日」で絞り込む処理 |
| PG-13 | **月の加減算は月末に丸める**（`date '2026-01-31' + interval '1 month'`は`2026-02-28`。`2026-02-28 + 1 month`は`2026-03-28`で月末には戻らない）。`date - date`は日数（整数）、`timestamp - timestamp`は`interval`。`age()`は年月日の差 | 他のDBも月末に丸めるが、`interval`の足し方の順（`+ interval '1 month' + interval '1 day'`と逆順で結果が違う）や`justify_days`はPostgreSQL固有 | 月末日（1/31・2/28・2/29・3/31）を起点にした翌月・前月・n か月後、うるう年 |
| PG-14 | `date_trunc`・`extract`（`EXTRACT(DOW …)`は日曜が0、`ISODOW`は月曜が1）・`to_char`の書式（`YYYY`・`MM`・`DD`・`HH24`、`TM`付きの曜日・月名は`lc_time`で言語が変わる） | 曜日の番号の数え方がDBで違う。`to_char`の書式はOracleに近いがMySQLの`DATE_FORMAT`とは違う | 週の始まり・曜日による処理、帳票の日付の表示 |
| PG-15 | 日付の文字列からの変換は`DateStyle`（`ISO, MDY`・`ISO, DMY`等）に従う。`'01/02/2026'`は`MDY`なら1月2日、`DMY`なら2月1日。`'2026-02-30'`はエラー（丸めない） | MySQLは設定によって不正な日付を`0000-00-00`にする | 日付の入力形式、存在しない日付の入力 |

## 3. 数値

| ID | 挙動 | 他のDB・アプリの想定との違い | テスト観点 |
|---|---|---|---|
| PG-20 | **`round(numeric)`は四捨五入（0から遠い方へ。`round(2.5)`=3、`round(-2.5)`=-3）。`round(double precision)`はOSの実装に従い、偶数丸め（`round(2.5::float8)`=2）になる。** 型で結果が変わる。`trunc`は切り捨て（0に近い方へ）、`floor`・`ceil`は負の数で`trunc`と違う | アプリ側（Javaの`BigDecimal`の`HALF_EVEN`、.NETの`Math.Round`の既定の偶数丸め）と丸めの方法が食い違うことがある | ちょうど .5 の値（正・負）の丸め。金額・税額の端数（`docs/rules/japanese_text.md`の消費税の端数） |
| PG-21 | **整数どうしの割り算は切り捨ての整数**（`5/2`=2、`-5/2`=-2）。`numeric`との演算は`numeric`。`numeric`の割り算の結果の小数の桁数は演算する値の桁数で決まる | MySQLの`/`は小数を返す（`DIV`が整数の割り算）。アプリが「割合・平均」をSQLで計算していると、PostgreSQLだけ0になる | 整数の列どうしの割り算（率・平均・按分） |
| PG-22 | `numeric(p,s)`は列に入れるときに小数`s`桁へ四捨五入する（エラーにしない）。整数部の桁があふれるとエラー。`real`・`double precision`は2進の浮動小数で、`0.1 + 0.2 = 0.3`が偽 | 金額を`double precision`で持つ列は誤差が出る（テーブル定義書§2の型で確かめる） | 小数の桁数を超える入力、上限の桁数ちょうど・超える値 |
| PG-23 | 整数の型の範囲を超えるとエラー（`integer`は約±21億）。`serial`（`integer`）の採番が上限に達すると登録できなくなる | MySQLは設定によって上限値に丸める | 上限・下限の値。採番の上限（PG-40） |

## 4. 文字列・型変換

| ID | 挙動 | 他のDB・アプリの想定との違い | テスト観点 |
|---|---|---|---|
| PG-30 | **空文字（`''`）とNULLは別の値**（`'' IS NULL`は偽）。文字列の連結`||`はNULLが混ざるとNULL、`concat()`・`concat_ws()`はNULLを無視する（`common.md` DB-02） | Oracleは空文字をNULLとして保存する | 未入力の項目が空文字・NULLのどちらで保存されるか、その項目での検索（`IS NULL`・`= ''`）。IDの無い・空の更新や削除の要求（数値の列との比較で`invalid input syntax`のエラーになるか、アプリが条件を落として別の行・全行に当たらないか。全行に当たるおそれがある要求は流さず、ソースで確かめる） |
| PG-31 | **`varchar(n)`の`n`は文字数**（バイト数ではない）。超える値の登録・更新は**エラーになり、切り詰めない**（`value too long for type character varying(n)`）。ただし`::varchar(n)`への明示的な型変換は黙って切り詰める。末尾が空白だけ超える場合は切り詰めて通す | MySQLの非厳格モードは黙って切り詰める。Oracle・SQL Serverの`varchar`はバイト数のことがある | 上限ちょうど・1文字超えの入力（全角・半角・絵文字〈サロゲートペア〉で、文字数で数えること）。エラーになったときの画面の挙動 |
| PG-32 | **暗黙の型変換が厳しい。** `integer`の列と`'1'`（型の決まっていない文字列）は比較できるが、`text`型の値・パラメーターとは比較できない（`operator does not exist: integer = text`）。`boolean`に`1`・`0`は入らない（`'1'`・`'t'`・`'true'`・`'yes'`の文字列は入る） | MySQLは数値と文字列を暗黙に変換して比較する（`'1abc' = 1`が真）。アプリが文字列のパラメーターで数値の列を検索していると、PostgreSQLではエラーになる（現行のバグの温床）。**数値・日付の列への`LIKE`・`ILIKE`もエラーになる**（`operator does not exist: numeric ~~* unknown`）。まとめて検索する欄の対象に金額・日付の列が混ざっていると、検索語に関係なく必ず失敗する（Dolibarrの検証 SCR-068） | 数値の項目への数値でない入力、真偽値の項目の値の表現（`common.md` DB-06）。まとめて検索する欄を実機で1回流す |
| PG-33 | `standard_conforming_strings = on`（9.1以降の既定）では、通常の文字列`'…'`の中の`\`は普通の文字。`E'…'`の中だけ`\n`等のエスケープになる | MySQLは`'…'`の中の`\`をエスケープ文字として扱う。アプリが自前でエスケープした文字列（`\'`）を埋め込んでいると、PostgreSQLでは`\`が残る | `\`・`'`を含む入力の登録と表示 |
| PG-34 | 文字コードはDBの`server_encoding`（多くは`UTF8`）。接続の`client_encoding`と違うと変換し、変換できない文字はエラー。`SQL_ASCII`のDBは検証せずにバイトをそのまま保存する（文字化けの温床） | — | 機種依存文字・絵文字・サロゲートペア文字の登録と表示（`docs/rules/japanese_text.md`） |
| PG-35 | 配列（`integer[]`・`text[]`）・`json`/`jsonb`・`hstore`の列。`jsonb`はキーの順序と重複を保持しない（同じキーは最後の値）、`json`は入れた文字列のまま保存する | 他のDBに無い型。アプリが配列・JSONの列の中を検索している箇所（`@>`・`->>`・`ANY()`） | 配列・JSONの列の値の登録・検索。キーの順序に依存した表示 |
| PG-36 | 識別子は引用符なしなら小文字に変換される（`SELECT … FROM Users`は`users`を探す）。引用符付き（`"Users"`）は大文字小文字を区別する | 大文字を含むテーブル名・列名が引用符付きで作られていると、引用符なしのSQLから見えない（`common.md` DB-08） | — |

## 5. 採番・トリガー・DB内ロジック

| ID | 挙動 | 他のDB・アプリの想定との違い | テスト観点 |
|---|---|---|---|
| PG-40 | **シーケンスはロールバックしても戻らない**（`nextval`は取り消されない。採番に欠番が出る）。`serial`は列の既定値`nextval(…)`、`GENERATED ALWAYS AS IDENTITY`は値を指定した登録をエラーにし、`BY DEFAULT`は値を指定できる（指定してもシーケンスは進まないので、後で採番が重複してエラーになることがある）。`CACHE`が1より大きいと、接続ごとに番号を先取りし、番号が登録の順に並ばない（テーブル定義書§2の「値の設定元」と関数・プロシージャ一覧のシーケンス） | 採番が連番であること・登録の順であることに依存した処理（伝票番号の欠番チェック、最大値+1での採番）は現行でも成り立たない | 登録の失敗の後の採番（欠番）。IDを指定したデータ投入の後の登録（`BY DEFAULT`・`serial`での重複） |
| PG-41 | **BEFOREの行トリガーは`NEW`を書き換えて保存する値を変えられる**（更新日時の自動設定等）。`RETURN NULL`ならその行の操作を取りやめる（エラーにならない）。AFTERのトリガーの戻り値は無視される。`FOR EACH STATEMENT`は文ごとに1回だけ動き、`NEW`・`OLD`が無い（遷移表`REFERENCING`を除く）。同じ契機のトリガーは**名前の順**に動く。`ALTER TABLE … DISABLE TRIGGER`・`session_replication_role = replica`で止まる（テーブル定義書§5） | MySQLは1つの契機にトリガー1つ（8.0で複数可、`FOLLOWS`で順序）、SQL ServerはAFTERの文トリガー（`INSERTED`/`DELETED`）が中心 | トリガーが書き換える列の値（アプリが指定した値が保存されないこと）、行の操作を取りやめる条件、複数行を一度に更新したときの動き |
| PG-42 | 関数（`FUNCTION`）は呼び出した側のトランザクションの中で動き、中で`COMMIT`できない。プロシージャ（`PROCEDURE`。11以降、`CALL`で呼ぶ）は中で`COMMIT`・`ROLLBACK`できる（呼び出し側がトランザクションを開いていない場合だけ） | — | プロシージャの途中で失敗したときに、どこまでの変更が残るか |
| PG-43 | **PL/pgSQLの`EXCEPTION WHEN`で例外を捕捉すると、そのブロック（`BEGIN`〜`EXCEPTION`）の中の変更は取り消され、処理は続く**（ブロックの開始時点のセーブポイントに戻る）。捕捉しなければ、呼び出した文全体が失敗する | SQL Serverの`TRY…CATCH`は変更を取り消さない（`XACT_ABORT`による）。捕捉した後に「途中まで登録されている」と想定していると食い違う | 関数の中でエラーになる入力（一意制約違反等）で、どの変更が残り、何が返るか |
| PG-44 | 関数の揮発性（`VOLATILE`・`STABLE`・`IMMUTABLE`）。`IMMUTABLE`・`STABLE`と宣言された関数は、同じ引数なら同じ結果とみなされ、呼ばれる回数が減ったり、式索引に使えたりする。実際には結果が変わる関数（現在時刻・テーブルの値を使う）を`IMMUTABLE`と宣言していると、古い結果が使われる（関数・プロシージャ一覧の「揮発性」） | — | 宣言と中身が合わない関数を使う検索の結果 |
| PG-45 | `SECURITY DEFINER`の関数は所有者の権限で動き、呼び出した利用者が直接は触れないテーブルも読み書きできる。`search_path`を固定していない`SECURITY DEFINER`の関数は、呼び出し側が置いた同名のテーブル・関数を使う恐れがある（セキュリティ上の懸念点） | — | （仕様書の「セキュリティ上の懸念点」と台帳に記録する） |
| PG-46 | マテリアライズドビューは`REFRESH MATERIALIZED VIEW`を実行した時点の結果を保持する（自動では更新されない）。ビューの列は作成時に決まり、元のテーブルに列を追加しても`SELECT *`のビューには増えない | — | マテリアライズドビューを使う画面・帳票の値が、いつの時点のものか |
| PG-47 | 外部キーの`DEFERRABLE INITIALLY DEFERRED`は、確認をコミットの時まで遅らせる（途中で親の無い行を作れる）。`NOT VALID`の制約は既存の行を確かめていない。`ON DELETE CASCADE`・`SET NULL`は関連する行を連鎖して削除・更新する（テーブル定義書§3） | MySQLのMyISAMは外部キーを無視する | 親を削除したときの子の行、制約違反がコミットの時に出る処理 |

## 6. トランザクション・並び順・その他のSQL

| ID | 挙動 | 他のDB・アプリの想定との違い | テスト観点 |
|---|---|---|---|
| PG-50 | **トランザクションの中で文がエラーになると、そのトランザクションは以後の文をすべて拒否する**（`current transaction is aborted, commands ignored until end of transaction block`）。続けるにはセーブポイントまで戻すか、ロールバックする（`common.md` DB-24） | MySQL・SQL Server（`XACT_ABORT OFF`）は、エラーの文だけが失敗して後続の文を実行できる。アプリが「一意制約違反を捕まえて別の処理を続ける」作りだと、PostgreSQLでは後続が失敗する（現行のバグの温床） | 一意制約違反・外部キー違反の後に同じトランザクションで続く処理 |
| PG-51 | 分離レベルの既定は`READ COMMITTED`（文ごとにコミット済みのデータを見る）。読み取りは書き込みを待たない（MVCC）。同じ行の更新は先のトランザクションの終了を待ち、`REPEATABLE READ`以上では更新の競合でエラー（`could not serialize access`）になる | SQL Serverの既定（スナップショットが無効）は読み取りが書き込みを待つ。MySQL InnoDBの既定は`REPEATABLE READ` | 同じデータの同時更新（`common.md`の排他、共通機能仕様書の楽観ロック） |
| PG-52 | `SELECT … FOR UPDATE`は行をロックする。`NOWAIT`はロック中ならすぐエラー、`SKIP LOCKED`はロック中の行を飛ばす（キューの取り出し） | — | 同時に同じ行を取り出す処理 |
| PG-53 | **`GROUP BY`のある`SELECT`では、`GROUP BY`にも集計関数にも無い列を`SELECT`・`ORDER BY`に書くとエラー**（`must appear in the GROUP BY clause or be used in an aggregate function`。`GROUP BY`に主キーがある表の列は書ける）。`SELECT DISTINCT`では、`ORDER BY`の列が`SELECT`に無いとエラー | MySQLは`sql_mode`に`ONLY_FULL_GROUP_BY`が無ければ通る。MySQL向けに書かれたアプリの一覧で、一部の見出しの並べ替えだけが必ず失敗することがある（現行のバグの温床。Dolibarrの検証 SCR-068） | 一覧の全ての見出しの並べ替えを1回ずつ流す |
| PG-55 | **`ORDER BY`の無い`SELECT`の行の順序は保証されない**（更新・`VACUUM`・実行計画の変化で変わる）。`ORDER BY`のキーが同じ値の行の順序も保証されない | MySQL InnoDBは主キーの順に返ることが多く、アプリがそれに依存しやすい | 並び順を期待値にするテストは、仕様書に並び順のキーが書かれている場合に限る。同じキーの行が複数ある場合は順序を期待値にしない |
| PG-56 | **NULLは昇順で最後、降順で最初に並ぶ**（`NULLS FIRST`・`NULLS LAST`で変えられる） | MySQL・SQL ServerはNULLを昇順で最初に並べる | NULLを含む列での並べ替え |
| PG-57 | `LIMIT`・`OFFSET`は`ORDER BY`と一緒でないと、どの行が返るかが決まらない（PG-55）。`OFFSET`が大きいと遅い | — | ページングの境界（同じ並びのキーの行がページをまたぐ場合）。重なり・抜けの再現は、20件ずつなら100件ほど作る（balakaの検証で、45件では出ず100件で出た） |
| PG-58 | `boolean`型（`true`・`false`・NULL）。アプリへは`t`・`f`（PHPの`pgsql`拡張）や`true`・`false`で返る。`smallint`等で0/1を持つ設計と混在しやすい（`common.md` DB-06） | MySQLの`BOOLEAN`は`tinyint(1)` | 真偽値の項目の表示・検索 |
| PG-59 | `INSERT … ON CONFLICT DO UPDATE/NOTHING`（登録か更新）、`RETURNING`（登録・更新した行の値を返す）、`MERGE`（15以降） | MySQLの`ON DUPLICATE KEY UPDATE`・`REPLACE`と、どの一意制約を見るかが違う（`ON CONFLICT`は指定した制約だけ） | 重複したキーでの登録の結果 |
| PG-64 | `TRUNCATE … CASCADE`は、外部キーで参照しているテーブルを**たどって全部**空にする。`ON DELETE`の指定（`SET NULL`・`RESTRICT`）は関係ない | 1つの表を消すつもりの取込・初期化で、無関係に見える表まで空になる | `BEGIN; TRUNCATE 表 CASCADE; ROLLBACK;`の`NOTICE`で範囲を見る（テスト環境で）。書出→取込の前後で全部の表の件数を比べる（balakaの検証で、1つの表から45の表に及んだ） |

## 7. 運用・環境

| ID | 挙動 | 他のDB・アプリの想定との違い | テスト観点 |
|---|---|---|---|
| PG-60 | 統計（`pg_class.reltuples`・`n_live_tup`）は推定値。テーブル定義書の件数の目安は`ANALYZE`の時点の推定 | — | — |
| PG-61 | `search_path`（既定は`"$user", public`）でスキーマを省略した名前の解決先が決まる。ロール・関数ごとに設定できる | スキーマを省略したSQLが、接続するロールによって別のテーブルを指すことがある | — |
| PG-62 | `LISTEN`/`NOTIFY`、`pg_cron`・OSのcronからの`psql`、外部データラッパー（`postgres_fdw`等）は、アプリのソースに現れないDBの外との連携・定期処理になる（`common.md` DB-09） | — | （`kickoff-spec`で拡張機能と定期処理を棚卸しし、外部連携・バッチの仕様単位にする） |
| PG-63 | 拡張機能（`citext`・`pgcrypto`・`pg_trgm`・`unaccent`・`uuid-ossp`）の関数・型・演算子は、拡張機能が入っていないDBでは動かない。テスト用のDBにも同じ拡張機能を入れる | — | テスト用のDBの拡張機能が現行と同じこと（`docs/03_テスト基盤設計書.md`） |

## 8. テストで、DBエラーと同時実行を安全に起こす

コードを変えず、表の定義も変えずに、途中の失敗・待ちを決まった場所で起こす方法（EC-CUBE 2の検証で、バッチの2件が5回連続して安定した）。

1. テストの側の接続で`BEGIN`し、**自分が作った行だけ**を`SELECT … FOR UPDATE`でロックする。
2. 現行の処理（バッチ・画面の要求）を起動する。同じ行を更新するところで待つ。
3. `pg_stat_activity`（`wait_event_type = 'Lock'`）と`pg_blocking_pids(pid)`で、**自分の接続が待たせている**プロセスだけを特定する。
4. 目的で分ける。
   - DBエラーを起こす: `pg_cancel_backend(pid)`でその文だけを取り消す（`canceling statement due to user request`）。接続ごと切る`pg_terminate_backend`は使わない。
   - 同時実行を確かめる: 待っている間に2つ目を起動し、`ROLLBACK`か`COMMIT`で放して結果を見る。
5. 失敗しても必ず`ROLLBACK`して接続を閉じる（`finally`）。ロックが残ると、後のテストが全部待つ。

- 待ちは固定時間でなく、手順3の問い合わせが1件になるまで繰り返して待つ（上限を付ける）。
- 基準の行・表の全体はロックしない。`lock_timeout`・`statement_timeout`を現行のDBに設定している場合は、先にそちらで失敗するので値を確かめる。
