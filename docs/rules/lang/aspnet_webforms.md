# フレームワークルール: ASP.NET WebForms（.NET Framework）

接頭辞: `WF-`。現行に`.aspx`の画面がある場合に適用する（コードビハインドがC#でもVB.NETでも同じ）。書式は`README.md`参照。

> 叩き台（2026-12、実案件で未確認）。`Web.config`の`<pages>`・`<globalization>`・`<sessionState>`・`<httpRuntime>`の値で
> 挙動が変わるものは、値を`docs/01_legacy_architecture_overview.md`と共通機能仕様書に記録し、その値どおりに読む。

## 1. ページの処理の流れ

| ID | 挙動 | 仕様書への書き方 | テスト観点 |
|---|---|---|---|
| WF-01 | **1回のポストバックで、ページの処理は決まった順に動く**: `Page_Init` → `Page_Load`（`IsPostBack`で初回表示と分岐） → 変更イベント（`TextChanged`・`SelectedIndexChanged`・`CheckedChanged`。`AutoPostBack`でなくても、値が変わっていれば次のポストバックで発生する） → ボタン等のクリックイベント → `Page_PreRender` → 描画。マスターページ・ユーザーコントロールの同じ段階も絡む | リクエスト仕様書の処理内容は、この順で書く（`Page_Load`のポストバック時の処理、変更イベント、クリックイベントを分けて、それぞれ出典を付ける）。`IsPostBack`の分岐を書き落とさない | 入力欄を変更してからボタンを押したときの結果（変更イベントの処理が先に効く） |
| WF-02 | **画面の状態をViewStateに持つ**（一覧の内容、ページ番号、並び順、前回の検索条件、コントロールの値）。サーバーで再検索せずにViewStateの値で処理していることがある | 画面の状態（何をViewState・Session・隠し項目に持つか）を画面仕様書の「画面の状態の持ち方」に書く。登録の直前にDBが変わっても古い値で処理される等の挙動に注意 | 一覧を表示した後に別の利用者がデータを変えてから操作したときの結果（手動確認の候補） |
| WF-03 | `Response.Redirect`（URLが変わる。2回目のリクエスト）と`Server.Transfer`（URLが変わらない。同じリクエストの中で別ページの処理）。`Response.Redirect(url)`は以降の処理を中断する（`endResponse`の既定は`True`） | 遷移の方法と、遷移後のURLを書く | 遷移後のURL・ブラウザの戻る・再読み込み |
| WF-04 | 部分的なポストバック（`UpdatePanel`）。画面の一部だけが更新され、エラーは画面の中ではなくブラウザのダイアログ（`alert`）やスクリプトのエラーとして出ることがある | 部分更新の範囲と、エラー時の表示を書く | 部分更新の後の表示、エラーのダイアログの文言 |

## 2. 入力の検証

| ID | 挙動 | 仕様書への書き方 | テスト観点 |
|---|---|---|---|
| WF-10 | **検証コントロール**（`RequiredFieldValidator`・`RangeValidator`・`CompareValidator`・`RegularExpressionValidator`・`CustomValidator`）は、ブラウザ側とサーバー側の両方で動く。サーバー側の結果は`Page.IsValid`で確かめる必要があり、**確かめていない処理はブラウザ側の検証を通らない送信で素通りする** | 検証コントロールごとに、条件・エラーの文言（`ErrorMessage`と`Text`の違い、`ValidationSummary`の表示）・検証のタイミングを書く。`Page.IsValid`を確かめていない処理は、セキュリティ上の懸念点・現行のバグの候補として書く | 各検証の境界値。検証のエラーと、その文言の表示位置 |
| WF-11 | `ValidationGroup`・`CausesValidation="False"`（キャンセル・戻る等のボタンは検証しない）。グループが違うボタンでは別の検証だけが動く | ボタンごとに、どの検証が動くかを書く | 検証しないボタンを、不正な入力のまま押したときの結果 |
| WF-12 | `RangeValidator`・`CompareValidator`の`Type`（`Integer`・`Double`・`Date`・`Currency`・`String`）は、カルチャに従って値を解釈する（日付の形式・桁区切り）。`RequiredFieldValidator`は前後の空白を取り除いて判定する | 型と、受け付ける形式を書く | 空白だけの入力、全角数字、日付の形式違い |
| WF-13 | `TextBox`の`MaxLength`はブラウザ側の制限だけで、サーバーでは確かめない（`TextMode="MultiLine"`では効かない場合がある） | 長さの上限が、ブラウザの制限か、サーバーの検証か、DBの桁かを書き分ける | 上限を超える値を送ったとき（ブラウザの制限を外した送信は、権限のテストと同様に書かない判断もありうる） |
| WF-14 | **要求の検証**（`ValidateRequest`・`<httpRuntime requestValidationMode>`）: `<`の後に英字が続く入力（`<a`・`<script`等）は、既定では例外（`HttpRequestValidationException`）になりエラー画面が出る | 共通機能仕様書に、要求の検証の有無と、引っかかったときの画面を書く | `<`を含む入力（例: `a<b`は通り`<b`は弾かれる、等の境界） |
| WF-15 | イベントの検証（`EnableEventValidation`）: 画面に無い選択肢の値を送ると例外になる | 共通機能仕様書に設定を書く | — |

