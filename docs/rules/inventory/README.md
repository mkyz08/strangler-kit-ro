# 技術別の棚卸しガイド

大規模モード（`docs/rules/scale_mode.md`）の`kickoff-spec`で、現行システムの仕様単位（画面・バッチ・
帳票・外部連携）とその規模を**機械的に**洗い出すための手掛かりを、現行システムの技術ごとにまとめる。
標準モードでも、棚卸しの網羅性を確認する目的で使ってよい。

AIが`legacy/`を読んで「たぶんこれで全部」と判断するのではなく、ファイルの種類・設定・定義から
数え上げ、その数とAIが作成した一覧の件数を突き合わせて網羅性を確認することが目的。

| ファイル | 対象技術 | スクリプト |
|---|---|---|
| `dotnet_framework.md` | C# / VB.NET / ASP.NET（.NET Framework）。WebForms・MVC・Webサイトプロジェクト | `scripts/inventory/dotnet.sh` |
| `php_dolibarr.md` | PHP（手続き型ページ＋モジュール記述子。Dolibarr型）。叩き台 | `scripts/inventory/php_dolibarr.sh` |
| `php_pageclass.md` | PHP（入口ファイル＋ページクラス＋テンプレート。EC-CUBE 2型）。叩き台 | `scripts/inventory/php_pageclass.py` |
| `nestjs_react.md` | TypeScript（サーバーがNestJS、画面がReactのSPA）。叩き台 | `scripts/inventory/nestjs_react.sh`（権限の検査とイベントの購読は`nestjs_guards.py`） |
| `java_spring.md` | Java（Spring MVC・Spring Boot。画面はThymeleaf）。叩き台 | `scripts/inventory/java_spring.py` |

技術によらず使うもの: `scripts/inventory/check_assignment.py`（候補の1件ずつに、仕様単位・範囲外・除外が割り当てられているかの点検。`kickoff-spec`ステップ3）。

対応するガイドが無い技術の場合、`kickoff-spec`はその旨をユーザーに報告し、ガイドを作成するか
（AIが`dotnet_framework.md`と同じ構成で叩き台を作り、ユーザーがレビューする）、ガイド無しで
進めるかを確認する。作成したガイドはツールキットに還元する。

## ガイドの構成

1. 規模の計測（言語別の行数、除外すべき自動生成コード・外部ライブラリ）
2. 画面の見つけ方
3. バッチの見つけ方
4. 帳票の見つけ方
5. 外部連携の見つけ方
6. DBアクセスの見つけ方（`docs/rules/db/`と`docs/テーブル一覧.md`の入力）
7. ソースからは分からないため、ユーザーに確認すべきこと
