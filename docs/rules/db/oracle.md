# DB移行ルール: Oracle → PostgreSQL

接頭辞: `ORA-`。現行DBがOracleの場合に、`common.md`に加えて適用する。書式は`README.md`参照。
「検出」欄のIDは`scripts/rule-check/oracle.patterns`のパターンIDと対応する。
`ORA-90`・`ORA-91`は検出専用のID（`ORA-90`: DDL・`columnDefinition`へのOracle固有の型名の残存。対応する
ルールは§6・§8。`ORA-91`: orafceの使用。§9）。

> 本キット（strangler-kit-ro）での読み方: 「違い」欄を現行（Oracle）の挙動として仕様書の「現行DB固有の挙動への依存」の章（画面はリクエスト仕様書§8）に書き、「テスト観点」を
> テストに加える。「移行ルール」「検出」欄は移行先での扱いであり使わない（`README.md`）。

## 1. NULLと空文字

| ID | 違い | 移行ルール | 検出 | テスト観点 |
|---|---|---|---|---|
| ORA-01 | Oracleは空文字`''`をNULLとして保存する。PostgreSQLでは`''`とNULLは別物。そのため**Oracleの既存データに`''`は存在しない** | 既定値: 新システムでも書き込み時に`''`をNULLへ正規化し、既存データと表現を揃える（§5で決定。DB-02）。`LENGTH('')`もOracleではNULLになる点に注意 | レビュー | 未入力で登録→未入力を条件にした検索。**現行が必須チェックをNOT NULL制約に頼っていた場合、PostgreSQLでは`''`が制約を通過してしまう**ため、空文字での登録がエラーになること |
| ORA-02 | `'a' \|\| NULL`はOracleでは`'a'`、PostgreSQLではNULL | 文字列連結は`concat()`を使うか`coalesce`で囲む（JavaやJPQLで連結する場合も同様に確認する） | レビュー | NULLを含む列同士を連結して表示する項目 |
| ORA-03 | `GREATEST`/`LEAST`は、OracleではNULLが1つでもあるとNULL。PostgreSQLはNULLを無視する | 使用箇所を個別に確認し、Oracleと同じ結果が必要なら明示的にNULL判定する | `ORA-03` | 引数の一部がNULL |
| ORA-04 | `DECODE(x, NULL, ...)`はNULL同士を一致とみなす。`CASE x WHEN NULL`はPostgreSQLでもOracleでも一致しない | `DECODE`を`CASE`に置き換える際、NULL比較は`WHEN x IS NULL`と書く | `ORA-40` | DECODEの比較対象がNULLのデータ |
| ORA-05 | 複数列の一意制約で、Oracleは「NULLでない列の値が同じで残りがNULL」の行を重複とみなす。PostgreSQLは重複とみなさない | 該当する一意制約は`UNIQUE NULLS NOT DISTINCT`（PostgreSQL 15以降）で再現するか、§5で許容を決める（DB-25） | レビュー | 一部NULLの組み合わせで重複登録 |

## 2. 日付・時刻

