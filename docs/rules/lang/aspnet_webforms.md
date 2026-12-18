# フレームワークルール: ASP.NET WebForms（.NET Framework）

接頭辞: `WF-`。現行に`.aspx`の画面がある場合に適用する（コードビハインドがC#でもVB.NETでも同じ）。書式は`README.md`参照。

> 叩き台（2026-12、実案件で未確認）。`Web.config`の`<pages>`・`<globalization>`・`<sessionState>`・`<httpRuntime>`の値で
> 挙動が変わるものは、値を`docs/01_現行アーキテクチャ概要.md`と共通機能仕様書に記録し、その値どおりに読む。

## 1. ページの処理の流れ

| ID | 挙動 | 仕様書への書き方 | テスト観点 |
|---|---|---|---|
| WF-01 | **1回のポストバックで、ページの処理は決まった順に動く**: `Page_Init` → `Page_Load`（`IsPostBack`で初回表示と分岐） → 変更イベント（`TextChanged`・`SelectedIndexChanged`・`CheckedChanged`。`AutoPostBack`でなくても、値が変わっていれば次のポストバックで発生する） → ボタン等のクリックイベント → `Page_PreRender` → 描画。マスターページ・ユーザーコントロールの同じ段階も絡む | リクエスト仕様書の処理内容は、この順で書く（`Page_Load`のポストバック時の処理、変更イベント、クリックイベントを分けて、それぞれ出典を付ける）。`IsPostBack`の分岐を書き落とさない。ユーザーコントロールで`AutoEventWireup="true"`と`Handles Me.Load`を併用していると、`Page_Load`が2回呼ばれる（観測できる影響があるかを書く） | 入力欄を変更してからボタンを押したときの結果（変更イベントの処理が先に効く） |
| WF-02 | **画面の状態をViewStateに持つ**（一覧の内容、ページ番号、並び順、前回の検索条件、コントロールの値）。サーバーで再検索せずにViewStateの値で処理していることがある | 画面の状態（何をViewState・Session・隠し項目に持つか）を画面仕様書の「画面の状態の持ち方」に書く。登録の直前にDBが変わっても古い値で処理される等の挙動に注意 | 一覧を表示した後に別の利用者がデータを変えてから操作したときの結果（手動確認の候補） |
| WF-03 | `Response.Redirect`（URLが変わる。2回目のリクエスト）と`Server.Transfer`（URLが変わらない。同じリクエストの中で別ページの処理）。`Response.Redirect(url)`は以降の処理を中断する（`endResponse`の既定は`True`）。`Server.Execute`はWF-49 | 遷移の方法と、遷移後のURLを書く | 遷移後のURL・ブラウザの戻る・再読み込み |
| WF-04 | 部分的なポストバック（`UpdatePanel`）。画面の一部だけが更新され、エラーは画面の中ではなくブラウザのダイアログ（`alert`）やスクリプトのエラーとして出ることがある。**部分更新の中の例外を`Server.Transfer`でエラー画面へ送ると、エラー画面のHTML全体が部分更新の応答として返り、ブラウザは`PageRequestManagerParserErrorException`で画面を変えない**（利用者には何も起きないように見える。Kartrisの検証・顧客一覧の画面） | 部分更新の範囲と、エラー時の表示を書く | 部分更新の後の表示、エラーのダイアログの文言 |
| WF-05 | **基底ページの`InitializeCulture`は`PreInit`より前に呼ばれる**。その時点ではポストバックの判定（`IsPostBack`）やコントロールの値が確定しておらず、正しく判定できない可能性がある | 言語・通貨の決定など`InitializeCulture`の処理は、初回表示とポストバックを分けずに書き、`IsPostBack`を見ている場合は未確定事項にする | 言語を切り替えた後のポストバックで言語が保たれるか |
| WF-06 | **`Response.Status = "301 …"`・`AddHeader("Location", …)`・`Response.Redirect(url, False)`の後に`Response.End`（`CompleteRequest`）が無いと、ページの処理は最後まで続く**（WF-03の`Redirect(url)`とは違う）。転送の応答を返しつつ、後続の更新処理やログ出力が実行される | 転送の箇所に、処理が終わるか続くかを書く。続く場合は、その後に実行される処理（DB更新等）も書く | 転送された要求で、後続の処理の副作用（DB更新・ログ）が起きるか |
| WF-07 | **`HttpModule`（`web.config`の`<modules>`。`runAllManagedModulesForAllRequests="true"`のとき）は画像・CSS・JavaScriptを含むすべての要求で動く**。URLの部分一致による書き換え・転送は、静的ファイルにも当たることがある | モジュールの判定条件（部分一致か、拡張子で除外しているか）を書く | 判定に使う文字列を含む静的ファイルのURL |
| WF-08 | **キャッシュ**: 出力キャッシュ（`<%@ OutputCache Duration=… %>`）、アプリのキャッシュ（`HttpRuntime.Cache`・`Application`・`Shared`変数）は、DBを直接変えても期限が切れるか破棄されるまで画面に反映されない | 共通部品の仕様書にキャッシュの一覧（対象・期間・更新のきっかけ）を書く | テストでDBを直接変えたときの反映方法（再起動・更新の操作）を`setup-test-env`で決める |
| WF-09 | **`Response.End`・`Server.Transfer`・`Response.Redirect(url)`（`endResponse`が`True`）は`ThreadAbortException`で処理を打ち切る**。これを`Try … Catch ex As Exception`で受けると、ログに例外が書かれたり、`Catch`の後の処理が動いたりする。**事例**（Kartris）: ユーザーコントロールの中の例外を外側の`Catch`が受けてログに書き、`Server.Transfer("Error.aspx")`で転送した結果、HTTP 200でエラー画面だけが返った。転送の前に済んだDBの更新（アクセスの統計）は残る | 転送を`Try`の中で行っている箇所は、`Catch`の処理（ログ・エラー画面）が転送のたびに動くかを書く | 転送の後にエラーログが増えないか |
| WF-49 | **`Server.Execute(path)`は、実行される側のページの出力を足した後、呼び出し元のページの処理を続ける**。ただし実行される側が`Response.End`・`Response.Redirect(url)`・`Server.Transfer`を呼ぶと、要求全体がそこで打ち切られる（WF-09）。そのため同じ「エラー画面を`Server.Execute`する」作りでも、打ち切る側（例: `404.aspx`が`Response.Clear`・404・`Response.End`）では404画面だけになり、打ち切らない側（例: `Error.aspx`）ではHTTP 200のままエラー内容の後に通常の画面の枠が続く | `Server.Execute`の箇所ごとに、実行されるページが打ち切るかを確かめ、最終の応答（ステータス・本文・枠が続くか）を書く。ソースだけから「続く」と推定しない（Kartrisの検証（カテゴリの画面）で、404は続くと推定して外れた） | 存在しないID・不正な値での最終のHTTPステータスと、エラーの内容の後に画面の枠が続くか |
| WF-60 | **ページ・ユーザーコントロール・基底クラスの`Page_Init`・`Page_Load`・`PreRender`（`Handles Me.PreRender`）は、どのボタンのポストバックでも毎回動く**（`If Not IsPostBack`で囲まれていない部分）。順は、ページの`Page_Load`の後に子のユーザーコントロールの`Page_Load`、ボタン等のイベントの後にページ・子の`PreRender`（同じ取得がページと子の両方にあると、初回表示で2回動く）。一覧の作り直し・値の書き換え・権限の確認がここにあると、利用者の操作と関係なく毎回起きる（Kartrisの検証で、顧客の編集画面を開くたびに残高を書き換え、どのボタンでも変更履歴の一覧を作り直していた） | リクエスト仕様書の「全リクエストで動く処理」に、動く時点・条件（初回表示だけ/毎回）ごとに書き、各REQの§4には書かない。画面仕様書§5の「サーバー側の処理（要約）」からは参照する | 関係のない操作（タブの中のページ送り・確認の「No」等）でも、毎回の処理の結果（DBの書き換え・一覧の内容）が起きることを1回確かめる |

