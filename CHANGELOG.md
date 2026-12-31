# 変更履歴

現新橋 RO（strangler-kit-ro）の版ごとの変更を記録します。形式は [Keep a Changelog](https://keepachangelog.com/ja/1.1.0/) に倣い、
版は [セマンティック バージョニング](https://semver.org/lang/ja/) で付けます（上げ方は README の「版とリリース」）。

キットの改善を取り込むときは、同じコミットで「未リリース」の節に1行足します。リリースのときに節を版の番号と日付に改めます。

## [未リリース]

### 変更

- 改修の`tasks`のテンプレート（プリセット0.7.0）に、5回の連続実行、廃止するテストの扱い、テーブルを足したときの定義書・一覧・基準の照合、適用の後の`check_readability.py`を足した（balakaの改修002のレビューで抜けていた）。
- 正本の書き換えのテンプレートに、足した値・消した文の名前で直す先を探す表を足した（コード値一覧・メッセージ一覧・テーブル定義書が漏れた）。
- `check_change.py`: `--after`と適用済みの判定は、適用の後に入れた文の区切りの`<br>`を無いものとして比べる（改修001の表が後から「問題16件」になっていた）。受け口を丸ごと無くすときの節の削除・置き換え、連鎖する行番号、`--citations`の基点（mainが無ければmaster）。
- 改修で正本を書き換える表のファイル名を日本語にした（`canon-delta.md`→`正本の書き換え.md`、`canon-delta-citations.md`→`正本の書き換え_行番号.md`）。表はこの2つだけにし、後から見つかった分は続きの番号で足す。`check_change.py --citations --emit`も、もうあるファイルに続きの番号で足す（balakaの改修001。追加のたびに別のファイルになり5つに増えた）。
- 改修の後のテストは、全件が30分を超える場合は影響する範囲だけを流し、全件は節目（リリース前・定期）に回す（`docs/rules/test_execution.md` §1.1。改修の手順書・プリセットも同じ）。

### 追加

- 改修では単体・結合のテストも書く（`docs/rules/test_density.md` §4。本家の現新橋の決まりにならう）。
- 数字には必ず単位を付ける決まり（`docs/rules/writing_style.md` §1.1。行数は L）。規模と試験密度の2つのスクリプトの表にも単位を付けた。
- 改修の規模・テスト対象量・試験密度の記録（`scripts/metrics/change_size.py`、`docs/rules/test_density.md`、基準の雛形`test_density_criteria_template.toml`）。新規・改造・流用・自動生成を分けて数え、呼び出し元の影響の判断から再実施する単位を決め、目標より低い段階を警告する。改修の手順書とtasksのテンプレート（プリセット0.6.0）に手順を足した。
- 改修の画面HC: 変わる画面を改修の前後で撮り（`numbered_screenshot.cjs --phase 前|後`）、`gen_screen_hc.py`で`画面HC.md`にまとめる。tasksのテンプレート（0.4.0）と改修の手順書に手順を足した。
- Spec Kitのプリセット（0.3.0）: 改修のフォルダ名に日本語名を付ける（`specs/NNN-<英語>_<日本語名>`。中のファイル名は変えない）。`specify`・`clarify`に日本の業務の確認、`checklists/requirements.md`の日本語版、spec・plan・tasksの見出しに日本語。改修の`CLAUDE.md`の節にやり取りの言葉の決まり。

## [1.5.0] - 2026-12-29

### 追加

- balakaの検証（11画面・帳票のテストとレビュー）の改善35件（提案No.168〜202）:
  - 点検のスクリプト: `list_cases.cjs --check`は台帳IDの後ろの件名をずれに数えない。`ledger.py check`は「現行のバグ」の台帳IDがあるのに`@legacy-bug`の無いテストを出す。`numbered_screenshot.cjs`に`fit`（内側の枠の高さに窓を合わせる、文字の幅で囲む）と番号の重なりの警告。
  - ルール: `java.md`にJV-77〜79・101（htmxの履歴の控え、`th:inline`で画面が途中で切れる、CSSの後勝ちで隠した要素が見える、誤りで戻る画面の送信先）とJV-43の版ごとの違い、`postgresql.md` PG-04にJPQLの`like`、`writing_style.md`に実機の観察・訂正の印、`test_execution.md`に流し直しと照合の結果の記録。
  - テンプレート・手順: 空振りの型3つと依頼の決まり、パターンガイドの一覧・詳細の観点、帳票の応答の一覧とデータの条件、空欄のときに送る値、ログのレベル、取消の参照元、メッセージの文言が2つある行、`shared_env.py run`の例と観察の`actionTimeout`、仕様書への反映漏れの確認、節ごとの保存、チェックリストの対応状況の書き方。
- `docs/rules/lang/java.md` JV-100（JPAの検査が動く時点で応答が変わる）、`file_output.md` FILE-41に改ページのデータの作り方、`list_cases.cjs`の`columns`を値が1つだけの表にも使えるようにした（balakaの検証）。
- `test_spec_template.md` §2.1に誤りの重なりと、断らない操作との組の書き方と「空きは無い」と書く前の見直し（桁区切り・日付のずれ・要求の言語・丸めの半分・行き先の単位等）、§7に見直しの時期、`request_spec_template.md` §3にチェックを1行に1つ書く決まり、`test_execution.md`に全件の出力の残し方（balakaの検証。網羅の考え方のレビュー）。
- `test_request_template.md`「流す前の点検」に「部分だけの比較」「ほかの行の該当データ」の型と、前提をSQLで作ったバグのケースの注意（balakaの検証。完了した単位の見直し）。
- `list_cases.cjs`: 値を配列で並べた表に見出しを付ける`columns`（balakaの検証。見出しの無い値の並びでは、どれが何か読めない）。
- `test_request_template.md`「流す前の点検」に「2欄で1つの条件」「並びと作った順」「丸め方」の型と、ハッシュの値の確かめ方（EC-CUBE 2の検証。完了した単位の見直しで見つかった空振り）。
- `scripts/metrics/legacy_code_and_tests.py`: 単位ごとの現行のコード量（有効行）・E2Eの件数・試験密度（件/kL）の表。いくつもの単位が使うクラスは、メソッドか行の範囲で分け、担当の決まらない土台は「共通」の表に出す。`handover-spec`の集計に追加（EC-CUBE 2とbalakaの検証。テストの厚さを単位の間で比べる資料が無かった）。
- `list_cases.cjs`: 入れ物の中の項目を1段上げる`records.flatten`、［表示の行, 文言］の組を1行ずつ出すこと、長い繰り返しと制御文字を読める形にすること（EC-CUBE 2の検証。受注の検索と会員登録のテスト仕様書に「網羅の考え方」を書いたとき、一覧の値が読みにくかった）。
- `test_spec_template.md` §2.1「網羅の考え方」（同値分割・境界値・決定表・組み合わせ・状態遷移ごとに、試した値と省いた理由を書く）と§3.1「値ごとに展開したケースの一覧」。一覧をテストのコードから作り、文書とのずれを点検する`scripts/spec/list_cases.cjs`。`test-engineer`・`spec-reviewer`・完了チェックリスト・`writing_style.md`にも反映（EC-CUBE 2の検証。会員検索の70件が1行にまとめられ、レビューする人が中身と網羅の範囲を読めなかった。表にすると、確かめていない所が5つ見つかった）。
- `java.md` JV-99（フォントの無いサーバーで、POIの列の幅が狭くなる）、`test_foundation_template.md`にDBの外のファイルの照合、`current_spec_report_template.md`のサンプルの置き場所を`samples/`にそろえた（balakaの検証。会社の設定の画面と試算表の帳票）。
- `interface_spec_template.md`の冒頭に仕様レビューの承認欄（無いと`ledger.py approve`で記録できない）（balakaの検証。メール送信の仕様書）。
- `file_output.md` FILE-41に印刷の合計の行の繰り返し、`current_spec_batch_template.md` §8に失敗の記録の値、`request_spec_template.md` §2に使われないパラメータ、`interface_spec_template.md` §4に送信待ちの停止と監視、`architecture_overview_template.md`に改訂履歴、`spec-screen`に観察の記録の凡例（balakaの検証。試算表の帳票、定期取引のバッチ、貸借対照表とパスワード再設定の画面）。
- `test_execution.md`: 実行を途中で止めた後の照合、準備を共有するテストの連続実行（balakaの検証。定期取引のバッチ）。
- `test_request_template.md`「流す前の点検」に「計算例の起点」の型、`spec-reviewer`に訂正が届いていない箇所の検索（balakaの検証。定期取引のバッチのレビュー）。
- `test_execution.md` §2: 全部のテストが連続実行の対象になる単位の扱い（balakaの検証。会社の設定の画面）。
- `spec-reviewer`にテストの一覧と型の検査の流し方、`test_spec_template.md` §5に全件の1回の記録、`pattern_guide_template.md` §4に「要る画面」の列、`test_foundation_template.md`に控える前の確認（balakaの検証。会社の設定の画面のレビュー）。
- `file_output.md` FILE-46（PDFの表は語の位置で列に分ける）、`java.md` JV-40に短い形の日付とブラウザの言語、`test_request_template.md`「流す前の点検」に「無関係の失敗」「別に分けた文字」の型、`test_execution.md`に最後の変更の後の流し直し（balakaの検証。試算表の帳票）。
- `shared_env.py who`: どのフォルダのロックを見たかを出す（テストの写しから流すと、別のロックを見て「だれも使っていない」と出た。balakaの検証）。
- `java_spring.py`: 入口からたどれない画面（`unlinked_screens.tsv`）と、クラスごとの参照の数（`class_refs.tsv`）。`kickoff-spec`・`spec-common`に、それを使う確認（balakaの検証）。
- `shared_env.py`: 照合に`--also "名前=コマンド"`（アプリの保管ファイル等）と、名前を「参考:」で始めた行（値だけを出し、違う項目に数えない。採番の現在値等）（balakaの検証）。
- `ledger.py check`: 台帳IDの後の件名の、小さな違いを出す（balakaの検証）。
- `gen_messages.py check`: 出典の略記を読む`--abbrev J/=<パス>`（balakaの検証）。
- `handover-spec`に一部の単位だけで終える場合の手順、`setup-test-env`にセルの型と`Accept`の確かめ・`mermaid`・障害を試す手順、`spec-db`に分担の数え方、`spec-screen`に件数を数えるときと戻るボタンの観察、`kickoff-spec`に名前で探すマスタ（balakaの検証）。
- `test_foundation_template.md`に処理の途中に操作を挟む方法と、環境のスクリプトの引き方、`test_execution.md`に変更が届いたかの確かめ、`japanese_text.md` JA-47（繰り返しの日付）、`pattern_guide_template.md`に集計・元帳の観点（balakaの検証）。
- `BACKLOG.md` No.7〜10（形を決めるのに、ほかの案件での確かめが要るもの）。

### 変更

- `shared_env.py`の説明: 照合の呼び出しは1つのスクリプトにまとめ、疎通テストと基準の作り直しからも呼ぶ（balakaの検証で、項目を足した後に疎通テストだけが失敗した）。
- `test_request_template.md`「流す前の点検」に「設定と要求の値の出所」の型、`test_execution.md`に記録のCookieを伏せる決まり（balakaの検証。公開側フォーム）。
- `test_execution.md`・`shared_env.py`: 起動し直しを含むテストの分け方と、アプリの設定・コンテナの状態の照合、写しを流すときの注意（balakaの検証）。
- `test_execution.md`: 指摘を直す途中は直したテストだけを流し、単位の全件は全部直した後の1回にする。5回の連続実行は、失敗したことのあるテスト・時刻・同時の操作・再送だけに絞る（待つだけのテストは1回）。`test-engineer`・`verify-spec`・様式も合わせた（balakaの検証。1件あたり約16回流していた）。
- `shared_env.py`の照合は、問い合わせを4つずつ並べて流す（21項目で12秒→4秒）。`java_spring.py`も速くした（10秒→6秒。balakaの検証）。
- `architecture_overview_template.md` §11: 依存ライブラリの表（名前・版・関わる挙動・実機での結果）。`kickoff-spec`と`setup-test-env`ステップ7.5の結果を書く場所（EC-CUBE 2の検証）。
- `test_execution.md`: ファイル付きのフォームを再読み込みで再送するテストは、ディスク上のファイルを使う（EC-CUBE 2の検証）。
- `test_request_template.md`「流す前の点検」: 取り込むファイルの列の先頭が日本語になる行を入れる（EC-CUBE 2の検証）。
- `postgresql.md`・`BACKLOG.md` No.5: PostgreSQL 18の案件で確かめたルールと、まだ確かめていない範囲（EC-CUBE 2の検証）。

### 修正

- `list_cases.cjs`: 共通部品が作って返したテスト関数（`const test = withSharedRun(準備)`）で書いたケースを、読み取れずに止まっていた（balakaの検証。定期取引のバッチ）。
- `list_cases.cjs --check`: 「SCR-045の31#2」のような、ほかの単位のケースの参照を誤りとしていた（EC-CUBE 2の検証）。
- `list_cases.cjs --check`: 5件以上に展開したケースが無く、文書に一覧の印も無いときに止まっていた（EC-CUBE 2の検証）。
- `ledger.py check`・`check_readability.py`・`check_tables.py`・`split_sentences.py`: ハイフンが2つの区切り（`--:`）の表を、見出しの無い表と誤っていた（EC-CUBE 2の検証）。
- `README.md`: 「想定対象システム」の対応する技術を今の中身に合わせて表にした。構成の図に、抜けていたテンプレート2つと`BACKLOG.md`・`LICENSE`を足した。
- `php.md`・`smarty.md`: 案件のIDを消した跡で、途中で切れた文・余分な句点を直した。

## [1.4.0] - 2026-12-26

Java（Spring MVC・Thymeleaf）、PHP（EC-CUBE 2型）、TypeScript（NestJS・React）、MySQL・MariaDBに対応する範囲を広げた版。
EC-CUBE 2・Bigcapital・balakaでの検証の改善を取り込んだ。balakaの検証は途中で、Javaのルール集と棚卸しガイドは叩き台。
1.3.0で作った成果物は、作り直さずに使える（テンプレートの追加は任意の欄が中心）。

### 追加

- `test_spec_template.md` §4・§6・§7: 訂正の根拠の内訳、代表で確かめたときの出典、直し方ごとの見直し。`test-engineer`: 観察の記録への注記（balakaの検証 SCR-056）。
- `test_execution.md`: 写しで流すときの絞り方、回数の制限がメモリーにあるとき。`interface_spec_template.md`にメールの欄、`request_spec_template.md`に無効のときと条件ごとの結果の欄（balakaの検証 SCR-056・SCR-005）。
- `current_spec_batch_template.md`: 参照単位との関係、対象の条件と境界、次の期日の計算、作られる行の値、遅れ・二重起動・1件の失敗の書き方。`legacy-analyzer`に、受け取る項目に対応する入力欄の確認（balakaの検証 BAT-002）。
- 帳票を出すリクエストを帳票仕様書§3に書く（`REQ-<RPT-ID>-<2桁>`）。`current_spec_report_template.md`に形式ごとの違いとリクエストの表、`java.md` JV-98（PDFの表で、セルの足りない最後の行が出ない）（balakaの検証 RPT-001）。
- `request_spec_template.md` §4に「設定の保存の結果」（任意）と、複数の画面が使うリクエストの書き方。`legacy-analyzer`に、画面のURLへのリンクが開けるかの確認（balakaの検証 SCR-010）。
- `java.md` JV-97（`@ModelAttribute`のメソッドがあると権限の検査が先になる）、`postgresql.md` PG-02にAlpine版の並び順、`test_foundation_template.md`に採番の行の照合、`test_spec_template.md` §7に画面を丸ごと比べるケースの見直し（balakaの検証）。
- `test_foundation_template.md`に、照合から外した共有の値（使用回数等）を別に数えること、`current_spec_template.md` §1.1に似た集計との比較の表（任意）（balakaの検証 SCR-075・056）。
- `test_spec_template.md` §7に「現行のバグを直したら失敗するケース」の表（balakaの検証 SCR-075のレビュー）。
- `test_execution.md` §2に、リダイレクトの先の画面を変えて空振りを確かめる方法、「流す前の点検」に「SQLで入れ替えた並び」の型、`annotate_names.py`・`split_sentences.py`に`--help`（balakaの検証 SCR-074・075）。
- `test_execution.md` §2に、数ミリ秒ずらした同時送信の確かめ方、`java.md` JV-71に`?:`の2つの書き方の違い、JV-61に版の番号が一部の表だけにある場合（balakaの検証）。
- テストの「流す前の点検」に5つの型（始めから0件・2つの誤りの順・既定値と同じ結果・丸める順・題と中身のずれ）、`test_execution.md`に、一覧の表示で報告書を上書きしない注意と、落ちた理由まで見ること（balakaの検証）。
- `request_spec_template.md`に「操作の後に変わるものと残るもの」の表（任意）と、状態×操作の表を1つにまとめる形、`current_spec_template.md`に「値が無いときの見え方」の表（任意）（balakaの検証）。
- `spec-screen`の観察に、登録・編集の画面で必ず試す値と画像の目印の置き場所、`test_execution.md` §2に二重送信の確かめ方、`request_spec_template.md`の排他制御に「順に」と「ほぼ同時に」の区別、`java.md` JV-95に`{x}`と末尾の空白（balakaの検証）。
- `current_spec_template.md`に、登録・編集の画面の表（空と0の扱い・金額の表示・誤りの一覧・止まらない入力。どれも任意）、`java.md` JV-96（JavaScriptの「値がなければ既定値」が0も変える）（balakaの検証）。
- テストの「流す前の点検」に2つの型（操作しただけでは送らない・隠れた要素）、`test_execution.md` §2に動きを変えて空振りを確かめる手順、`spec_checklist_template.md`の項目2に写す時点（balakaの検証）。
- `java.md` JV-95（`redirect:`に利用者の値をつなぐ作り）、JV-47に大きすぎるページの500、`postgresql.md` PG-57に再現の件数の目安。`numbered_screenshot.cjs`は`TARGET_LOCALE`・`TARGET_TIMEZONE`も読む（balakaの検証）。
- `current_spec_template.md`に「件数の表示の境界」の表（任意）、`request_spec_template.md`の「最終応答の一覧」に、一覧のリクエストで必ず入れる値（balakaの検証）。
- テストの「流す前の点検」に3つの型（ダイアログの受け手・権限の取り違え・時間切れの後始末）、`test_spec_template.md`に空振りの点検の欄、`test_foundation_template.md`に共有の行の復元の作り方。`split_sentences.py`は、太字の終わりの「。`**`」を崩さない（balakaの検証）。
- `java.md` JV-93（論理削除した行への参照で画面が途中で切れる）・JV-94（完了の文が見えても画面の残りが届いていない）、`request_spec_template.md`に「確かめない参照元」の表（任意）、`numbered_screenshot.cjs`に`storageState`（保存したログインの状態を使う）（balakaの検証）。
- `docs/rules/inventory/java_spring.md`・`scripts/inventory/java_spring.py`: Java（Spring MVC）＋Thymeleafの棚卸しガイドとスクリプト（叩き台）。ルート・権限の注釈が無いルート・行き先の無いリンク・定義の無い権限・定期実行・テーブルを出す（balakaの検証）。
- `scripts/spec/gen_messages.py`に`java`モードを追加（Javaとテンプレートに直書きされた文言の抽出）。`check`モードは、Java・JavaScriptの文字列の連結と、属性の中の文言（`th:text`等）も照合する。
- `spec-common`: 起動済みのテスト環境で、推定と台帳候補を早めに確かめる手順（スナップショット→確認→戻す）。共通部品のテンプレートに、帳票の形式ごとの比較、失敗の種類×要求の種類、監査ログ、取込・書出の対応の表（任意）を追加（balakaの検証）。
- `scripts/spec/sync_table_units.py`: 定義書§1の利用単位を、テーブル一覧に合わせる。`table_definition_template.md`に「操作ごとに変わる列」の表（任意）を追加（balakaの検証）。
- `setup-test-env`・`test_foundation_template.md`: 後始末を外部キーのカタログからたどる作り、ログインの回数の制限、同じ処理を呼ぶ画面のボタンの確認、定期実行を1回だけ動かすコンテナ、基準を控える前の全員の入り直し（balakaの検証）。
- `ledger.py finding-import`: 仕様書の「（新規候補）件名」を、件名が同じ台帳のIDに置き換える（balakaの検証）。
- `gen_tables_pg.py`: `--ddl`にマイグレーションのフォルダを渡せる（表ごとに作ったファイルと行を出す）（balakaの検証）。
- `gen_tables_pg.py`: 外部キーの連動（`ON DELETE CASCADE`・`SET NULL`・`SET DEFAULT`）を定義書の§5に出す。英語だけのDBのコメントは論理名に使わない（balakaの検証）。
- `scripts/spec/java_entities.py`: JPAのエンティティとDBの列を突き合わせ、列ごとに値を設定している行の候補・食い違い・更新のSQLを出す。JPAでは定義書の骨格に書き込む側が出ないため、`spec-db`ステップ2bの担当に渡す（balakaの検証）。
- `spec-db`・`java.md` JV-74: 台帳候補を挙げる前に画面の処理と入力欄の検査まで見ること、候補の件名を文書ごとに言い換えないこと、見えている入力欄が計算で出た端数を断る場合の観点（balakaの検証）。
- `spec-common`に、実行で確かめた後に本文の「見込み」「未確認」を直す手順、`code_list_template.md`に任意の章と3つの突き合わせ、`common_spec_template.md` §11にログの設定と起動の指定の照合を追加（balakaの検証）。
- `docs/rules/db/postgresql.md`に`TRUNCATE … CASCADE`のルールを追加（balakaの検証）。
- `docs/rules/lang/java.md`: Java・Spring・Hibernate・Thymeleafのルール集（叩き台）。ルールごとに「実測」か「知識」かを書く（balakaの検証）。
- `scripts/inventory/save_report.py`: ファイルを書けないサブエージェントの報告を、実行の記録から取り出して保存する（balakaの検証）。
- `docs/templates/architecture_overview_template.md`: 現行アーキテクチャ概要のテンプレート。`kickoff-spec`ステップ4から使う（balakaの検証）。
- `scripts/inventory/check_assignment.py`: 棚卸しの候補の1件ずつに、仕様単位・範囲外・除外が割り当てられているかの点検。`kickoff-spec`ステップ3から使う（Bigcapitalの検証）。
- `docs/rules/inventory/nestjs_react.md`・`scripts/inventory/nestjs_react.sh`・`nestjs_guards.py`: NestJS＋Reactの棚卸しガイドとスクリプト（叩き台）。権限の指定が無いエンドポイントと、失敗が握りつぶされるイベントの購読の候補も出す（Bigcapitalの検証）。
- `docs/rules/db/mysql.md`・`docs/rules/lang/typescript.md`: MySQL・MariaDBと、TypeScript（NestJS・Objection.js・React）のルール集（叩き台）。ルールごとに「実測」か「知識」かを書く（Bigcapitalの検証）。
- `scripts/spec/check_tables.py`: 書き終えたテーブル定義書の機械的な欄（列・型・制約・FK）が骨格と同じかの照合。`spec-db`ステップ2bから使う（Bigcapitalの検証）。
- `gen_messages.py`の`json`モード: JSONの言語ファイルから、ソースでの使われ方でメッセージを抽出する。定義の無いキー・重複したキーも出す（Bigcapitalの検証）。
- `ledger.py finding-import`: 裏取りを済ませた台帳候補をまとめて登録し、仮のIDの置き換えまで行う。問題が1件でもあれば何も書かない（Bigcapitalの検証）。
- `ledger.py check`: テスト仕様書の対応表に出てこないテストケースを参考として出す（Bigcapitalの検証）。
- `inventory_request_template.md`: 棚卸しの調査を分担するエージェントへの共通の依頼文のひな形（Bigcapitalの検証）。
- `check_readability.py --all`: 棚卸しの一覧類・テーブル定義書も点検の対象にする（Bigcapitalの検証）。
- `kickoff-spec`・`CLAUDE.template.md`・`units_inventory_template.md`: 対象範囲（ライセンスの違うディレクトリを含む）とサブエージェントの同時数の上限を開始時に決める。冒頭の確認を1回にまとめる表（Bigcapitalの検証）。
- 仕様書のテンプレートの任意の表: 1つのURLで中身が替わる画面の状態、メニュー・ダイアログの項目、状態の比較、取得の失敗、応答の形式の切替、後続の処理、今の状態×操作→結果、この画面が送らないAPI、設定の使われ方、途中で失敗したときに残る状態、API×権限、伝票の種類ごとの比較（Bigcapitalの検証）。
- `common_spec_template.md`: 設定の読み書きの共通の仕組み、二重送信の防止、個別の文書を作らない共通部品の置き場（Bigcapitalの検証）。
- `spec-common`: ORM・SQL・日付等の挙動を、使い捨ての小さな再現で確かめる手順。`db/README.md`: ルールを使い捨てのコンテナで確かめる手順と「確認」の欄（Bigcapitalの検証）。
- `db/common.md` §0: 現行の仕様化で見る観点の表。§1〜§3は移行用と明記した（Bigcapitalの検証）。
- `file_output.md`: サーバーが返すものと、画面のJavaScriptが付け直して利用者が受け取るものを分けて書く（Bigcapitalの検証）。
- `test_foundation_template.md`・`spec-batch`: アプリの中のキュー・スケジューラだけで動くバッチの起こし方と、ジョブの終わりの待ち方。観察用の設定の雛形（Bigcapitalの検証）。
- `test_spec_template.md`: DBで直接変えた状態の表と、後続の単位で足す観点（Bigcapitalの検証）。
- `scripts/env/shared_env.py`: テスト環境を同時に1人だけが使うためのロック（`run`・`who`）と、件数・設定・採番・目印の残りを基準と比べる照合（`baseline-save`・`baseline-check`）。`setup-test-env`・`test_execution.md` §3・`test_foundation_template.md`・`test_request_template.md`に反映（EC-CUBE 2の検証）。
- `scripts/spec/fill_table.py`: TSVから、仕様単位一覧・画面一覧・帳票一覧・テーブル一覧の表を作る。列の数の違い・IDの重複・表に無い列は書かずに止まる（EC-CUBE 2の検証）。
- `gen_messages.py`: `literals`モードがPHP・Smartyに対応。`check`モードで、メッセージ一覧・コード値一覧の文言と出典の行を機械的に照合する（EC-CUBE 2の検証）。
- `gen_tables_pg.py`: `--write-funcs`（関数で書き込むアプリの書き込み箇所）、`--simple-master`（選択肢のマスタの定型文）、DBのコメントを論理名の仮の値にする（EC-CUBE 2の検証）。
- `test_request_template.md`「流す前の点検」: 空振りするテストの型の表。`test-engineer`・`spec-reviewer`・`pattern_guide_template.md`から参照する（EC-CUBE 2の検証で、レビューの要修正の多くが全件合格の後に見つかった空振りだったため）。
- `check_readability.py`: 全角の括弧の開きと閉じの数が合わない箇所を警告する。`ledger.py check`: パターンガイドの切り出し候補の補助関数が`tests/`にあるかを確かめる（EC-CUBE 2の検証）。
- 仕様書のテンプレート（EC-CUBE 2の検証）: 画面・帳票に「手本との違い」の表、画面に確認画面・完了画面の表、リクエストに検索条件の表・ファイルを返すときの表・別の単位が扱うリクエストを1行で済ませる表、帳票にCSV用の簡略な表、バッチに標準出力とログの行・起動できない場合・動かない場合の影響、共通部品に関数の一覧・入力チェックの一覧・メッセージの表。
- `common_spec_template.md` §17: 未確定事項を「ユーザーに確認すること」と「環境で確かめること」に分けた（EC-CUBE 2の検証）。
- `message_list_template.md`・`code_list_template.md`: 文言・区分値がコードに直書きの現行での書き方（EC-CUBE 2の検証）。
- `pattern_guide_template.md`: 「分類が合わない単位」と「空振りしやすい所」の表（EC-CUBE 2の検証）。
- `file_output.md`: 出力だけ・取り込み・バッチごとに読む番号の表。FILE-53に、応答ヘッダーの日本語の読み方（EC-CUBE 2の検証）。
- `postgresql.md` §8: DBエラーと同時実行をテストで安全に起こす手順（EC-CUBE 2の検証）。
- `test_request_template.md`: テストを作るエージェントへの共通の依頼文のひな形。`spec-screen`のステップ3で使う（EC-CUBE 2の検証）。
- `docs/rules/lang/php.md`・`smarty.md`、`docs/rules/inventory/php_pageclass.md`・`scripts/inventory/php_pageclass.py`: PHP・Smarty 5のルール集と、入口ファイル＋ページクラス型の棚卸しガイド（叩き台。EC-CUBE 2の検証）。
- `file_output.md` FILE-08・FILE-15〜19: 取り込みの文字コードの自動判定、2バイト目が`0x5C`の文字、取り込みの観点。`japanese_text.md` JA-11: 改行を含む文の上限（EC-CUBE 2の検証）。
- `db/common.md` §5: DBアクセス部品による値の加工（末尾の空白、空文字とNULL、型）と、重複の確認への影響（EC-CUBE 2の検証）。
- `current_spec_template.md` §1.1・§4.1: 参照単位の「定型と固有の部分」の表と、端末ごとの違いの表（任意。EC-CUBE 2の検証）。
- `ledger.py approve --gate テスト基盤レビュー`と、`test_foundation_template.md`の改訂履歴（EC-CUBE 2の検証）。
- `gen_crud.py`・`crud_matrix.md`: 全画面・全単位で使うテーブルを`全体`・`全体(CUD)`と書き、CRUD図では1行にまとめる（EC-CUBE 2の検証）。
- `findings_register_template.md`「登録の前の裏取り」と`spec-common`・`spec-screen`: 台帳候補は、オーケストレーターが出典の行を読み、計算やSQLは小さく動かして確かめてから登録する（EC-CUBE 2の検証で、報告に読み違いが混じっていたため）。
- `kickoff-spec`・`setup-test-env`・`spec-common`: `legacy/`に含まれない依存ライブラリは名前と版の一覧だけを作り、挙動は「推定」として実機で確かめる。ソースは、実機で決着しない箇所だけ実行環境の中のものを読む（EC-CUBE 2の検証）。
- `kickoff-spec`・`CLAUDE.template.md`: 対象の端末とDB製品を、規模モードと同時にユーザーに決めてもらう（EC-CUBE 2の検証）。
- `units_inventory_template.md`・`spec-batch`: 外から呼ばれるだけの機能（公開API・RSS・サイトマップ等）を「呼ばれる側の外部連携」として単独の仕様単位にする。テストは`tests/specs/interfaces/`（EC-CUBE 2の検証）。
- `scripts/spec/check_readability.py`: 仕様書の読みやすい様式の崩れを点検する（警告: §0 の折りたたみ・番号入りの画面イメージ・画面遷移の図・古い形の改訂の注記。参考: 200字を超える表のセル・図の無い分岐の多いリクエスト）。`spec-screen`の4.5と改修の手順7で流す。
- `scripts/spec/mysql_catalog.sql`・`gen_tables_mysql.py`: MySQL・MariaDBのカタログからテーブル定義書の骨格を作る。Objection.jsのモデルから、FK制約の無い結合とソースに名前の無い列の候補も出す。MySQL 8.0・MariaDB 10.2の小さなDBと、Bigcapital（118テーブル）で確かめた。DBオブジェクト仕様書の骨格とCHECK制約は未対応。
- `spec-db`: DDLが無くマイグレーションだけの現行で、写しを使い捨てのDBに全件流して定義を取る手順（Bigcapitalの検証）。
- `ledger.py check`: 単位・共通部品のID（SCR・BAT・RPT・IF・CMN）の直後の名前が、別の単位の名前になっている取り違えを拾う（Bigcapitalの検証で5か所あった）。
- `scripts/setup/check_kit_sync.py`: 案件に写したキットの部品が、キットの今の版とそろっているかを確かめる（同じ・取り込み漏れ〈キットの古い版のまま〉・写しで変えた・写しに無い）。版を書き換える前に流す。
- `ledger.py finding-fill`: 仮の台帳ID（`FND-<単位ID>-?1`）を、仕様書・テストの中でまとめて登録したIDに置き換える。`check`はテストのコードに残った仮のIDも拾う（Dolibarrの検証 SCR-062・067・068）。
- `request_spec_template.md`: 複数件をまとめて処理するリクエストの表（止まるか・取り消される範囲）と、ボタンが出る条件とサーバーの権限の比較の表（Dolibarrの検証 SCR-056・062・067）。
- `test_spec_template.md`: 台帳の項目ごとのテストの有無と理由の表（Dolibarrの検証 SCR-062・067）。
- `test_execution.md` §3: 複数の担当が同じDBを使うときのロックの使い方（Dolibarrの検証 SCR-067・068）。
- `postgresql.md` PG-32・PG-53: 数値の列への部分一致と、`GROUP BY`に無い列での並べ替えがエラーになる例。`php_dolibarr.md`: 15時を境に日付の判定が変わる処理の見分け方（Dolibarrの検証 SCR-062・068）。

### 変更

- `current_spec_common_template.md`: 任意の表に、状態の移り変わり、番号ごとの比較、要求の状態×種類の応答、権限の部品で書くことを足した（balakaの検証）。
- `inventory_request_template.md`・`kickoff-spec`・`units_inventory_template.md`: 分類の語に「詳細と状態変更」「集計表示」を足し、「別の担当」と「対象範囲外」を分けた。印刷用のHTMLと、複数の画面が使う検索のルートの扱いを決めた（balakaの検証）。
- `test_request_template.md`「流す前の点検」: 空振りの型を4つ追加（文字コードの違う「無い」の確認、列の取り違え、期間の片側だけの対象外、出ない要素の操作）（EC-CUBE 2の検証）。
- `shared_env.py baseline-check`: 複数行の結果は違う行だけを出す。ログインで必ず増える表は照合から除くよう、説明・`setup-test-env`・`test_foundation_template.md`に書いた（EC-CUBE 2の検証）。
- `ledger.py check`: 仕様書の「セキュリティ上の懸念点」で台帳IDの無い行を参考として出す（EC-CUBE 2の検証）。
- `numbered_screenshot.cjs`: ログインの後、URLが変わるまで待つ（SPAでログイン前の画面を撮っていた）（Bigcapitalの検証）。
- `ledger.py`: 仮の台帳IDに接頭辞（`?A1`・`?B1`）を使える。`approve`は、冒頭に承認欄の無い文書の完了判定では改訂履歴の行だけを足す（Bigcapitalの検証）。
- `gen_tables_mysql.py`: 種別の列があるのに条件の無い結合と、モデルの宣言にしか名前の無い列を候補に出す。知らないオプションを表の名前と読まずに止まる（Bigcapitalの検証）。
- 各SKILL・`scale_mode.md`: 並列実行の数を、開始時に決めて`CLAUDE.md` §1に書いた上限にそろえた。行数は数え方を添えて書く（Bigcapitalの検証）。
- `setup-test-env`: 公開イメージの版の固定と`legacy/`との照合。疎通テストで後始末を1回通す（Bigcapitalの検証）。
- `test_execution.md`・`test_request_template.md`: 時間の上限に掛かる実行の分け方と、ダイアログが出ないことの確かめ方（Bigcapitalの検証）。
- `spec-screen`・`test-engineer`・`legacy-analyzer`: 仕様書を並行して書かせるときのREQ-IDと仮のIDの決め方、役割の無い表の観察、使い捨ての組織でのログインの状態（Bigcapitalの検証）。
- `spec_checklist_template.md`: テストを再実行した人と、レビュー担当が再実行しなかった理由を書く（Bigcapitalの検証）。
- `check_mermaid.cjs`: `--modules`で`node_modules`の場所を渡せるようにし、`tests/`を作る前の点検の手順を書いた。プロジェクトのルートからも流せる（EC-CUBE 2の検証）。
- `numbered_screenshot.cjs`: `device`（スマートフォン等の端末）と、設定の中の環境変数（`${名前}`）に対応。画面の端の項目の番号が切れないようにした（EC-CUBE 2の検証）。
- `spec-reviewer`・`spec_checklist_template.md`: 環境が使用中のときの「記録で確認」、承認済みの行の扱い、違う実装でも合格するテストの点検（EC-CUBE 2の検証）。
- `@legacy-bug`は、台帳の分類が「現行のバグ」のものだけに付けると明記した。型の検査は`./node_modules/.bin/tsc --noEmit`にそろえた（EC-CUBE 2の検証）。
- `test_execution.md`・`test_request_template.md`: 2分を超えそうな実行は最初から背景で流す（EC-CUBE 2の検証）。
- `test-engineer`・`spec-reviewer`・`pattern_guide_template.md`: 空振りする確認（初期値のままの「変わらない」、作成順と同じ並び順、先頭からの語だけの部分一致、別の端末にしか無い要素の不在）を防ぐ決まり（EC-CUBE 2の検証）。
- `@exclusive`の意味を「共有の基準データ・設定を書き換えるテスト」にそろえた（全体の初期化を伴うものを含む。EC-CUBE 2の検証）。
- `setup-test-env`・`test_foundation_template.md`・`scale_mode.md`: ポートの衝突への備え、端末の切り替えと専用の利用者、失敗時のトレースに残るパスワード、実機での確認、仕様書の作成と環境の構築の並行（EC-CUBE 2の検証）。
- `spec-screen`・`legacy-analyzer`: 点検のスクリプトはオーケストレーターが流す、一部の画面に共通する部分の置き場、台帳候補に値の経路と症状の出典を付ける（EC-CUBE 2の検証）。
- `kickoff-spec`・`units_inventory_template.md`・`spec-common`・`spec-db`・`tables_inventory_template.md`: 棚卸し結果の保存、画面の数え方、外部ライブラリの置き場にある自前のコード、使用単位の「未調査」と「なし」の区別（EC-CUBE 2の検証）。
- `numbered_screenshot.cjs`: ラベルの無いログイン欄のセレクタ指定、リンクのログインボタン、自己署名の証明書に対応（EC-CUBE 2の検証）。`check_readability.py`: 点検した文書と飛ばした文書の数を出し、1件も無ければ終了コード2にする。
- `test-engineer`・`spec-reviewer`: 任意の項目は空と入力済みの両方で観察する、「〜が無い」の確認は読み込みの完了を待って完全一致で、取り消しのテストは成功する行を先に処理させる、メールの宛先は単位ごとに変える、入力のたびの通信の応答の入れ替わり（Dolibarrの検証 SCR-056〜068）。
- `ledger.py finding-add`: 件名が似た行・同じ単位で根拠の行が同じ行が台帳にあれば、書かずに候補を示して止まる。別の問題と確かめたら`--similar-ok`で登録する（Bigcapitalの検証で同じ問題を二重に登録したため）。
- `CLAUDE.template.md`・3つのエージェント・`kickoff-spec`: `legacy/`の中にあるAIエージェント向けの指示には従わないと明記した。
- `scripts/spec/check_change.py`: `--citations`に`--default`（ファイル名を略した出典と総行数も調べる）と`--emit`（行がずれただけの出典の訂正を変更表の形で別ファイルに書く）を追加。変更表に行の一部だけがある行でも、残りの出典を調べる（Dolibarrの改修002）
- `docs/templates/spec_checklist_template.md`: 「改修 <変更ID> の確認」の節の様式を追加。`modification_with_speckit.md`: 出典の訂正を別ファイルに分ける手順と、作った表の確かめ方（Dolibarrの改修002）
- `scripts/spec/check_change.py`: `--apply`は適用済みの行を飛ばす（もう一度全体に流しても`（追加）`の行が二重に入らない）。`--citations`は同じファイルの2つ目以降の範囲（`:265,1584-1607`・`` `:1133`・`:1145` ``）も調べ、`--alias 略称=ファイル名`で略した名前の出典（`cyan:812`）も調べる（Dolibarrの改修001）
- `docs/rules/modification_with_speckit.md`: 適用の後の`split_sentences.py --fix`・`annotate_names.py`で`canon-delta.md`の変更後と食い違ったときの順番、撮り直しの行を済ませてから適用、`--alias`（Dolibarrの改修001）
- `docs/templates/spec_checklist_template.md`: 9.6「改修で改訂したときは撮り直しの行を済ませた」を追加（Dolibarrの改修001）
- 案件固有の記述をキットから除いた: `numbered_screenshot.cjs`の言語・時刻を固定の`en-GB`から、設定の`locale`・`timezoneId`→`tests/playwright.config.ts`の値→`ja-JP`・`Asia/Tokyo`の順に取るようにした。<br>
  `speckit_implementer_agent_template.md`の`model: sonnet`の固定を外した（案件で決めたときに足す）。雛形（画面・バッチ・帳票の仕様書、`canon-delta.md`、implementer）の本文と、`check_change.py`・`gen_tables_mssql.py`・`numbered_screenshot.cjs`の使い方の例から Kartris の名前を除いた。
- `gen_tables.py` を `gen_tables_dolibarr.py` に改名した（中身はDolibarr型のDDL〈`llx_*.sql`〉専用で、名前が汎用に見えたため）。
- Dolibarrの検証 SCR-001（ログイン）から: `request_spec_template.md`「全リクエストで動く処理」に「ページ側の条件」の列（ページの定数・設定で共通の処理の結果が変わるもの）、`spec-screen` 1.5 の実機の観察で確かめた要素のセレクタを記録させる、`test_execution.md`の時間帯をまたぐ実行を画面（有効期間・期限の判定）にも広げた。
- Dolibarrの検証 BAT-009（未払い請求書の通知メール（営業担当宛））から: 仕様書のテンプレートの改訂履歴の種類に「承認」（`ledger.py approve`が書く）を足し、仕様レビュー前の書き足しは「初版」に含めると明記した。`spec-batch`の共通処理の切り出しのあと、パターンガイドの「2件目で切り出す候補」の表をオーケストレーターが更新する。`spec-screen`の台帳の追記で、同じ原因の欠陥が別の単位にもあるときは単位ごとに別IDで登録し元のIDを書く。
- Dolibarrの検証 SCR-057（受注詳細・登録編集）から: `check_readability.py`がテスト仕様書（`03_test_spec.md`）の「前提条件」「操作」の列が全行同じ文（定型文の埋め草）なのを警告する、`ledger.py check`が番号の空いた台帳ID（`FND-<単位ID>-`）を仮の印として拾う、`legacy-analyzer`に「仕様レビューの承認前の書き足しは初版の行に、承認後の誤りだけを訂正の行に」、`docs/rules/test_execution.md`に1回の実行が2分を超える場合の流し方（時間の上限を延ばすか背景で実行して通知を待つ）。
- 本文の改訂の注記を短い形「〔改修NNN〕」（変更IDの番号）にした（旧: 「（改訂 YYYY-MM-DD: <変更ID>）」）。日付と変更の名前は文書の改訂履歴で引く。改修が重なった文書で長い括弧が文を切り、読みにくかったため（Kartrisの SCR-036 で 1 文書に約50か所）。テンプレート15本・`gen_tables*.py`・`modification_with_speckit.md`・`speckit_canon_delta_template.md`。既に作った文書は置き換えてよい（様式の変更。`check_change.py --after`は終わった改修では通らなくなる）。
- `numbered_screenshot.cjs`: 採取の前の操作に `goto`（別のURLへ移る）・`select`（選択肢を選ぶ）・`wait`（アニメーションの終わりを待つ）を足し、番号と枠を最前面にした（モーダルの上でも隠れない）。Kartrisの完了6単位を新しい様式に直したときの不足。
- `check_change.py`: 「影響する現行仕様」の振る舞いの列に`—（訂正）`（改修の途中で見つけた正本の訂正）を書けるようにした。<br>
  spec.md の「変えないこと」の B-xx は、「調べて変えない箇所」の理由に B-xx を書くと指されたとみなし、警告を出さない（Kartrisの改修012 K-012-1・2）。
- `gen_tables_mssql.py`: ストアドプロシージャ一覧の「行数」がDBの定義の行数で、定義箇所の範囲（`CREATE`から`GO`の前まで）と違うことがあると書き添える（K-012-3）。
- `modification_with_speckit.md` §3.1: 行数は出典と同じ数え方で数えること、古い出典の訂正は同じ語で文書全体を探してから終えること、
  変えないことの B-xx の書き方を足した（K-012-1・3・4）。
- `numbered_screenshot.cjs`: ログイン欄にラベルが無い現行（Dolibarr）ではプレースホルダーで探す。縦に長い画面の viewport の高さ、番号に文字列（`C-10`・`列2`）、select2 を決め打ちしない旨を使い方に足した。
- `split_sentences.py`: ディレクトリ指定では `docs/templates`・`docs/rules`（キットの部品）を対象にしない（`docs` を渡すと部品の671か所が出ていた）。
- `ledger.py`: 冒頭の説明文を raw 文字列にした（`\|` の SyntaxWarning）。
- `spec-batch`の手順3にCLIスクリプトの起動と干渉の避け方。`current_spec_batch_template.md` §2: コマンドラインのスクリプトの「CLIスクリプト共通」の表（実行環境の検査・引数の検査と使い方・認証・終了コード・標準出力・試行モード・環境変数等）。`test_foundation_template.md`: `TARGET_SCRIPT_CMD`（置換子`{script}`・`{args}`・`{env}`）。`pattern_guide_template.md` §2: 後に続く単位ごとに確かめること（任意）。`php_dolibarr.md` §3: `dol_now('tzserver')`と`idate()`で時差が二重に掛かる（Dolibarrの検証 BAT-008）。
- `writing_style.md` §2: 残る未確定事項の数は未チェックの数と合わせ、一部だけ未確認が残る項目は分ける。§4 の節をまたいで No が重なるときの番号入り画像の描き方（Dolibarr の検証）。

### 修正

- `annotate_names.py`: `` `ID`（件名） ``のように、記号の外に件名があるIDへ、二重に件名を付けていたのを直した（balakaの検証）。
- `fill_table.py`: 「使用単位（参照）」「使用単位（更新）」のように括弧の前が同じ列のある表（テーブル一覧）を埋められなかった。その列だけ括弧まで書いて指定できるようにした（balakaの検証）。
- `annotate_names.py`: 行の最後にあるIDに意味が添えられなかった。文言の中の「」で括弧が入れ子になり、長い文言が途中で切れていた（文言の中は『』にし、切った所に…を付ける。EC-CUBE 2の検証）。
- `ledger.py check`: 値の表から題を作るテストのIDを「テストに無い」と誤っていた（テスト仕様書§3のIDも照合する。EC-CUBE 2の検証）。
- `current_spec_batch_template.md`: 未確定事項の節の番号の誤り（§12→§13）。

### 削除

- `scripts/spec/add_findings.py`: `ledger.py finding-add`と役割が重なり、SKILLから使われていなかった。

## [1.3.0] - 2026-12-18

### 追加

- 人が読みやすい仕様書の様式（Kartrisの SCR-036 での試行）: 画面仕様書の要点（§0）を開いた画面に収まる「できること・気をつける癖・どこから読むか」にし、
  詳細を`<details>`に折りたたむ。§2 に§4 のNoを描いた番号入りの画像を埋め込む（`scripts/spec/numbered_screenshot.cjs`）。
  §5 の画面遷移と、リクエスト仕様書§4 の分岐の多い処理を Mermaid の図にする（`scripts/spec/check_mermaid.cjs`で描けるかを確かめる）。
  テンプレート・`writing_style.md` §2・`spec-screen`の手順1.5と4.5に反映し、`modification_with_speckit.md`に「`--after`は取り込むまでの確認」を書いた。

## [1.2.0] - 2026-12-18

### 追加

- 仕様書を表示（GitHub・VS Codeのプレビュー）で読む前提で、文の区切りに `<br>` を入れる決まり（`writing_style.md` §4。
  段落・箇条書きは1文を1行に書いて行末に `<br>`、表のセルは文の間に `<br>`）と、点検・修正する `scripts/spec/split_sentences.py` を足した。
  `legacy-analyzer`・`test-engineer` の制約、`spec-reviewer` の読みやすさの観点、`spec-screen` の仕様レビュー前と手順4.5、
  CLAUDE.md の雛形・README に反映した（`writing_style.md` の用語集は §5、報告は §6 に繰り下げ）。

- 画面仕様書のイベント定義（§5）を「操作→処理→結果」で読めるようにした。「サーバー側の処理（要約）」の列と「画面遷移」の表を足し、
  結果の列は見える結果と残るデータだけにする。リクエスト仕様書に「全リクエストで動く処理」の節、改訂履歴の種類「様式」、
  `aspnet_webforms.md` WF-60、`writing_style.md` §3、`legacy-analyzer`・`spec-reviewer`の手順に反映した（Kartrisの検証、ユーザーの指摘）。

- 画面遷移の表に「渡す値」「遷移の方法」の書き方と、画面を開いただけで起きる遷移の置き場所（遷移は画面遷移の表、判定の処理は「全リクエストで動く処理」）を足した。
  「全リクエストで動く処理」で共通部品の仕様書を参照するときは、動く条件ごとに行を分けて項目の番号まで書く（Kartrisの検証で6単位に反映したときの改善候補）。

- 改修で画面に部品・データを変える操作を足すときの注意（Kartrisの改修011）: `aspnet_webforms.md` に WF-61（共通CSSで足した部品が崩れ、
  既存のテストが落ちる）・WF-62（サーバーコントロールの属性の中のJavaScriptに`<`・二重引用符を書かない）・WF-63（権限の確かめが初回表示だけの
  基底ページ、Cookieの権限、`UpdatePanel`の中の拒否の応答）を足した。`modification_with_speckit.md` §3.1 に「画面に部品を足す改修」
  「データを変える操作を足す改修の権限」、plan のテンプレートの Constitution Check に権限の確かめの時点・読む値と、自動テストにしない理由の見直しを足した。
- spec のテンプレートに、コード値を「保存する値（表示名）」で書くことと、Cookieの差し替え・画面の書き換えで作れる送信は自動テストにすることを足した。
  テスト基盤設計書のテンプレートの「時刻・外部依存」に、アプリとDBの時計のずれの幅を足した（Kartrisの改修011）。

### 修正

- `gen_crud.py` が凡例の文の区切りに `<br>` を出すようにした（`writing_style.md` §4 の決まりで生成物に手で入れた改行が、生成し直すと消えていた。Kartrisの改修011）。

## [1.1.0] - 2026-12-17

### 変更

- 改修の `spec.md` を、人が正本を開かずにレビュー・承認できる形にした。中心は「振る舞いの変更前と変更後」（B-01…。業務の場面ごとに
  今／改修後／理由／出典）で、正本の文章の書き換え（影響する現行仕様・変更前 / 変更後・調べて変えない箇所）は plan で作る
  `canon-delta.md` に分けた（`speckit_change_section_template.md` を `speckit_canon_delta_template.md` に改名）。
  `check_change.py --before` は、`canon-delta.md` の各行が `spec.md` の B-xx を指すこと（エラー）と、どの B-xx も書き換えられていること（警告）を確かめる。
  表を `spec.md` に書いた従来の形も、`spec.md` を渡せばそのまま扱える（Kartrisの改修010 K-010-6）。

## [1.0.0] - 2026-12-16

最初の版です。それまでの変更（2026-07 からの開発と、PetClinic・Kanboard・SmartStoreNET・Dolibarr・Kartris での検証の知見の反映）は
`git log` で追えます。

### この版の内容

- **工程（SKILL）**: `kickoff-spec`（棚卸し・規模モード）、`spec-common`（共通機能仕様書・メッセージ一覧・コード値一覧・用語集）、
  `spec-db`（テーブル定義書・DBオブジェクト仕様書）、`setup-test-env`（現行の実行環境・テスト基盤）、`spec-screen`・`spec-batch`・
  `spec-report`（単位ごとの仕様書とテスト）、`verify-spec`（テストの再実行）、`handover-spec`（引き継ぎ）。
- **サブエージェント**: `legacy-analyzer`（仕様書）、`test-engineer`（テスト）、`spec-reviewer`（レビュー）。
- **テンプレート**: 全体計画書・テスト基盤設計書・画面一覧・帳票一覧・共通機能仕様書・メッセージ一覧・コード値一覧・用語集・
  テーブル定義書・DBオブジェクト仕様書・外部連携仕様書・画面仕様書・リクエスト仕様書・バッチ仕様書・帳票仕様書・共通部品の仕様書・
  テスト仕様書・完了チェックリスト・仕様単位一覧・テーブル一覧・課題台帳・パターンガイド・引き継ぎ。
- **ルール集**: 現行DB固有の挙動（Oracle・SQL Server・PostgreSQL）、言語・フレームワーク固有の挙動（VB.NET・ASP.NET WebForms。叩き台）、
  ファイル入出力、日本語の文字と日本の業務、技術別の棚卸し（.NET Framework・PHP〈Dolibarr型〉）、規模モード、承認ゲート、CRUD図、
  人間が読める書き方、テストの実行範囲、現行ソースのグラフ（graphify。試行中）。
- **スクリプト**: 前提ツールの確認、棚卸し（.NET・PHP〈Dolibarr型〉）、CRUD図・メッセージ一覧・テーブル定義書の骨格の生成
  （SQL Server・PostgreSQL・MySQLのDDL）、名前に意味を添える、台帳・一覧類の定型の更新と点検（`ledger.py`）。
- **完成後の改修（GitHub Spec Kit。改修につなげる場合のみ）**: 手順書（`modification_with_speckit.md`）、constitution の案・
  `spec.md` に足す章（変更前 / 変更後・影響範囲・テストへの影響）・`implementer`・業務判断の記録・CLAUDE.md の節のテンプレート、
  Spec Kit のプリセット（spec・plan・tasks のテンプレートと実行前ガード）、正本を「変更前 / 変更後」の表のとおりに書き換えて
  照合する `check_change.py`。Kartris での改修8件で試行済み。

[未リリース]: https://github.com/mkyz08/strangler-kit-ro/compare/v1.5.0...HEAD
[1.5.0]: https://github.com/mkyz08/strangler-kit-ro/compare/v1.4.0...v1.5.0
[1.4.0]: https://github.com/mkyz08/strangler-kit-ro/compare/v1.3.0...v1.4.0
[1.3.0]: https://github.com/mkyz08/strangler-kit-ro/compare/v1.2.0...v1.3.0
[1.2.0]: https://github.com/mkyz08/strangler-kit-ro/compare/v1.1.0...v1.2.0
[1.1.0]: https://github.com/mkyz08/strangler-kit-ro/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/mkyz08/strangler-kit-ro/releases/tag/v1.0.0
