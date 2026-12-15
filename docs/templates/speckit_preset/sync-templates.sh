#!/usr/bin/env bash
# Spec Kitを更新した後に、本家のテンプレートの変更を、このプリセットのテンプレートに取り込む。
#
#   base/<名前>.md       … このプリセットを作ったときの本家のテンプレート（共通の祖先）
#   templates/<名前>.md  … このプリセットのテンプレート（本家に足したもの）
#   <プロジェクト>/.specify/templates/<名前>.md … 更新後の本家のテンプレート
#
# 3つを git merge-file で突き合わせ、本家の変更とこちらの追加をまとめる。
# 衝突した箇所は <<<<<<< の印を残すので、手で直してから base/ を更新する。
#
# 使い方: sync-templates.sh <プロジェクトのルート> [--apply]
#   --apply を付けないと、取り込みの結果を見せるだけで何も書き換えない。
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
root="${1:?プロジェクトのルートを指定してください}"
apply="${2:-}"
status=0

for base in "$here"/base/*.md; do
  name="$(basename "$base")"
  ours="$here/templates/$name"
  theirs="$root/.specify/templates/$name"
  if [ ! -f "$theirs" ]; then
    echo "!! $name: 本家のテンプレートが見つからない（$theirs）"; status=1; continue
  fi
  if cmp -s "$base" "$theirs"; then
    echo "-- $name: 本家に変更なし"; continue
  fi
  merged="$(mktemp)"
  if git merge-file -p -L ours -L base -L upstream "$ours" "$base" "$theirs" > "$merged"; then
    echo "OK $name: 本家の変更を衝突なしで取り込める"
    result=ok
  else
    echo "!! $name: 衝突あり（<<<<<<< の箇所を手で直す）"
    result=conflict; status=1
  fi
  if [ "$apply" = "--apply" ]; then
    cp "$merged" "$ours"
    # 衝突なしなら、祖先を新しい本家に進める（衝突ありは手で直した後に進める）
    if [ "$result" = ok ]; then cp "$theirs" "$base"; fi
  else
    diff -u "$ours" "$merged" | sed "s|^|    |" || true
  fi
  rm -f "$merged"
done
exit $status