## 2. 入力の検証

| ID | 挙動 | 仕様書への書き方 | テスト観点 |
|---|---|---|---|
| WF-10 | **検証コントロール**（`RequiredFieldValidator`・`RangeValidator`・`CompareValidator`・`RegularExpressionValidator`・`CustomValidator`）は、ブラウザ側とサーバー側の両方で動く。サーバー側の結果は`Page.IsValid`で確かめる必要があり、**確かめていない処理はブラウザ側の検証を通らない送信で素通りする** | 検証コントロールごとに、条件・エラーの文言（`ErrorMessage`と`Text`の違い、`ValidationSummary`の表示）・検証のタイミングを書く。`Page.IsValid`を確かめていない処理は、セキュリティ上の懸念点・現行のバグの候補として書く | 各検証の境界値。検証のエラーと、その文言の表示位置 |
| WF-11 | `ValidationGroup`・`CausesValidation="False"`（キャンセル・戻る等のボタンは検証しない）。グループが違うボタンでは別の検証だけが動く | ボタンごとに、どの検証が動くかを書く | 検証しないボタンを、不正な入力のまま押したときの結果 |
| WF-12 | `RangeValidator`・`CompareValidator`の`Type`（`Integer`・`Double`・`Date`・`Currency`・`String`）は、カルチャに従って値を解釈する（日付の形式・桁区切り）。`RequiredFieldValidator`は前後の空白を取り除いて判定する | 型と、受け付ける形式を書く | 空白だけの入力、全角数字、日付の形式違い |
| WF-13 | `TextBox`の`MaxLength`はブラウザ側の制限だけで、サーバーでは確かめない（`TextMode="MultiLine"`では効かない場合がある） | 長さの上限が、ブラウザの制限か、サーバーの検証か、DBの桁かを書き分ける | 上限を超える値を送ったとき（ブラウザの制限を外した送信は、権限のテストと同様に書かない判断もありうる） |
| WF-14 | **要求の検証**（`ValidateRequest`・`<httpRuntime requestValidationMode>`）: `<`の後に英字が続く入力（`<a`・`<script`等）は、既定では例外（`HttpRequestValidationException`）になりエラー画面が出る | 共通機能仕様書に、要求の検証の有無と、引っかかったときの画面を書く | `<`を含む入力（例: `a<b`は通り`<b`は弾かれる、等の境界） |
| WF-15 | イベントの検証（`EnableEventValidation`）: 画面に無い選択肢の値を送ると例外になる | 共通機能仕様書に設定を書く | — |
| WF-16 | `TextBox`の`TextMode`（`Email`・`Number`・`Date`等）はHTML5の`type`として描画され、**ブラウザ自体が**形式の誤りを送信前に止める（検証コントロールのブラウザ側の検証とは別。空欄は止めないことが多い）。`type="email"`の欄は前後の空白をブラウザが取り除くため、空白はサーバーに届かない | 項目定義に描画される`type`を書き、ブラウザ側の入力チェックの表に「ブラウザが止める」ものとして書く。ソースからは分かりにくいので、現行の実行環境があれば実機で確かめる | 形式の誤り（`abc`）は送信されないこと、サーバー側の形式チェックに届く値（`a@b`等）での結果 |

