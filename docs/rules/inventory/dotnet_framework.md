# 棚卸しガイド: C# / VB.NET / ASP.NET（.NET Framework）

対象: .NET Framework上のASP.NET WebForms・ASP.NET MVC（C#・VB.NET）、およびそれと同じソリューションに含まれる
コンソールアプリケーション・Windowsサービス等。言語・フレームワーク固有の隠れ仕様は`docs/rules/lang/`（`vbnet.md`・
`aspnet_webforms.md`）を併せて適用する。規模の計測と一覧の候補抽出は
`scripts/inventory/dotnet.sh <legacyのルート>`で行える（以下の観点を機械的に数える）。

## 1. 規模の計測

- 単位はソリューション（`.sln`）→ プロジェクト（`.csproj`・VB.NETは`.vbproj`）。各プロジェクトの`<OutputType>`で種類が分かる
  （`Library`: クラスライブラリ、`Exe`: コンソールアプリ、`WinExe`: GUIアプリまたはWindowsサービス）。
  Webアプリケーションプロジェクトは`Library`で、`<ProjectTypeGuids>`にWebの種類が含まれるか、
  `Web.config`を持つことで判別する。
- 行数は`.cs`・`.vb`・`.aspx`・`.ascx`・`.master`・`.cshtml`・`.vbhtml`を数える。C#とVB.NETが混在する場合は言語ごとに数える。
- **除外する**: `*.designer.cs`・`*.designer.vb`（デザイナ自動生成）、`Reference.cs`・`Reference.vb`（サービス参照の
  自動生成）、型付きDataSetの生成コード（`*.xsd`に対応する`*.Designer.cs`・`*.Designer.vb`）、VB.NETの`My Project/`の
  自動生成（`Settings.Designer.vb`・`Resources.Designer.vb`・`Application.Designer.vb`・`AssemblyInfo.vb`）、`packages/`（NuGet）、
  `bin/`・`obj/`、`Scripts/`配下のjQuery等の外部JavaScriptライブラリ。
- 共通ライブラリ（複数のプロジェクトから参照される`Library`プロジェクト）は、行数が多くても仕様単位
  ではない。どのプロジェクトから参照されているか（`<ProjectReference>`）を記録する。
- **Webサイトプロジェクト**（プロジェクトファイルが無く、フォルダがそのままWebアプリ。VB.NETの古いシステムに多い）:
  `.sln`の`Project("{E24C65DC-…}")`またはフォルダに`Web.config`と`App_Code/`があることで判別する。`.aspx`の`@ Page`ディレクティブが
  `CodeFile=`（Webサイト。実行時にコンパイル）か`CodeBehind=`（Webアプリケーション。事前にビルド）かを確認する。
  `App_Code/`のクラスは共通部品の候補。
- **VB.NETのオプション**: `.vbproj`の`<OptionStrict>`・`<OptionExplicit>`・`<OptionCompare>`・`<OptionInfer>`（Webサイトは
  `Web.config`の`<compilation><compilers>`の`compilerOptions`や`<pages strict="" explicit="">`）と、ファイルの先頭の`Option`文の
  件数を記録する（挙動が変わる。`docs/rules/lang/vbnet.md`）。

## 2. 画面の見つけ方

- **WebForms**: `.aspx`ファイルが原則1画面。`.ascx`（ユーザーコントロール）・`.master`（マスターページ）は
  画面の部品であり仕様単位ではない。コードビハインド（`.aspx.cs`・`.aspx.vb`）の`Page_Load`・ボタンのクリック
  イベント・`IsPostBack`による分岐に業務ロジックが書かれていることが多い。VB.NETではイベントとメソッドの結び付きが
  `Handles`句にある（`docs/rules/lang/vbnet.md` VB-42）。`.aspx`のマークアップの`SqlDataSource`・`ObjectDataSource`・
  検証コントロールにも仕様が書かれている（`docs/rules/lang/aspnet_webforms.md` WF-10・WF-22）。1つの`.aspx`が
  `MultiView`/`Panel`の切り替えや`QueryString`で複数の業務画面を兼ねている場合は、ユーザー操作単位で
  分割を検討する。
- **MVC**: `Controller`を継承するクラス（VB.NETは`Inherits Controller`）のアクションメソッドと、対応する`Views/<Controller>/*.cshtml`・`*.vbhtml`。
  ルーティングは`App_Start/RouteConfig.cs`（`.vb`）と`[Route]`属性（VB.NETは`<Route>`）。`[HttpPost]`のアクションは同じ画面の
  更新処理であることが多い。
