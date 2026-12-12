# DB移行ルール: SQL Server → PostgreSQL

接頭辞: `MSS-`。現行DBがSQL Serverの場合に、`common.md`に加えて適用する。書式は`README.md`参照。
「検出」欄のIDは`scripts/rule-check/sqlserver.patterns`のパターンIDと対応する。`MSS-90`は検出専用のID
（DDL・`columnDefinition`へのSQL Server固有の型名の残存。対応するルールは§6・§8）。

> 本キット（strangler-kit-ro）での読み方: 「違い」欄を現行（SQL Server）の挙動として仕様書の「現行DB固有の挙動への依存」の章（画面はリクエスト仕様書§8）に書き、「テスト観点」を
> テストに加える。「移行ルール」「検出」欄は移行先での扱いであり使わない（`README.md`）。

> 本ルール集はSmartStoreNET検証（2026-11）でAIが作成した叩き台であり、実案件での確認を経ていない。
> 実案件で使う前に、現行DBの照合順序・バージョンに照らしてレビューすること。

## 1. 照合順序・比較（最も影響が大きい）

| ID | 違い | 移行ルール | 検出 | テスト観点 |
|---|---|---|---|---|
| MSS-01 | **SQL Serverの既定の照合順序（`SQL_Latin1_General_CP1_CI_AS`・`Japanese_CI_AS`等の`_CI_`）は大文字小文字を区別しない。** `=`・`LIKE`・`ORDER BY`・`GROUP BY`・**一意制約**が大文字小文字を同一視する。PostgreSQLの既定は区別する | 現行DB・列の照合順序を`kickoff-migration`で確認し、区別しない比較が業務上必要な列（ログインID・メールアドレス・コード値・検索対象等）を§5で決める。既定値: 該当列は比較・一意制約を`lower()`で行う（式索引`UNIQUE (lower(col))`）か`citext`型にする。照合順序`_AI_`（アクセント無視）・`_KS_`（かな区別）・`_WS_`（全角半角区別）も同様に確認する（日本語の照合順序では全角/半角・ひらがな/カタカナを同一視する設定がある） | レビュー | 大文字小文字だけが違う値での検索・ログイン・重複登録。日本語の照合順序の場合は全角/半角・かなの違い |
| MSS-02 | **末尾の空白を無視して比較する**（`'abc' = 'abc  '`が真）。`LEN()`も末尾の空白を数えない。PostgreSQLの`varchar`は区別する | 末尾空白を含むデータがあり得る列は、比較前に`rtrim`するか、データ移行時に除去するかを決め、変換要件に記録する | テスト | 末尾空白を含む値での一致判定・長さチェック |
| MSS-03 | `LIKE`の`[...]`は文字クラス（`[a-c]`、`[^0-9]`）。PostgreSQLの`LIKE`では普通の文字。エスケープも異なる（SQL Serverは`[%]`でエスケープできる） | 検索語を`LIKE`に埋め込む処理を共通化し、`%`・`_`・`\`をエスケープする（ORA-33と同じ）。現行が`[`を含む検索語をどう扱っていたかを確認する | `MSS-03` | `[`・`]`・`%`・`_`を含む検索語 |
| MSS-04 | 並び順。`_CI_`照合順序の並び順は大文字小文字を同一視し、言語規則に従う。PostgreSQLの`C`照合順序はバイト順 | DB-03で決める。現行の並び順を再現する場合はICU照合順序の利用を検討する（`C`で固定すると大文字・小文字・記号の並びが現行と変わる） | テスト | 大文字小文字・記号・全角半角の混在データの並び順 |
| MSS-05 | **一意制約・一意索引でNULLを1件しか許さない**（NULL同士を重複とみなす）。PostgreSQLは複数のNULLを許す | NULLを許す列の一意制約は`UNIQUE NULLS NOT DISTINCT`（PostgreSQL 15以降）で再現する（DB-25）。現行がフィルタ付き索引（`WHERE col IS NOT NULL`）で複数NULLを許していた場合はそれに合わせる | レビュー | NULLを2件登録 |

## 2. 日付・時刻

| ID | 違い | 移行ルール | 検出 | テスト観点 |
|---|---|---|---|---|
| MSS-10 | `datetime`は精度が1/300秒（末尾が.000/.003/.007に丸められる）。`smalldatetime`は分単位 | `datetime`→`timestamp(3)`、`smalldatetime`→`timestamp(0)`。丸めの違いで比較結果が変わる箇所（同時刻判定・範囲検索の境界）を確認する | レビュー | ミリ秒単位の境界での範囲検索 |
| MSS-11 | `datetime2(7)`は100ナノ秒まで。PostgreSQLはマイクロ秒まで | `timestamp(6)`へ。端数の切り捨てを許容するか明記する（ORA-14と同じ） | レビュー | — |
| MSS-12 | `datetimeoffset`はオフセットを保持する。PostgreSQLの`timestamptz`はUTCに正規化して保持し、オフセットは保持しない | 元のオフセットが業務上必要なら別列に保持する。不要なら`timestamptz`へ | レビュー | 異なるオフセットで登録した値の表示 |
| MSS-13 | `GETDATE()`・`SYSDATETIME()`はDBサーバーのローカル時刻、`GETUTCDATE()`はUTC。アプリ側も`DateTime.Now`/`DateTime.UtcNow`が混在しやすい | 現在時刻はJava側（`Clock`）で取得する。現行がローカル時刻とUTCのどちらで保存しているかを列ごとに確認し、§5のタイムゾーン方針（DB-04）に合わせる（EFの既定はローカル時刻の`DateTime`、`Kind`は保存されない） | `MSS-13` | 日付境界・夏時間（該当する場合） |
| MSS-14 | `DATEDIFF`は**境界をまたいだ回数**を数える（`DATEDIFF(day, '23:59', '翌日00:01')`は1、`DATEDIFF(year, '12-31', '翌年01-01')`は1）。経過時間ではない | 日数・年数の計算をJavaに移す場合、現行がDATEDIFFの意味（境界の数）で使っていたかを確認し再現する。`DATEADD`の月末の扱い（1/31+1か月=2/28）も確認する | `MSS-14` | 日付・月・年の境界をまたぐ計算、月末日 |
| MSS-15 | `CONVERT(varchar, 日付, 112)`等のスタイル番号による書式変換 | 書式はJava側で明示する。スタイル番号ごとの出力形式を確認する | `MSS-15` | 現行画面の日付表示形式との一致 |

## 3. 数値

| ID | 違い | 移行ルール | 検出 | テスト観点 |
|---|---|---|---|---|
| MSS-20 | `money`/`smallmoney`は小数4桁の固定小数。演算時の丸めが`decimal`と異なる場合がある | `numeric(19,4)`/`numeric(10,4)`へ。計算は`BigDecimal`で行い、現行の丸めを確認する（DB-23） | レビュー | 割り算・掛け算を含む金額計算 |
| MSS-21 | `tinyint`は0〜255（符号なし）。PostgreSQLに符号なし1バイト整数は無い | `smallint`へ（範囲チェックが必要ならCHECK制約） | レビュー | — |
| MSS-22 | `bit`はNULL可能な0/1。EFでは`bool` | `boolean`へ。NULLを許すかを確認する | レビュー | — |
| MSS-23 | `ROUND(x, n, 1)`（第3引数で切り捨て）、`ISNUMERIC`（`'$'`・`'1e5'`・`'.'`も真になる） | 切り捨ては`trunc`、数値判定はJava側で明示的に行う。現行が`ISNUMERIC`の緩い判定に依存していたかを確認する | `MSS-23` | 記号・指数表記を含む入力 |

## 4. 文字列

| ID | 違い | 移行ルール | 検出 | テスト観点 |
|---|---|---|---|---|
| MSS-30 | `nvarchar(n)`の`n`はUTF-16の2バイト単位（サロゲートペアの文字は2つ分）。`varchar(n)`は照合順序のコードページでのバイト数 | `varchar(n)`（文字数）へ。絵文字・JIS第3/4水準等のサロゲートペア文字や、`varchar`列の全角文字で上限が変わる点をDB-05で確認する | テスト | サロゲートペア文字・全角文字で上限ちょうど |
| MSS-31 | `nvarchar(max)`/`varchar(max)`/`ntext`/`text` | `text`へ。`ntext`/`text`は非推奨型で比較・並べ替えができない | `MSS-90` | — |
| MSS-32 | 文字列連結の`+`。`CONCAT_NULL_YIELDS_NULL`がONならNULLが混ざるとNULL（PostgreSQLの`\|\|`と同じ）。`CONCAT()`はNULLを空文字として扱う | ネイティブSQLでは`concat()`か`\|\|`を意図に合わせて選ぶ | レビュー | NULLを含む連結 |
| MSS-33 | `CHARINDEX`・`LEN`（末尾空白を数えない）・`DATALENGTH`・`STUFF`・`REPLICATE`・`FOR XML PATH('')`による文字列結合 | `strpos`・`length`（`rtrim`を考慮）・`octet_length`・`overlay`・`repeat`・`string_agg`へ | `MSS-33` | — |

## 5. SQL構文・挙動

| ID | 違い | 移行ルール | 検出 | テスト観点 |
|---|---|---|---|---|
| MSS-40 | `ISNULL`、`IIF`、`TOP n`、`NEWID()` | `coalesce`、`CASE`、`LIMIT`（JPAでは`Pageable`）、`gen_random_uuid()`へ。`ISNULL`は戻り値の型が第1引数の型になる（`coalesce`は最も優先度の高い型）点に注意 | `MSS-40` | — |
| MSS-41 | `@@IDENTITY`・`SCOPE_IDENTITY()`・`OUTPUT INSERTED.*` | `RETURNING`、JPAの採番へ | `MSS-41` | — |
| MSS-42 | `CROSS APPLY`・`OUTER APPLY`、`PIVOT`/`UNPIVOT` | `LATERAL JOIN`、`CASE`による集計へ | `MSS-42` | — |
| MSS-43 | `WITH (NOLOCK)`・`READUNCOMMITTED`ヒント（未コミットのデータを読む）、ロックによる読み取り待ち（READ COMMITTED SNAPSHOTが無効な場合） | PostgreSQLはMVCCで未コミット読み取りは無い。現行がNOLOCKで「更新中でも止まらずに読む」ことに依存していた処理は、そのままの結果にはならない（コミット済みのデータのみ見える）。業務上問題ないかを確認する | `MSS-43` | 更新と参照の同時実行 |
| MSS-44 | エラー時のトランザクションの継続（`XACT_ABORT OFF`では多くのエラーで後続の文が実行される） | DB-24と同じ。エラーを捕捉して続行する処理を書き換える | レビュー | 一意制約違反後の処理 |
| MSS-45 | 全文検索（`CONTAINS`・`FREETEXT`・全文索引）。PostgreSQLの全文検索は辞書・分かち書きが異なり、**検索結果が一致しない**（日本語は標準で分かち書きされない） | 現行が全文検索を使っている画面は、検索結果の一致をどこまで求めるかを未確定事項にする（pg_bigm等の拡張、または`LIKE`検索への変更を検討） | `MSS-45` | 現行と同じ検索語での結果件数・順位 |
| MSS-46 | 角括弧の識別子（`[Order]`、`[dbo].[Product]`）、既定スキーマ`dbo`、大文字小文字を区別しない識別子 | 小文字スネークケースに統一する（DB-08）。予約語と衝突する名前（`Order`・`User`等）は改名する | `MSS-46` | — |
| MSS-47 | 一時テーブル（`#temp`）・テーブル変数（`@t`）・ストアドプロシージャ・ユーザー定義関数・トリガー | DB-09に従いService層へ移す | `MSS-47` | — |

## 6. 型・オブジェクトの対応

| ID | 違い | 移行ルール | 検出 | テスト観点 |
|---|---|---|---|---|
| MSS-60 | `uniqueidentifier`。**並び順がPostgreSQLの`uuid`と異なる**（SQL Serverは末尾6バイトから比較する） | `uuid`へ。GUID列で並べ替えている箇所（ページングの安定ソートに使っている等）は並び順が変わる | レビュー | GUID列での並べ替え |
| MSS-61 | `rowversion`/`timestamp`（自動更新のバージョン番号。楽観的排他に使う） | JPAの`@Version`列（`bigint`）へ。データ移行時は初期値を与える（変換要件に記録） | レビュー | 同時更新の競合検出 |
| MSS-62 | `varbinary(max)`・`image`、`xml`、`sql_variant`・`hierarchyid`・`geography`/`geometry` | `bytea`、`xml`（またはtext）、個別検討（`hierarchyid`は`ltree`、空間型はPostGIS）。§5で決め、変換要件に記録する | `MSS-90` | — |
| MSS-63 | `IDENTITY`列。データ移行時に`SET IDENTITY_INSERT`で値を保持して投入する | `bigint GENERATED BY DEFAULT AS IDENTITY`またはシーケンス。移行後にシーケンスを最大値に合わせる（DB-07） | レビュー | 移行データの最大ID以降で新規登録 |
| MSS-64 | 計算列（`AS (...) PERSISTED`）、既定値制約（`DEFAULT (getdate())`等） | 生成列（`GENERATED ALWAYS AS ... STORED`）、既定値へ。既定値の関数をPostgreSQLの関数に置き換える | レビュー | — |

## 7. DB内ロジック

| ID | 対象 | 移行ルール | 検出 | テスト観点 |
|---|---|---|---|---|
| MSS-70 | ストアドプロシージャ・ユーザー定義関数（スカラー関数・テーブル値関数）・トリガー・ビュー | DB-09に従いService層へ移す（既定値）。`legacy-analyzer`は画面から呼ばれる関数・プロシージャを§8.1に記載する | レビュー | プロシージャ・関数が返していた結果が同じになること |
| MSS-71 | SQL Server Agentのジョブ | 画面を伴わない機能（バッチ）として`kickoff-migration`で移行単位一覧に記録する | レビュー | — |

## 7.5 プロシージャ・関数・ビューの暗黙の挙動（Kartrisの検証で確認）

現行の仕様書（テーブル定義書・DBオブジェクト仕様書・リクエスト仕様書）では、エラーにならずに値が変わる・行が消える挙動として書く。
どれもKartris（SQL Server 2022）の検証で、現行のバグの原因になった。

| ID | 違い | 移行ルール | 検出 | テスト観点 |
|---|---|---|---|---|
| MSS-72 | プロシージャ・関数の**引数が列より短い**と、渡した値は黙って切り詰められる（`SET ANSI_WARNINGS`の影響を受けない）。逆に引数が列より長く、列の長さを超える値を`INSERT`・`UPDATE`すると実行時エラー。型付きDataSet等のアプリ側のパラメーターの長さでも同じく切り詰められる | 引数と列の長さを揃える。切り詰めに依存していた入力は入力チェックで止める | レビュー | 引数の長さちょうど・1つ超えの値で登録し、DBの値を確かめる |
| MSS-73 | 関数の**戻り値の型**（`nvarchar(n)`・`real`）で値が黙って切れる・丸まる | 戻り値の型を呼び出し側の列に合わせる | レビュー | 戻り値の長さ・精度の境界 |
| MSS-74 | `SUM`・`MAX`等の集計は0行でNULL。`NULL = 0`・`NULL <> 0`は偽（どちらも行が選ばれない） | `coalesce`で既定値を与える | レビュー | 対象の行が0件のときの結果 |
| MSS-75 | `varchar`の引数・変数に`nvarchar`の値を渡すと、照合順序のコードページに無い文字（日本語等）は`?`になる | 型を`nvarchar`（移行先では`text`）に揃える | レビュー | 非ASCII文字の登録・検索 |
| MSS-76 | `SELECT @v = 列 FROM …`は、0行なら変数が**前の値のまま**、複数行なら**最後に読んだ行**の値になる（エラーにならない） | 1行であることを保証するか、集計・`TOP 1 … ORDER BY`で意図を明示する | レビュー | 該当の行が0件・複数件のとき |
| MSS-77 | `ORDER BY`の無い`TOP(n)`・`DISTINCT TOP(n)`・`UPDATE TOP(n)`・`DELETE TOP(n)`は対象の行が定まらない。ビューの中の`TOP 100 PERCENT … ORDER BY`は並び順を保証しない | 並びを明示する（DB-03） | レビュー | 同じ条件の行が複数あるときの結果 |
| MSS-78 | `@@SPID`（接続の番号）を作業用の表のキーにすると、接続プールで同じ番号が使い回され、途中で失敗した処理の行が後の処理に混ざる | 作業用の表をやめるか、一意な値をキーにする | レビュー | 処理の途中で失敗した後の同じ処理 |
| MSS-79 | `WHERE 列 = COALESCE(@p, 列)`（引数が未指定なら絞り込まない、の書き方）は、列がNULLの行を除外する。**テストのデータをDBに直接作るときも同じ**で、この形の条件に使われる列をNULLのままにすると、その行が画面の一覧に出ない（Kartrisの検証（顧客の登録・編集の画面）の注文の表） | `(@p IS NULL OR 列 = @p)`の意図に合わせる | レビュー | 列がNULLの行が、未指定の検索で出るか。テストのデータは条件の列にNULLを入れない |
| MSS-80 | `SUBSTRING(s, 0, n)`は先頭の位置が0のため`n-1`文字を返す | 開始位置を1にする | レビュー | 返る文字数 |
| MSS-81 | `FOR XML PATH('')`による文字列の連結は、`&`・`<`・`>`を実体参照（`&amp;`等）にする（`, TYPE).value(...)`を使わない場合） | `string_agg`へ | レビュー | `&`・`<`を含む値の連結 |
| MSS-82 | 整数の演算の結果の型は、オペランドの大きい方の型になる（`tinyint × smallint`は`smallint`）。結果が型の範囲を超えると算術オーバーフローのエラー | 演算の前に`int`・`bigint`にする | レビュー | 積・和が範囲を超える値 |
| MSS-83 | `@@ERROR`は次の文の実行で0に戻る。`INSERT`の後に`SET @id = SCOPE_IDENTITY()`等を挟んでから`@@ERROR`を見ると、エラーを見逃す | `TRY…CATCH`にする | レビュー | 一意制約違反等のエラー時の後続の処理 |
| MSS-84 | `datetime`の範囲は1753-01-01〜9999-12-31。.NETの`Date`（0001/01/01から）をそのまま引数に渡すと、範囲外は`SqlTypeException`（`SqlDateTime overflow`）になり、その命令は実行されない（同じ保存の他の項目も保存されない）。`datetime2`・`date`は0001年から | 範囲外の日付の入力を画面・サーバーでどう扱うかを書く | 実行 | 1753年より前・9999年の日付の保存 |

## 8. 型対応表の既定値（§5の叩き台）

| SQL Server | PostgreSQL（既定値） | 注意 |
|---|---|---|
| `nvarchar(n)` / `varchar(n)` / `nchar(n)` / `char(n)` | `varchar(n)` | MSS-30（長さの単位）、MSS-02（末尾空白）、MSS-01（照合順序） |
| `nvarchar(max)` / `varchar(max)` / `ntext` / `text` | `text` | MSS-31 |
| `int` / `bigint` / `smallint` | `integer` / `bigint` / `smallint` | — |
| `tinyint` | `smallint` | MSS-21 |
| `bit` | `boolean` | MSS-22 |
| `decimal(p,s)` / `numeric(p,s)` | `numeric(p,s)` | — |
| `money` / `smallmoney` | `numeric(19,4)` / `numeric(10,4)` | MSS-20 |
| `float` / `real` | `double precision` / `real` | ORA-23と同じ注意（丸め） |
| `datetime` | `timestamp(3)` | MSS-10 |
| `datetime2(n)` | `timestamp(n)`（n≦6） | MSS-11 |
| `smalldatetime` | `timestamp(0)` | MSS-10 |
| `date` / `time(n)` | `date` / `time(n)`（n≦6） | — |
| `datetimeoffset` | `timestamptz` | MSS-12 |
| `uniqueidentifier` | `uuid` | MSS-60 |
| `varbinary(n)` / `varbinary(max)` / `image` | `bytea` | MSS-62 |
| `rowversion` / `timestamp` | `bigint`（JPAの`@Version`） | MSS-61 |
| `xml` | `xml` | MSS-62 |

## 9. 現状把握に使うツール（任意）

- SQL Serverに接続できる場合: `sys.tables`・`sys.columns`・`sys.indexes`で全テーブル・列・照合順序
  （`collation_name`）・索引を一覧にできる。照合順序（MSS-01）は列ごとに異なりうるため、DB既定だけでなく列単位で確認する。
- DDLがソースに無い場合（ORMのコードファーストで作られている等）は、ORMのマッピング定義（EF6なら`EntityTypeConfiguration`・
  `ToTable`・`HasMaxLength`・`HasPrecision`）とマイグレーションから列定義を読み取る。