## 3. 表示・書式

| ID | 挙動 | 仕様書への書き方 | テスト観点 |
|---|---|---|---|
| WF-20 | `GridView`・`DataGrid`・`Repeater`の表示: `BoundField`の`DataFormatString`（`{0:N0}`・`{0:yyyy/MM/dd}`）はカルチャに従う。`HtmlEncode`（既定は有効）。`<%# Eval("列", "{0:...}") %>`の書式。**`GridView`は0行でも空の`<table>`を出すことがある**（`EmptyDataTemplate`が無い場合。テストで「表がある」を件数の判定に使えない。Kartrisの検証・顧客一覧の画面） | 一覧の列ごとに、取得元・書式・NULL時の表示を書く | 書式の境界（桁区切り・負数・NULL） |
| WF-21 | `GridView`のページング・並べ替えはViewState・`ObjectDataSource`・`SqlDataSource`の設定で動き、並び順・1ページの件数が`.aspx`のマークアップに書かれている（コードビハインドに無い） | `.aspx`の`DataSource`・`SelectCommand`・`SortExpression`・`PageSize`も出典にする | ページの境界の件数、並べ替えの順 |
| WF-22 | **`SqlDataSource`・`ObjectDataSource`はSQL・呼び出すメソッドを`.aspx`に書く**（コードビハインドを読んでもDBアクセスが見えない） | リクエスト仕様書のDBアクセスに、`.aspx`のSQLを出典付きで書く | — |
| WF-23 | `<globalization culture uiCulture requestEncoding responseEncoding>`（`Shift_JIS`の画面もある）。カルチャで日付・数値の表示と解釈が変わる | 共通機能仕様書§0に設定を書く | 日付・金額の表示 |
| WF-24 | **リソースプロバイダー（`<globalization resourceProviderFactoryType>`）があると、`GetGlobalResourceObject`・`GetLocalResourceObject`・`<%$ Resources: %>`はDB等から文言を読む**。見つからないキーの戻り値（`Nothing`で空表示か、例外か、目印の文字列か）、言語の代わりに使う言語、キャッシュの有無と更新のきっかけは実装ごとに違う | 共通部品の仕様書に、文言の探し方（言語→代わりの言語→見つからないとき）とキャッシュを書く。単位の仕様書は文言のキーと既定言語の値を書く | 文言を変えた後の表示（キャッシュ）、存在しないキーの表示 |
| WF-25 | **出力キャッシュの`VaryByCustom`は、`Global.asax`の`GetVaryByCustomString`が処理した引数だけが効く**。処理しない引数（例: `culture`だけ）を渡すと基底の処理になり、キャッシュが言語・利用者で分かれない。`VaryByParam`の指定漏れも同じ。**ユーザーコントロールの部分キャッシュ**（`.ascx`の`<%@ OutputCache Duration>`）は棚卸しで洗い出す（`Grep`で`OutputCache`）。テストでは、他のテストで先に描かれた内容が期限まで残るので、`VaryByParam="*"`なら毎回違うクエリ（`&x=<一意な値>`）で開く | 出力キャッシュを持つ部品ごとに、何で分かれ、何で分かれないかを書く | 言語・利用者・クエリを変えたときに古い表示が返らないか |
| WF-26 | `CultureInfo`の生成・`Thread.CurrentCulture`の設定で、カルチャ名が不正・未対応だと例外（`CultureNotFoundException`）になる。`<globalization culture="auto">`ではブラウザの`Accept-Language`の先頭で決まる | クエリ・Cookie・DBのカルチャ名をそのまま使っている箇所と、例外時の扱いを書く | 不正なカルチャ名・未登録の言語を指定したときの表示 |
| WF-27 | `EnableViewState="false"`のコントロールや、コードで書き換えたプロパティ（ポップアップの題・ボタンの文言）は、ポストバックで書き換えない限り`.aspx`・`.ascx`の既定値に戻る | 書き換える処理と、戻る条件（エラーで再表示した場合等）を書く | エラーで同じ画面を再表示したときの題・文言 |
| WF-28 | `TextMode="Password"`の`TextBox`は、ポストバックの後に値を再描画しない（エラーで戻るとパスワード欄だけ空になる） | 入力内容の保持の欄に書く | エラーの後の入力の保持 |
| WF-29 | `UpdatePanel`の部分更新の中の`Response.Redirect`は、応答の中の`pageRedirect`としてブラウザが移る（HTTPの302にならない）。`ScriptManager.RegisterStartupScript`の`alert`は部分更新でも出る。`ModalPopupExtender`のポップアップの「×」等はブラウザ側で閉じるだけでポストバックしないことがある | 遷移・メッセージの出し方を、部分更新かどうかとあわせて書く。ポップアップの閉じ方ごとにポストバックの有無を書く | 部分更新の後の遷移先・alertの文言、閉じ方ごとのポストバックの有無 |