- 認証・認可: `Web.config`の`<authentication>`・`<authorization>`（`<location>`ごとの設定を含む）、
  `[Authorize]`属性、`Global.asax`、独自の基底ページクラス（全画面が継承する`BasePage`等で認可を
  行っていることが多い）。
- `.ashx`（ジェネリックハンドラー）・`.asmx`/`.svc`（Webサービス）は画面ではない。ファイルのダウンロードや
  外部連携の入口であることが多いので、帳票・外部連携の候補として扱う。

## 3. バッチの見つけ方

- `<OutputType>Exe</OutputType>`のプロジェクト（`static void Main`、VB.NETは`Module`の`Sub Main`を持つ。Windowsフォームの
  アプリケーションフレームワーク（`My Project/Application.myapp`）で起動する場合もある）。1つのexeが引数でジョブを
  切り替える場合は、ジョブごとに別のバッチとして数える（`Main`の引数の分岐を確認する）。
- Windowsサービス（`ServiceBase`を継承するクラス。VB.NETは`Inherits ServiceBase`）、タイマーで定期処理をする常駐プロセス。
- Webアプリ内の定期処理（`Global.asax`の`Application_Start`で起動するタイマー、Quartz.NET・Hangfireの
  ジョブ定義）。
- バッチの`App.config`の接続文字列・`appSettings`（入出力フォルダのパス等）。

## 4. 帳票の見つけ方

- ライブラリの利用（`packages.config`・`.csproj`の参照）で当たりを付ける。
  - PDF: iTextSharp、PdfSharp/MigraDoc、Crystal Reports（`.rpt`）、RDLC/ReportViewer（`.rdlc`）、
    ActiveReports等。
  - Excel: NPOI、ClosedXML、EPPlus、Excel COM（`Microsoft.Office.Interop.Excel`。サーバーにExcelが
    必要な構成）、テンプレートとなる`.xlsx`/`.xls`ファイル。
  - CSV: CsvHelper、または`StreamWriter`での手組み（`Response.ContentType = "text/csv"`、
    `Content-Disposition`ヘッダの設定箇所を検索する）。
- 帳票定義ファイル（`.rpt`・`.rdlc`）、Excelテンプレートは1ファイルが1帳票の候補。
- 画面のボタンからダウンロードさせるもの（`Response.BinaryWrite`・`Response.TransmitFile`・
  `FileResult`を返すMVCアクション）と、バッチが出力するもの（共有フォルダへの出力）の両方がある。

## 5. 外部連携の見つけ方

- WCF・ASMXのサービス参照（`Service References/`、`Connected Services/`、`Web.config`の`<client>`）、
  自システムが公開するサービス（`.svc`・`.asmx`）。
- HTTP: `HttpClient`・`WebClient`・`HttpWebRequest`。FTP: `FtpWebRequest`、FTPライブラリ。
  メール: `SmtpClient`。
- ファイル連携: 共有フォルダ（UNCパス`\\server\...`）への入出力、固定長・CSVファイルの読み書き。
  **相手システムがファイル形式（文字コード・改行コード・固定長の桁数・ヘッダの有無）に依存している**
  ため、形式を正確に記録する。
- DBリンク・他システムのDBへの直接接続（接続文字列が複数ある場合）。

## 6. DBアクセスの見つけ方

- 接続文字列: `Web.config`・`App.config`の`<connectionStrings>`。プロバイダ名（`Oracle.ManagedDataAccess`・
  `System.Data.OracleClient`・`System.Data.SqlClient`等）で現行DB製品が分かる。
- ADO.NET（`OracleCommand`・`SqlCommand`の`CommandText`）、型付きDataSet（`.xsd`内のSQL）、
  Entity Framework 6（`DbContext`、`.edmx`）、Dapper、ストアドプロシージャ呼び出し
  （`CommandType.StoredProcedure`）。SQLが文字列として散在することが多いので、`SELECT`・`INSERT`・
  `UPDATE`・`DELETE`・`MERGE`をキーワードに検索する。VB.NETでは、SQLを`& _`の行継続で組み立てる書き方、
  `StringBuilder.Append`、XMLリテラル（`<sql><![CDATA[ SELECT … ]]></sql>.Value`）で書くことがある。WebFormsでは`.aspx`の
  `SqlDataSource`の`SelectCommand`等にもSQLがある。