| ID | 違い | 移行ルール | 検出 | テスト観点 |
|---|---|---|---|---|
| ORA-10 | **Oracleの`DATE`は時・分・秒を持つ**。PostgreSQLの`date`は日付のみで、変換すると時刻が消える | 原則`timestamp(0)`に対応させる。時刻が常に0時であることを現行データ・コードで確認できた列のみ`date`にし、`04`に根拠を書く | レビュー（`04`の型対応） | 時刻付きで登録されたデータの表示・並び順・期間検索 |
| ORA-11 | `ADD_MONTHS`は月末日を月末日に寄せる（2/29の1か月後は3/31）。PostgreSQLの`+ interval '1 month'`は3/29になる。`MONTHS_BETWEEN`・`LAST_DAY`も同等の関数が無い | 月の加減算・月数計算は、Oracleの仕様を再現したJava側の共通関数で行う（場当たりに`plusMonths`を使わない。`plusMonths`もPostgreSQLと同じ挙動でOracleとは異なる） | `ORA-11` | 月末日（28/29/30/31日）を起点とした月加算、うるう年 |
| ORA-12 | `SYSDATE`はDBサーバーのOS時刻で、SQL文ごとに評価される。PostgreSQLの`now()`はトランザクション開始時刻で固定され、セッションのタイムゾーン設定に従う | 現在時刻はJava側（`Clock`をDI）で取得し、DB関数に頼らない。タイムゾーンは§5で統一（DB-04） | `ORA-12` | 日付境界をまたぐ時刻での登録 |
| ORA-13 | 日付同士の引き算はOracleでは日数（小数）、PostgreSQLの`timestamp`同士では`interval`。`日付 + 1`はOracleでは1日後 | 日付計算はJava（`java.time`）で行う | レビュー | 日数計算の端数（時刻差を含む場合） |
| ORA-14 | `TIMESTAMP(9)`はナノ秒まで保持できる。PostgreSQLはマイクロ秒まで | 端数の切り捨てを許容するかを§5または`04`に明記する | レビュー | — |
| ORA-15 | 日付と文字列の暗黙変換（`WHERE 日付列 = '2024/01/01'`）や、書式を省略した`TO_CHAR`/`TO_DATE`は、Oracleのセッション設定（`NLS_DATE_FORMAT`）に依存する | 書式を必ず明示する。現行の`NLS_DATE_FORMAT`は`kickoff-migration`で`01_legacy_architecture_overview.md`に記録し、表示形式の現新一致の根拠にする | `ORA-15` | 現行画面の日付表示形式との一致 |
| ORA-16 | `TO_CHAR(日付, 'D')`の曜日番号は、Oracleでは`NLS_TERRITORY`に依存する（日本では日曜=1）。PostgreSQLは常に日曜=1 | 曜日の判定はJava（`DayOfWeek`）で行う | レビュー | 曜日による条件分岐 |
| ORA-17 | `TIMESTAMP WITH TIME ZONE`/`WITH LOCAL TIME ZONE` | `timestamptz`に対応させる。表示時のタイムゾーン変換が現行と一致するか確認する | レビュー | — |

## 3. 数値

| ID | 違い | 移行ルール | 検出 | テスト観点 |
|---|---|---|---|---|
| ORA-20 | 精度指定のない`NUMBER`は小数も保持できる | `numeric`に対応させる（整数型にしない）。現行データに小数が無いことを確認できた場合のみ整数型にする | レビュー | — |
| ORA-21 | `NUMBER(p,0)`を`integer`/`bigint`にすると、PostgreSQLでもJavaでも**整数同士の除算は切り捨て**になる（Oracleの`NUMBER`同士の除算は小数になる） | 型対応表（§5）で`NUMBER(p,0)`の対応先を決める。除算を含む計算は`BigDecimal`で行う（DB-23） | レビュー | 割り切れない除算を含む計算結果 |
| ORA-22 | フラグを`NUMBER(1)`や`CHAR(1)`の`'Y'/'N'`で表現していることが多い（Oracle 23ai未満には`BOOLEAN`型が無い） | `boolean`に変換するか踏襲するかを§5で統一する（DB-06）。変換する場合は変換要件に記録する | レビュー | — |
| ORA-23 | `BINARY_FLOAT`/`BINARY_DOUBLE`・`FLOAT`。PostgreSQLの`double precision`に対する`round`は偶数への丸めになりうる | 金額・数量など厳密さが必要な値は`numeric`と`BigDecimal`に限定する | レビュー | 丸め境界（.5） |

## 4. 文字列・文字コード（日本語システムでは特に重要）