## 4. セッション・認証

| ID | 挙動 | 仕様書への書き方 | テスト観点 |
|---|---|---|---|
| WF-30 | セッション（`<sessionState mode timeout cookieless>`）。Session切れの検知は各画面・基底ページクラスで独自に行っていることが多い | 共通機能仕様書§2に、有効期限と切れたときの挙動を書く | セッション切れの後の操作（Cookieを消して再現する） |
| WF-31 | フォーム認証（`<authentication mode="Forms">`・`<authorization>`・`<location>`ごとの許可）、`Global.asax`の`Application_AuthenticateRequest`、基底ページクラスでの権限の確認 | 共通機能仕様書§1・§3に、どこで何を確かめているかを書く | 権限の無い利用者でのアクセス |
| WF-32 | `web.config`の`<location path="…">`で、特定のページ・フォルダだけ`validateRequest`・`authorization`・`requestFiltering`等を変えていることがある | 共通機能仕様書に、設定を変えているページと内容を一覧で書く（各単位の仕様書はそれを参照する） | 該当ページでの検証・認可の違い |

## 5. 実行環境とテスト

| ID | 挙動 | 仕様書・テストでの扱い |
|---|---|---|
| WF-40 | **.NET FrameworkのWebFormsはWindowsでしか動かない**（IIS・IIS Express）。Linux・WSLのDockerでは動かない。Windowsのコンテナ（`mcr.microsoft.com/dotnet/framework/aspnet`）はWindowsのホストが要る。Monoで動く場合もあるが、挙動が.NET Frameworkと違うので、現行の挙動の確認には使わない | `setup-test-env`の実行環境は、既存のテスト環境（Windowsのサーバー）か、WindowsのVM・コンテナにする。Playwrightはそこへネットワーク越しに接続できる（WSL・Linuxから実行してよい）。DB（SQL Server・Oracle）はLinuxのコンテナで動かせる |
| WF-41 | コントロールの`id`・`name`は`ctl00$MainContent$txtName`のように親の名前が付く（`ClientIDMode`で変わる）。画面のラベルが入力欄に結び付いていない（`asp:Label`の`AssociatedControlID`が無い）ことが多い | Page Objectでは`getByLabel`が使えない入力欄に、`[id$="txtName"]`（末尾一致）を使ってよい（Page Objectの中に限る。`CLAUDE.md` §8） |
| WF-42 | ボタン・リンクの多くは`__doPostBack`によるポストバック。部分更新（`UpdatePanel`）は、応答を待たずに次の操作をすると不安定になる | テストはクリックの後に、結果の表示（`expect(...).toBeVisible()`）か、`page.waitForResponse`で応答を待つ。`alert`によるエラーは`page.on('dialog')`で受けて文言を確かめる |
| WF-43 | リクエスト仕様書の単位: WebFormsはURLが同じまま、ポストバックで処理が変わる | REQ-IDはサーバー側のイベント（`btnSave_Click`・`gvList_RowCommand`の`CommandName`ごと等）ごとに振り（`UpdatePanel`の部分更新のPOST・`PostBackUrl`で別のページへ送るPOSTも1件のREQにする）、Method（POST）・URL（同じページ）・イベントの発生元のコントロール（`__EVENTTARGET`）・送られる入力欄を書く。初回表示（GET）と、`Page_Load`のポストバック時の共通の処理も1件ずつ書く |
| WF-44 | ジェネリックハンドラー（`.ashx`・`IHttpHandler`）の中で例外を握りつぶすと、HTTP 200の空の応答になる（エラー画面にもログにもならない） | ハンドラーごとに、失敗時の応答（ステータス・本文・ヘッダー）を書く。テスト: 存在しない・不正なパラメーターでの応答 |
| WF-45 | **`Assembly.LoadFrom`で読み込むプラグイン方式**: 読み込んだDLLはプロセスが掴み続け、差し替えにはアプリの再起動が要ることがある。プラグインごとの設定ファイル（`.dll.config`）はWebフォルダにあり、管理画面から書き換えられる | プラグインの見つけ方・有効化・設定の保存先を共通部品の仕様書に書く。テスト: テストでプラグインの設定を変えた後の戻し方（DBのスナップショットでは戻らない） |
| WF-46 | **テストの落とし穴: 戻り先のクエリ**。`?return=/Basket.aspx`のようなクエリを付けて開いた画面で、`waitForURL(/Basket\.aspx/)`は遷移の前のURLのクエリに一致して待たずに通る（見かけ上の合格になる） | 遷移先はURLの`pathname`（と`host`）で比べる。ホスト名はテストに書かず、接続先の設定から取る |
| WF-47 | **テストの落とし穴: 末尾一致のIDの重複**。WF-41の末尾一致（`[id$="btnCancel"]`）は、ミニバスケット・ヘッダー等の別の部品の同じ名前にも一致する | 末尾一致は、ポップアップ・パネル等のコンテナーの中に絞って使う（Page Objectの中で） |
| WF-48 | **テストの落とし穴: サーバー側の検証を確かめる**。ブラウザ側の検証を外すには、`Page_ClientValidate`の差し替えだけでは足りないことがある（ポストバックの後に再び止める）。検証コントロールの配列`Page_Validators`の各要素の`enabled`も`false`にする。CSSで非表示の文字（ヘッダーのアイコンの横の文言等）は`toBeVisible`で確かめられない | ブラウザ側の検証の外し方はPage Objectにまとめる。隠れた文字はDOMの文言・リンク先で確かめ、見た目は期待値にしない |
| WF-50 | **テストの落とし穴: AjaxControlToolkitの`TabContainer`**。開いているタブは画面の見た目ではなく、隠し項目`…_ClientState`のJSONの`ActiveTabIndex`に入る（非表示〈`Visible=False`〉のタブは数えない）。タブの見出しのクリックはブラウザ側で切り替わるだけで、サーバーへ送らない。**見出しをクリックしても`ActiveTabIndex`は更新されない**（初期値のまま。Kartrisの検証（商品の詳細画面・顧客の登録・編集の画面）で確認）。`ActiveTabIndex`が当てになるのはサーバーが描いた直後（初期表示・ポストバックの応答の直後）だけで、クリックの後の開いているタブは`.ajax__tab_active`のクラスかパネルの表示の状態で読む | 初期表示のタブはPage Objectで`input[id$="tabContainer_ClientState"]`の値を読む。見出しのクリックの後はパネルの`toBeVisible`/`toBeHidden`で待ち、開いているタブもそれで判定する |
| WF-51 | **テストの落とし穴: CSSの`text-transform`**。スキンのCSSで見出しを大文字にしていると、`innerText`（Playwrightの`innerText`・`toHaveText`の一部）は大文字の文字列を返す | 文言は`textContent`で取って比べる（現行の文言そのものを期待値にする。見た目は期待値にしない） |
| WF-52 | **テストの落とし穴: AjaxControlToolkitの`NoBot`（連投防止）**。表示から一定時間（既定は約2秒）未満の送信と、一定の時間の窓（例: 60秒）の中の回数を超える送信を、**メッセージを出さずに**受け付けない（画面は送信前と同じに見える） | 仕様書に`NoBot`の設定（`ResponseMinimumDelaySeconds`・`CutoffWindowSeconds`・`CutoffMaximumInstances`）と、弾いたときの見え方を書く。テストは、投稿の組の前で窓の長さ以上あけ、表示から3秒以上待ってから送り、組の中の投稿を上限未満にする。弾かれる場合のテストは書かない（時間に依存して不安定になる） |
| WF-53 | **テストの落とし穴: `UpdatePanel`の部分更新とサーバーのタイマーのポップアップ**。部分更新の応答の後、`ScriptManager`のスクリプトが自動で閉じるポップアップ（例: 「カートに追加しました」）を出す。閉じる前に次の操作をすると、次の応答の待ちが切れる | `page.waitForResponse`をクリックと**同時に**仕掛ける（`Promise.all`）。ポップアップの表示・消えるのを待ってから次の操作をする。固定の待ちを使う場合は、何を確かめる待ちかをコメントに書く |
| WF-54 | **ページの`Page_Load`は、子のユーザーコントロールの`Page_Load`より先に動く**。ページが検索語を読んでコントロールに渡し、コントロールも自分で同じ処理をすると、検索・ログの記録が1回の表示で2回走る | 1回の表示で動く処理を、ページとユーザーコントロールの順に並べて書く（同じ処理が2回動くならその旨と回数）。テスト: 1回の表示で増える行・呼ばれる回数 |
| WF-55 | **`IsNumeric`が真になる語を、エンコードせずURLに連結すると壊れる**。`IsNumeric("&H10")`は真（16進数）で、`?id=&H10`のように`&`がクエリの区切りになる。検索語が数字ならIDの画面へ移る作りで起きやすい（VB-05） | 数字と判定する関数と、判定が真になる語（`&H10`・`1e3`・`1,2`・`3.5`）の扱いを書く。テスト: 16進数・指数・桁区切り・小数の語 |
| WF-56 | **`FormView`・`DetailsView`の`Eval`の値は`DataBind`の時点のもの**。`DataBind`の後（`DataBound`・`Page_Load`の後半）でDBを書き換えても、画面に出る値は古いまま（次に開いたときに新しい値が出る）。`DataBound`で子コントロールの値を後から書き換える作りもある | 画面の値がどの時点のDBの値かを書く（表示の後にDBを書き換える処理があれば、画面とDBの値が1回ずれることを書く）。テスト: 開くたびに値が変わる項目は、2回続けて開いて画面とDBの値を比べる |
| WF-57 | **ViewStateはリダイレクトで消える**。`ViewState("x") = True`の後に`Response.Redirect`すると、移った先の画面では常に未設定になる（成功の表示を出すための印などが効かない）。Sessionやクエリで渡す作りとは違う | ViewStateに入れてからリダイレクトしている箇所を探し、移った先での挙動を書く。テスト: リダイレクトの後の画面で、印に依存する表示が出るか |
| WF-58 | **検証コントロールの`ValidationGroup`とボタンのグループが食い違うと、検証が走らない**。ユーザーコントロールの中の検証コントロールのグループと、ページ・ポップアップのボタンのグループを突き合わせる（グループ名の大文字小文字・別の名前）。サーバーで`Page.Validate("グループ")`・`Page.IsValid`を見るかもボタンごとに違う | ボタンごとに、走る検証コントロールの一覧とサーバーの確認の有無を書く。テスト: 必須の欄を空にして送ると保存されるか（検証が走らないなら、何が保存されるか） |
| WF-59 | **テストの落とし穴: すぐ消える成功表示・非表示のタブ・アイコンだけのボタン・改行**。①保存の後に数秒で消える成功表示を出すアプリ（マスターページ等にアプリが作った表示。WebFormsの機能ではない）では、クリックの前に短い間隔（30ms程度）の見張りを仕掛け、**直前の表示が消えてから**見張る（連続の保存で前の表示を拾う）。②`getByRole`は非表示のタブの中の要素に当たらない。③アイコンだけのボタンは、同じ名前（`Save`等）の別のボタンと重なって当たり、画像が通常のクリックを遮ることがある。④部分更新で送ったテキストエリアの改行はLFのまま保存される（全体のポストバックのCRLFと違う） | ①見張りの関数をPage Objectに置く。②非表示のパネルの値は`locator`で読む。③IDの末尾で指定し、遮られる場合はJSの`click()`。④改行を含む値の期待値をLFにする |
| WF-61 | **改修: 画面に入力の部品を足すと、サイトの共通CSSで見た目が崩れる**。要素の型ごとの指定（例: 管理側の`input{width:300px}`）は、足したチェックボックス・ラジオにも効き、幅が広がって隣のリンク・メニューに重なる。既存のテストは、重なった要素のクリックの失敗（別の要素が受け取る）で落ちる（Kartrisの改修011。行の先頭にチェックボックスを足し、行の「Select」のメニューのテストが落ちた） | 足す部品にはサイトのCSSの型ごとの指定を打ち消す指定（`style="width:auto"`・既存の狭い列のクラス）を付ける。部品を足したら、同じ画面の既存のテストを改修の直後に流す（見た目は期待値にしないので、崩れはクリックの失敗で初めて分かる） |
| WF-62 | **改修: サーバーコントロールの属性の中のJavaScriptに`<`・二重引用符を書かない**。`.ascx`・`.aspx`の`<asp:… OnClientClick="…">`や、`TemplateField`の中の`<input onclick="…">`に`<`（`i<l.length`）を書くと、パーサーが「server tag is not well formed」で失敗し、画面全体がHTTP 500になる（エラーページでは原因の行が分かりにくい）。属性を囲む引用符と同じ引用符も同じ | ループは`for(var i=l.length;i--;)`のように`<`を使わない形にするか、処理をコードビハインドの`ClientScript.RegisterClientScriptBlock`・別の`.js`に出す。文字列の中の二重引用符は`\x22`と書く（Kartrisの改修011） |
| WF-63 | **基底ページの権限の確かめが初回表示だけのとき（`If Not IsPostBack`の中）、ポストバックのボタンは権限を確かめない**。データを変えるボタンを足す改修では、ボタンの処理の最初で確かめ直す必要がある。確かめをログインのCookieに入った権限（暗号化した値）で行う作りでは、DBで権限を外しても、Cookieが有効な間は通る。また、確かめ直しで`Response.Write`・`Response.End`だけを返すと、`UpdatePanel`の中のボタンでは部分更新の応答として読めず、ブラウザは`Sys.WebForms.PageRequestManagerParserErrorException`になり画面に何も出ない（Kartrisの改修011。台帳 FND-SCR-036-15） | 改修の plan で、基底ページの権限の確かめがいつ（初回表示だけか、毎回か）、何を（DBかCookieか）読むかを出典で確かめる。確かめ直しのテストは、ブラウザのコンテキストのCookieを権限の無い利用者のものに差し替えて（`context.addCookies`）ボタンを押せば自動にできる。拒否の応答を画面にどう出すか（ログイン画面へ移す、`pageRedirect`にする〈WF-29〉）も決める |