- DDLがソースに含まれていないことが多い。その場合はユーザーに提供を依頼する（`docs/テーブル一覧.md`の
  網羅性に直結する）。
- **Entity Framework 6のコードファーストの場合**: テーブル名は`EntityTypeConfiguration`の`ToTable("...")`だけでなく、
  エンティティクラスの`[Table("...")]`属性、多対多の`Map(m => m.ToTable(...))`でも定義される（SmartStoreNET検証で
  `[Table]`属性の4テーブルを棚卸しで漏らした）。最も確実な情報源は、**最新のマイグレーションの`.resx`に含まれる
  モデルのスナップショット（`Target`。gzip＋base64のEDMX）**で、EFが規約・属性・マッピングを適用した確定結果
  （テーブル・列・型・NULL可否・IDENTITY・外部キー・索引の注釈）を持つ。ただし生SQL（`Sql("ALTER COLUMN ...")`）で
  後から変えた列はスナップショットに反映されないので、マイグレーションの生SQLも確認する。

## 6.5 文字コードと、参照されるのに無いファイル

- **UTF-8でないソース**: 棚卸しスクリプトの`source_non_utf8.txt`（推定の文字コード付き）。古いVB.NET・WebFormsでは、Shift_JIS（日本のシステム）や
  Windows-1252のファイルが混ざる。`legacy-analyzer`への指示に一覧を渡し、文字列を仕様書に引用するときは文字コードを変換して確かめさせる
  （Grep・Readでは文字化けした行を読み違えやすい）。
- **Grepで調べるときの注意**: Windowsのソースは改行がCRLFのため、正規表現の`$`が行末に一致しない（`\s*$`か`\r?$`で書く）。
  件数を数えるときは出力の形を件数にし（`Grep`の`output_mode: count`・`grep -c`）、`-o`で大量の一致を出さない。
  `legacy-analyzer`への指示に、この注意とUTF-8でないファイルの一覧を入れる。
- **コードが参照するのに同梱されていないファイル**: 設定ファイル（`Skins.config`等）・マスターページ・テンプレート・リソースを、存在を確かめて
  から読む実装（`File.Exists(Server.MapPath(...))`・`Try … Catch`で握りつぶす読み込み）は、ファイルが無いと黙って既定の動きになる。
  `File.Exists`・`MapPath`・`Load(`の引数のパスを`Grep`で集め、`legacy/`に実在するかを確かめ、無いものを
  `docs/01_現行アーキテクチャ概要.md`の「現行を動かすために必要なもの」に「参照されるが同梱されていないファイル」として書く
  （本番には有る可能性があるため、ユーザーに確認する）。

## 6.6 ソースの無いDLL（プラグイン・社内ライブラリ）

- ソースが無くても、.NETのDLLのメタデータには型・メソッド・プロパティ（`get_<名前>`・`set_<名前>`）・参照するアセンブリの名前が残る。
  `strings -e l <DLL>`・`strings <DLL>`（UTF-16とASCIIの両方）、`monodis --typedef/--method <DLL>`（monoがあれば）で抜き出し、
  呼び出し側のコードと突き合わせてインターフェースの形（メンバーの名前）を確定する。中身の処理は未確定事項に残す。
- 同梱の`<DLL>.config`（設定項目と既定値）・XMLドキュメント（`<DLL>.xml`）・`App.config`も手掛かりになる。
- `legacy-analyzer`にはBashが無いため、オーケストレーターが抜き出した名前の一覧を作業用のファイルに置いて渡す。

## 7. ユーザーに確認すべきこと（ソースからは分からない）

- **バッチの起動条件**: ジョブスケジューラ（Windowsタスクスケジューラ、JP1、Hinemos等）のジョブ定義・
  実行順序・実行時刻・先行ジョブとの依存関係。ソースには無いことがほとんど。
- **外部連携の相手と取り決め**: 相手システム、ファイル受け渡しのタイミング、障害時の再送の取り決め。
- **帳票の利用者と重要度**: 誰が何に使うか（法定帳票か、社内の参考資料か）。現新比較の厳密さを決める材料。
- DDL・DB定義、本番のデータ件数（バッチの性能要件の判断材料）。
- 現行を動かせる環境があるか（現新比較で現行の実際の出力を取得できるか）。