## 3. 表示・書式

| ID | 挙動 | 仕様書への書き方 | テスト観点 |
|---|---|---|---|
| WF-20 | `GridView`・`DataGrid`・`Repeater`の表示: `BoundField`の`DataFormatString`（`{0:N0}`・`{0:yyyy/MM/dd}`）はカルチャに従う。`HtmlEncode`（既定は有効）。`<%# Eval("列", "{0:...}") %>`の書式 | 一覧の列ごとに、取得元・書式・NULL時の表示を書く | 書式の境界（桁区切り・負数・NULL） |
| WF-21 | `GridView`のページング・並べ替えはViewState・`ObjectDataSource`・`SqlDataSource`の設定で動き、並び順・1ページの件数が`.aspx`のマークアップに書かれている（コードビハインドに無い） | `.aspx`の`DataSource`・`SelectCommand`・`SortExpression`・`PageSize`も出典にする | ページの境界の件数、並べ替えの順 |
| WF-22 | **`SqlDataSource`・`ObjectDataSource`はSQL・呼び出すメソッドを`.aspx`に書く**（コードビハインドを読んでもDBアクセスが見えない） | リクエスト仕様書のDBアクセスに、`.aspx`のSQLを出典付きで書く | — |
| WF-23 | `<globalization culture uiCulture requestEncoding responseEncoding>`（`Shift_JIS`の画面もある）。カルチャで日付・数値の表示と解釈が変わる | 共通機能仕様書§0に設定を書く | 日付・金額の表示 |

## 4. セッション・認証

| ID | 挙動 | 仕様書への書き方 | テスト観点 |
|---|---|---|---|
| WF-30 | セッション（`<sessionState mode timeout cookieless>`）。Session切れの検知は各画面・基底ページクラスで独自に行っていることが多い | 共通機能仕様書§2に、有効期限と切れたときの挙動を書く | セッション切れの後の操作（Cookieを消して再現する） |
| WF-31 | フォーム認証（`<authentication mode="Forms">`・`<authorization>`・`<location>`ごとの許可）、`Global.asax`の`Application_AuthenticateRequest`、基底ページクラスでの権限の確認 | 共通機能仕様書§1・§3に、どこで何を確かめているかを書く | 権限の無い利用者でのアクセス |

## 5. 実行環境とテスト

| ID | 挙動 | 仕様書・テストでの扱い |
|---|---|---|
| WF-40 | **.NET FrameworkのWebFormsはWindowsでしか動かない**（IIS・IIS Express）。Linux・WSLのDockerでは動かない。Windowsのコンテナ（`mcr.microsoft.com/dotnet/framework/aspnet`）はWindowsのホストが要る。Monoで動く場合もあるが、挙動が.NET Frameworkと違うので、現行の挙動の確認には使わない | `setup-test-env`の実行環境は、既存のテスト環境（Windowsのサーバー）か、WindowsのVM・コンテナにする。Playwrightはそこへネットワーク越しに接続できる（WSL・Linuxから実行してよい）。DB（SQL Server・Oracle）はLinuxのコンテナで動かせる |
| WF-41 | コントロールの`id`・`name`は`ctl00$MainContent$txtName`のように親の名前が付く（`ClientIDMode`で変わる）。画面のラベルが入力欄に結び付いていない（`asp:Label`の`AssociatedControlID`が無い）ことが多い | Page Objectでは`getByLabel`が使えない入力欄に、`[id$="txtName"]`（末尾一致）を使ってよい（Page Objectの中に限る。`CLAUDE.md` §8） |
| WF-42 | ボタン・リンクの多くは`__doPostBack`によるポストバック。部分更新（`UpdatePanel`）は、応答を待たずに次の操作をすると不安定になる | テストはクリックの後に、結果の表示（`expect(...).toBeVisible()`）か、`page.waitForResponse`で応答を待つ。`alert`によるエラーは`page.on('dialog')`で受けて文言を確かめる |
| WF-43 | リクエスト仕様書の単位: WebFormsはURLが同じまま、ポストバックで処理が変わる | REQ-IDはサーバー側のイベント（`btnSave_Click`・`gvList_RowCommand`の`CommandName`ごと等）ごとに振り、Method（POST）・URL（同じページ）・イベントの発生元のコントロール（`__EVENTTARGET`）・送られる入力欄を書く。初回表示（GET）と、`Page_Load`のポストバック時の共通の処理も1件ずつ書く |
