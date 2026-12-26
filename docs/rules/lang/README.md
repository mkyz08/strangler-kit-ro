# 現行の言語・フレームワーク固有の挙動のルール集

現行システムの言語・フレームワークには、ソースを素直に読んだだけでは見落としやすい**既定の挙動**がある
（例: VB.NETの`CInt(2.5)`は2になる、ASP.NET WebFormsでは入力欄の変更イベントがボタンのクリックより先に動く）。
これらは現行システムの隠れ仕様であり、仕様書に書き落とすとテストの期待値を誤り、将来の改修・移行で業務結果が変わる原因になる。
`docs/rules/db/`（現行DB固有の挙動）と同じ考え方で、ID付きのルールとして整理し、次の2つに使う。

1. **仕様書に書く**: `legacy-analyzer`は、業務結果が言語・フレームワークの既定の挙動に依存している箇所を、ルールIDで仕様書の
   「現行のDB・言語固有の挙動への依存」の章（画面はリクエスト仕様書§8）に記載する。
2. **テストで固定する**: `test-engineer`は、仕様書に書かれたルールIDの「テスト観点」をテストケースに加える。

## ファイル構成

| ファイル | 内容 | 接頭辞 | 適用条件 |
|---|---|---|---|
| `vbnet.md` | VB.NET（Visual Basic .NET）の言語仕様・`Microsoft.VisualBasic`の関数の既定の挙動 | `VB-` | 現行にVB.NETのコード（`.vb`）がある場合 |
| `aspnet_webforms.md` | ASP.NET WebForms（.NET Framework）のページの処理の流れ・状態の持ち方・検証・実行環境 | `WF-` | 現行に`.aspx`の画面がある場合（C#・VB.NETとも） |
| `php.md` | PHP 7.4・8系の言語仕様と標準関数の既定の挙動（代表箇所はEC-CUBE 2.25.0） | `PHP-` | 現行にPHPのコードがある場合 |
| `smarty.md` | Smarty 5の既定の挙動と、EC-CUBE 2のテンプレートの設定・独自の修飾子 | `SM-` | 現行にSmartyのテンプレート（`.tpl`）がある場合 |
| `typescript.md` | TypeScript・JavaScript（Node.js・NestJS・Objection.js・React）の数値・日付・検証の既定の挙動 | `JS-` | 現行にTypeScript・JavaScriptのコード（`.ts`・`.tsx`・`.js`）がある場合 |
| `java.md` | Java（Spring MVC・Spring Boot・Hibernate・Thymeleaf・POI）の既定の挙動 | `JV-` | 現行にJavaのコード（`.java`）がある場合 |

適用するルール集は`kickoff-spec`で決め、`docs/01_現行アーキテクチャ概要.md`に記録する。ルール集が無い言語・フレームワークの
場合は、`docs/rules/db/README.md`「ルール集が無いDB製品の場合」と同じく、ユーザーに確認して叩き台を作るか決める。

## ルールの書式

- **ID**: `<接頭辞>-<2桁番号>`。番号は分類ごとに10刻みで区切る。廃止したIDは欠番にし、再利用しない。
- **挙動**: 現行の言語・フレームワークがどう振る舞うか。
- **仕様書への書き方**: 仕様書に何を書くか（見落としやすい点）。
- **テスト観点**: `test-engineer`が`03_test_spec.md`に加えるべき具体的なケース。
- **確認**: 「実測」か「知識」か（`docs/rules/db/README.md`「ルールの書式」「ルールを確かめる手順」。新しく作るルール集では必ず設ける）。

`vbnet.md`・`aspnet_webforms.md`の挙動は.NET Framework 4.x の既定を前提に書いている（`php.md`・`smarty.md`・`typescript.md`の前提は各ファイルの冒頭）。プロジェクトの設定（`Option Strict`・`Option Compare`・`Web.config`の
`<globalization>`等）で変わるものは、その設定を`docs/01_現行アーキテクチャ概要.md`に記録し、設定どおりに読む。
本ルール集は叩き台であり（2026-12、実案件で未確認）、実案件で確かめた結果で直す。
