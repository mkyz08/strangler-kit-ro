#!/usr/bin/env node
/*
 * Markdown の中の Mermaid の図（```mermaid のブロック）をブラウザで描いて、構文の誤りを点検し、見た目を画像に書き出す。
 * GitHub・VS Code のプレビューで崩れる図（構文の誤り、ラベルの重なり）を、コミットの前に見つけるため（writing_style.md §2）。
 *
 * 使い方（tests/ で実行する。Playwright と mermaid は tests/node_modules のものを使う。mermaid が無ければ `npm i -D mermaid`）:
 *   cd tests && node ../scripts/spec/check_mermaid.cjs [--out <画像を書くフォルダ>] <Markdownのファイル...>
 *
 * 結果: 図ごとに「ファイル 図の番号 ok / ERR <理由>」。1つでも ERR があれば終了コード1。
 * --out を付けると、描けた図を <ファイル名>_<番号>.png に書く（重なりは画像を見て確かめる）。
 */
'use strict';
const fs = require('fs');
const path = require('path');

async function main() {
  const args = process.argv.slice(2);
  let out = null;
  const files = [];
  for (let i = 0; i < args.length; i++) {
    if (args[i] === '--out') out = args[++i];
    else files.push(args[i]);
  }
  if (!files.length) { console.error('使い方: node check_mermaid.cjs [--out <フォルダ>] <Markdown...>'); process.exit(2); }
  const nm = path.join(process.cwd(), 'node_modules');
  const mm = path.join(nm, 'mermaid', 'dist', 'mermaid.min.js');
  if (!fs.existsSync(mm)) { console.error(`mermaid が無い（${mm}）。tests/ で npm i -D mermaid`); process.exit(2); }
  const { chromium } = require(path.join(nm, '@playwright', 'test'));
  if (out) fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch();
  let errors = 0, count = 0;
  try {
    const page = await browser.newPage({ viewport: { width: 1200, height: 800 } });
    await page.setContent('<html><body></body></html>');
    await page.addScriptTag({ path: mm });
    await page.evaluate(() => mermaid.initialize({ startOnLoad: false }));
    for (const f of files) {
      const text = fs.readFileSync(f, 'utf8');
      const blocks = [...text.matchAll(/```mermaid\r?\n([\s\S]*?)```/g)].map(m => m[1]);
      for (let i = 0; i < blocks.length; i++) {
        count++;
        const r = await page.evaluate(async ([src, id]) => {
          try { const { svg } = await mermaid.render(id, src); document.body.innerHTML = svg; return 'ok'; }
          catch (e) { return 'ERR ' + e.message.split('\n')[0]; }
        }, [blocks[i], 'm' + count]);
        console.log(`${f} 図${i + 1} ${r}`);
        if (r !== 'ok') { errors++; continue; }
        if (out) await page.locator('svg').first().screenshot({ path: path.join(out, `${path.basename(f, '.md')}_${i + 1}.png`) });
      }
    }
  } finally {
    await browser.close();
  }
  console.log(`図 ${count} 個、誤り ${errors} 個`);
  process.exit(errors ? 1 : 0);
}
main().catch(e => { console.error(e.message); process.exit(1); });