| ID | 違い | 移行ルール | 検出 | テスト観点 |
|---|---|---|---|---|
| ORA-30 | `VARCHAR2(n)`の上限は、`NLS_LENGTH_SEMANTICS`や列定義（`n BYTE`/`n CHAR`）によりバイト数の場合がある。PostgreSQLの`varchar(n)`は文字数 | 現行の単位を`kickoff-migration`で確認し、新システムの上限を§5で決める（DB-05）。バイト数制限を再現する場合はバリデーションで行う | `ORA-90` | 全角のみ・半角のみ・混在で上限ちょうど／上限+1 |
| ORA-31 | 現行DBの文字コードが`JA16SJIS`/`JA16SJISTILDE`/`JA16EUC`等の場合、UTF-8への変換で波ダッシュ（〜 U+301C／～ U+FF5E）、全角マイナス（− U+2212／－ U+FF0D）、`‖`、`¢`、`£`、`¬`、機種依存文字、外字が化けたり別の文字になる | 変換表（どちらのコードポイントに寄せるか、外字の扱い）を§5で決め、変換要件に記録する | レビュー | 上記の文字を含むデータの表示・検索 |
| ORA-32 | Oracleの既定の並び順（`NLS_SORT=BINARY`）はバイナリ順。PostgreSQLはDB作成時のロケールに従う | 既定値: PostgreSQLの照合順序を`C`に固定し、バイナリ順を再現する（§5で決定。DB-03）。現行が`NLS_SORT`を言語順に設定していた場合は別途検討する | テスト | 英大文字・小文字・数字・記号・全角/半角・かな/漢字の混在データの並び順 |
| ORA-33 | PostgreSQLの`LIKE`は`\`が既定のエスケープ文字。Oracleには既定のエスケープ文字が無い | 検索語を`LIKE`に埋め込む処理を共通化し、`%`・`_`・`\`をエスケープする | レビュー | `%`・`_`・`\`を含む検索語 |
| ORA-34 | `SUBSTR(s, 0, n)`は、Oracleでは開始位置0を1とみなしてn文字返す。PostgreSQLは開始位置0だとn-1文字しか返さない。負の開始位置（末尾から数える）はPostgreSQLでは使えない | 開始位置は1以上にする。末尾からの切り出しは`right()`等を使う | `ORA-34` | 該当する切り出しを含む表示項目 |
| ORA-35 | `CHAR(n)`は末尾が空白で埋められ、比較時の扱いがDB製品で異なる | 原則`varchar`に対応させ、データ移行時に末尾空白を除去するかを変換要件に記録する | レビュー | 末尾空白を含む値での検索・一致判定 |
| ORA-36 | `INSTR`（開始位置・出現回数の引数あり）、`REGEXP_LIKE`等の正規表現関数、`LISTAGG`/`WM_CONCAT` | `strpos`・`~`演算子（PostgreSQL 15以降は`regexp_like`も可）・`string_agg`等へ置き換える。引数の意味の違いを確認する | `ORA-36` | — |

## 5. SQL構文・挙動

| ID | 違い | 移行ルール | 検出 | テスト観点 |
|---|---|---|---|---|
| ORA-40 | `NVL`/`NVL2`/`DECODE` | `coalesce`/`CASE`へ。DECODEのNULL比較に注意（ORA-04） | `ORA-40` | — |
| ORA-41 | `ROWNUM`によるページング・件数制限。`ROWNUM`は`ORDER BY`より先に評価されるため、`WHERE ROWNUM <= 10 ORDER BY ...`は「並べ替え後の上位10件」ではない | `LIMIT`/`OFFSET`、JPAの`Pageable`へ。**現行がこの評価順の罠を含む場合、現行の実際の結果がどうなっているかを確認し、現新一致させるか不具合として修正するかを未確定事項にする** | `ORA-41` | ページ境界の件数・並び順 |
| ORA-42 | `(+)`による外部結合 | `LEFT JOIN`/`RIGHT JOIN`へ。`(+)`の付いている側が結合される側（NULLになりうる側）であることに注意 | `ORA-42` | 結合先が存在しないデータの表示 |
| ORA-43 | `FROM DUAL`、`seq.NEXTVAL`/`CURRVAL`、`MINUS` | `FROM`省略、`nextval('seq')`、`EXCEPT`へ | `ORA-43` | — |
| ORA-44 | `CONNECT BY`/`START WITH`/`LEVEL`/`SYS_CONNECT_BY_PATH`による階層問い合わせ | `WITH RECURSIVE`へ。兄弟間の並び順（`ORDER SIBLINGS BY`）の再現に注意 | `ORA-44` | 階層の深さ・兄弟の並び順 |
| ORA-45 | `MERGE INTO` | PostgreSQL 15以降の`MERGE`、または`INSERT ... ON CONFLICT`へ | `ORA-45` | — |
| ORA-46 | 型の暗黙変換（`WHERE 文字列列 = 123`等）。Oracleは変換してくれるがPostgreSQLはエラーになる | ネイティブSQLでは型を一致させる（DB-20） | テスト | — |
| ORA-47 | オプティマイザヒント`/*+ ... */` | PostgreSQLでは無視される（コメント扱い）。削除し、性能が必要なら索引設計で対応する | `ORA-47` | — |
| ORA-48 | `SELECT ... FOR UPDATE WAIT n` | PostgreSQLに`WAIT n`は無い。`lock_timeout`の設定で代替する（`NOWAIT`・`SKIP LOCKED`はPostgreSQLにもある） | `ORA-48` | — |
| ORA-49 | 識別子の大文字小文字。引用符なしの識別子はOracleでは大文字、PostgreSQLでは小文字に正規化される。Oracleで`"MixedCase"`のように引用符付きで作られた名前は要注意 | 小文字スネークケースに統一する（DB-08） | レビュー | — |

## 6. 型・オブジェクトの対応

| ID | 違い | 移行ルール | 検出 | テスト観点 |
|---|---|---|---|---|
| ORA-60 | `CLOB`/`NCLOB`/`LONG`、`BLOB`/`RAW`/`LONG RAW` | `text`、`bytea`へ。`@Lob`は使わない（DB-22）。`RAW(16)`でGUIDを持つ場合は`uuid`も検討し、変換要件に記録する | `ORA-90`、`DB-22` | — |
| ORA-61 | 関数索引（`UPPER(col)`等）・仮想列 | PostgreSQLの式索引・生成列（`GENERATED ALWAYS AS ... STORED`）へ | レビュー | — |
| ORA-62 | シノニム・DBリンク | 他スキーマ・他DBへの依存として`01_legacy_architecture_overview.md`の外部連携に記録する。新システムでは接続先を明示する | レビュー | — |
| ORA-63 | マテリアライズドビュー | PostgreSQLのマテリアライズドビューは自動リフレッシュが無い。リフレッシュ方式（定期/都度）を決めるか、通常のクエリで代替する | レビュー | 元データ更新直後の表示 |
| ORA-64 | パーティション表 | 移行後に必要かを判断する（画面移行の範囲では原則不要）。必要なら`04`に記載する | レビュー | — |

## 7. DB内ロジック（PL/SQL）

アプリのソースを読んでも見えない「隠れ仕様」の温床。`legacy-analyzer`は画面が使うテーブルについて、
以下を必ず確認する（DB-09）。

| ID | 対象 | 移行ルール | 検出 | テスト観点 |
|---|---|---|---|---|
| ORA-70 | トリガー（監査列の設定、採番、派生値の計算、他テーブルへの連鎖更新、入力チェック） | Service層で同じ処理を行う（既定値。§5で決定）。トリガーが行っていた入力チェックはバリデーションとして`01` §4に記載する | レビュー | トリガーが設定していた値が同じになること |
| ORA-71 | ストアドプロシージャ・関数・パッケージ | 業務ロジックとして`01` §6に記載し、Service層へ移す。パッケージ変数（セッション内で保持される状態）に依存する処理は特に注意する | レビュー | — |
| ORA-72 | 自律型トランザクション（`PRAGMA AUTONOMOUS_TRANSACTION`。ロールバックされてもログだけ残す等） | Springの`@Transactional(propagation = REQUIRES_NEW)`で再現する | レビュー | 処理がエラーで取り消された場合にも残るべき記録が残ること |
| ORA-73 | `DBMS_JOB`/`DBMS_SCHEDULER`のジョブ、`UTL_FILE`/`UTL_MAIL`等の外部入出力 | 画面を伴わない機能として`01_legacy_architecture_overview.md`のバッチ・外部連携に記録する（画面移行の範囲外。扱いをユーザーに確認する） | レビュー | — |

## 8. 型対応表の既定値（§5の叩き台）

`scaffold-foundation`はこの表を叩き台として`docs/02_foundation_design.md` §5の型対応表を作り、
ユーザーに確認する。

| Oracle | PostgreSQL（既定値） | 注意 |
|---|---|---|
| `VARCHAR2(n)` / `NVARCHAR2(n)` | `varchar(n)` | ORA-30（バイト数か文字数か）。上限の単位を変える場合は`n`を見直す |
| `CHAR(n)` / `NCHAR(n)` | `varchar(n)` | ORA-35（末尾空白） |
| `NUMBER` | `numeric` | ORA-20 |
| `NUMBER(p,s)`（s>0） | `numeric(p,s)` | — |
| `NUMBER(p,0)` p≦9 | `integer` | ORA-21（除算） |
| `NUMBER(p,0)` 10≦p≦18 | `bigint` | ORA-21 |
| `NUMBER(p,0)` p≧19 | `numeric(p)` | — |
| フラグ用の`NUMBER(1)`/`CHAR(1)` | `boolean` | ORA-22。変換要件に記録 |
| `DATE` | `timestamp(0)` | ORA-10 |
| `TIMESTAMP(n)` | `timestamp(n)`（n≦6） | ORA-14 |
| `TIMESTAMP WITH (LOCAL) TIME ZONE` | `timestamptz` | ORA-17 |
| `BINARY_FLOAT` / `BINARY_DOUBLE` | `real` / `double precision` | ORA-23 |
| `CLOB` / `NCLOB` / `LONG` | `text` | ORA-60 |
| `BLOB` / `RAW` / `LONG RAW` | `bytea` | ORA-60 |

## 9. 使わないもの

- **orafce（Oracle互換関数・型を追加するPostgreSQL拡張）は使わない。** 理由:
  - 本ツールキットは現行SQLを移植せずJPA・Service層で書き直す方式であり（DB-20）、「OracleのSQLを
    そのまま動かせる」というorafceの利点が活きない。むしろ現行SQLの貼り付けを誘発する。
  - 最も危険な違い（空文字とNULL、並び順、タイムゾーン、整数除算、トランザクション内エラーの挙動、
    PL/SQL・トリガー）は解決しない。関数名が同じで動くため「互換になった」と誤認しやすい。
  - 本番・ローカル・Testcontainersのすべてに拡張の導入が必要になり、新システムにOracle依存が残り続ける。
  - 帳票・バッチ等で大量のSQLを書き直さずに移したい事情がある場合も、画面移行の範囲外として
    別途判断する（本ツールキットの既定には含めない）。

## 10. 現状把握に使うツール（任意）

- **ora2pg**（`SHOW_REPORT --estimate_cost`）: 現行DBに接続できる場合、オブジェクト数とPL/SQLの移行難易度の
  見積もりを`kickoff-migration`で取得すると、Wave分けの判断材料になる。スキーマ変換の叩き台DDLの生成にも
  使えるが、出力をそのまま採用せず§5の型対応表に沿って修正すること。
- **Oracle Free（Dockerイメージ。例: `gvenzl/oracle-free`）**: 現新比較検証で、同じデータに対する現行の
  実際の結果を確認したい場合に使う。
