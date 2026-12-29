#!/usr/bin/env node
/*
 * 画面イメージに、画面仕様書の項目定義（§4）の番号を描き込んで採取する。
 * 仕様書の本文に埋め込んだ画像で「No.19 は画面のどこか」が一目で分かるようにする（writing_style.md §2）。
 *
 * 使い方（tests/ で実行する。Playwright は tests/node_modules のものを使う）:
 *   cd tests && node ../scripts/spec/numbered_screenshot.cjs ../docs/screens/<ID>_<名前>/images/<名前>.marks.json
 *
 * 改修の画面HC（前後の比較）: 同じ設定に --phase 前 / --phase 後 を付けて撮ると、out の代わりに <設定の名前>_前.png・_後.png に書く
 * （設定は <名前>.hc.json。marks は省略できる。一覧は scripts/spec/gen_screen_hc.py が作る）。
 * 改修前の画像は撮り直せないことがあるので、既にある _前.png は --force が無ければ上書きしない。
 *
 * 設定（JSON。画像と同じフォルダに置き、採取し直せるようにする）:
 *   {
 *     "path": "admin/customers.aspx",           // TARGET_BASE_URL からの相対。path・goto・fill・select の値の ${名前} は環境変数の値になる（管理画面のフォルダ名等。例: "${TARGET_ADMIN_PATH}/order/"）
 *     "login": {                                // 省略するとログインしない
 *       "path": "Admin/", "user": "Username", "password": "Password", "submit": "Submit",   // 入力欄のラベル（無ければプレースホルダー）・ボタンの名前
 *       // ラベルもプレースホルダーも無い入力欄は、代わりに "userSel": "input[name=login_id]"・"passwordSel"・"submitSel" でセレクタを書く（ログインの後はURLが変わるまで待つ。変わらない作りなら "wait": ミリ秒 で待つ）。submit はボタンでもリンクでもよい
 *       "userEnv": "TARGET_ADMIN_USER", "passwordEnv": "TARGET_ADMIN_PASSWORD"             // 値を読む環境変数
 *     },
 *     "storageState": ".auth/ADMIN.json",      // 省略可。tests/ からの相対。テストが保存したログインの状態を使う（二要素認証・ログインの回数制限があるとき。login の代わり。
 *                                                // 切れているとログイン画面が写る。先にその役割を使うテストを1件流すと、状態が新しくなる）
 *     "out": "SCR-001_numbered.png",            // 設定と同じフォルダに書く
 *     "device": "iPhone 13",                    // 省略可。Playwright の端末名（画面の大きさ・User-Agent・タッチ）。端末でテンプレートが変わる画面のスマートフォン版に使う。画像は等倍で書く
 *     "viewport": [1280, 900],                 // 縦に長い画面は高さをページ全体が入る値にする（足りないと下の部品が描かれないことがある）
 *     "before": [{ "check": "input[name=chkSelect]" }, { "fill": ["#id", "値"] }, { "click": "#id" }],
 *                                                // ほかに { "goto": "相対URL" }・{ "select": ["#id", "値"] }・{ "wait": ミリ秒 }（アニメーションの終わりを待つ）。上から順に行う
 *     "marks": [{ "no": 1, "sel": "h1" }, { "no": 20, "sel": "input[name=chkSelect]", "nth": 0, "side": "right" }],
 *                                                // no は文字列でもよい（"C-10"・"列2"）。sel は見た目の部品を指す（select2 等で包まれるかは画面ごとに確かめ、決め打ちしない）
 *                                                // fit: "text" で、要素の全幅でなく中の文字の幅を囲む（ブロック要素が縦に詰まる所で、番号が文字に重ならない）
 *                                                // side: 番号の位置。"left"（左上。既定）か "right"（右。小さい部品が並ぶとき）
 *     "fit": "main",                             // 省略可。内側の枠でスクロールする画面（fullPageでは下が写らない）は、その枠を指すと、中身の高さに窓を合わせる
 *     "padding": 24,                             // 印を付けた要素を囲む範囲だけを切り出す。省略時はページ全体
 *     "locale": "ja-JP", "timezoneId": "Asia/Tokyo"   // 省略時は tests/playwright.config.ts の値（テストと同じ表示にする）。文字で書かれていなければ環境変数 TARGET_LOCALE・TARGET_TIMEZONE、それも無ければ ja-JP・Asia/Tokyo
 *   }
 *
 * 接続先・ログインの値は環境変数、無ければ tests/.env から読む（値は表示しない）。
 * ログインすると現行のDBにセッションの行が残る（テスト用の環境に限って使う）。
 */
'use strict';
const fs = require('fs');
const path = require('path');

function loadEnv() {
  const f = path.join(process.cwd(), '.env');
  if (!fs.existsSync(f)) return;
  for (const line of fs.readFileSync(f, 'utf8').split(/\r?\n/)) {
    const m = line.match(/^([A-Z0-9_]+)=(.*)$/);
    if (m && process.env[m[1]] === undefined) process.env[m[1]] = m[2];
  }
}

// ${名前} を環境変数の値にする。無い名前は、黙って空にせずに止める
function expand(s) {
  return String(s).replace(/\$\{([A-Z0-9_]+)\}/g, (_, k) => {
    if (process.env[k] === undefined) throw new Error(`環境変数 ${k} がない（設定の ${s}）`);
    return process.env[k];
  });
}

// tests/playwright.config.ts の use の locale・timezoneId を読む（テストと同じ言語・時刻で採取するため）
function fromConfig(key) {
  const f = path.join(process.cwd(), 'playwright.config.ts');
  if (!fs.existsSync(f)) return undefined;
  const m = fs.readFileSync(f, 'utf8').match(new RegExp(key + "\\s*:\\s*['\"]([^'\"]+)['\"]"));
  return m ? m[1] : undefined;
}

// tests/playwright.config.ts の真偽値の設定（自己署名の証明書を許すか等）
function fromConfigFlag(key) {
  const f = path.join(process.cwd(), 'playwright.config.ts');
  return fs.existsSync(f) && new RegExp(key + '\\s*:\\s*true').test(fs.readFileSync(f, 'utf8'));
}

async function main() {
  const cfgPath = process.argv[2];
  const usage = '使い方: node numbered_screenshot.cjs <設定.json> [--phase 前|後] [--force]';
  if (!cfgPath) { console.error(usage); process.exit(2); }
  const opt = process.argv.slice(3);
  const phase = opt.includes('--phase') ? opt[opt.indexOf('--phase') + 1] : undefined;
  if (opt.includes('--phase') && phase !== '前' && phase !== '後') { console.error(usage); process.exit(2); }
  const phaseOut = phase && `${path.basename(cfgPath).replace(/(\.hc)?\.json$/, '')}_${phase}.png`;
  if (phase === '前' && !opt.includes('--force') && fs.existsSync(path.join(path.dirname(cfgPath), phaseOut))) {
    console.error(`改修前の画像が既にある: ${phaseOut}（環境が改修前のままだと確かめてから --force を付ける）`); process.exit(2);
  }
  loadEnv();
  const cfg = JSON.parse(fs.readFileSync(cfgPath, 'utf8'));
  const base = process.env.TARGET_BASE_URL;
  if (!base) { console.error('TARGET_BASE_URL がない'); process.exit(2); }
  const { chromium, devices } = require(path.join(process.cwd(), 'node_modules', '@playwright', 'test'));
  if (cfg.device && !devices[cfg.device]) { console.error(`端末名が無い: ${cfg.device}`); process.exit(2); }
  const device = cfg.device ? { ...devices[cfg.device], deviceScaleFactor: 1 } : {};
  delete device.defaultBrowserType;
  const [w, h] = cfg.viewport || (cfg.device ? [device.viewport.width, device.viewport.height] : [1280, 900]);
  const browser = await chromium.launch();
  try {
    const ctx = await browser.newContext({ ...device, locale: cfg.locale || fromConfig('locale') || process.env.TARGET_LOCALE || 'ja-JP',
      timezoneId: cfg.timezoneId || fromConfig('timezoneId') || process.env.TARGET_TIMEZONE || 'Asia/Tokyo', viewport: { width: w, height: h },
      ignoreHTTPSErrors: fromConfigFlag('ignoreHTTPSErrors'),
      ...(cfg.storageState ? { storageState: path.resolve(cfg.storageState) } : {}) });
    const page = await ctx.newPage();
    const lg = cfg.login;
    if (lg) {
      await page.goto(new URL(expand(lg.path), base).href);
      await (lg.userSel ? page.locator(lg.userSel) : page.getByLabel(lg.user).or(page.getByPlaceholder(lg.user))).first().fill(process.env[lg.userEnv] || '');
      await (lg.passwordSel ? page.locator(lg.passwordSel) : page.getByLabel(lg.password).or(page.getByPlaceholder(lg.password))).first().fill(process.env[lg.passwordEnv] || '');
      const from = page.url();
      await (lg.submitSel ? page.locator(lg.submitSel) : page.getByRole('button', { name: lg.submit }).or(page.getByRole('link', { name: lg.submit }))).first().click();
      if (lg.wait) await page.waitForTimeout(lg.wait);
      // SPA はボタンの後に通信してから移るので、URLが変わるまで待つ（ログインしてもURLが変わらない作りなら、10秒で先へ進む）
      else await page.waitForURL(u => u.href !== from, { timeout: 10000 }).catch(() => console.log('注意: ログインの後もURLが変わらなかった（失敗か、URLの変わらない作り。画像でログイン後の画面かを確かめる）'));
      await page.waitForLoadState();
    }
    await page.goto(new URL(expand(cfg.path), base).href);
    await page.waitForLoadState('networkidle');
    for (const a of cfg.before || []) {
      if (a.goto) { await page.goto(new URL(expand(a.goto), base).href); await page.waitForLoadState('networkidle'); }
      if (a.select) await page.locator(a.select[0]).first().selectOption(expand(a.select[1]));
      if (a.check) await page.locator(a.check).first().check();
      if (a.fill) await page.locator(a.fill[0]).first().fill(expand(a.fill[1]));
      if (a.click) { await page.locator(a.click).first().click(); await page.waitForLoadState('networkidle'); }
      if (a.wait) await page.waitForTimeout(a.wait);
    }
    if (cfg.fit) {
      const extra = await page.locator(cfg.fit).first().evaluate(el => el.scrollHeight - el.clientHeight);
      if (extra > 0) { await page.setViewportSize({ width: w, height: h + extra }); await page.waitForTimeout(300); }
    }
    const missing = [];
    const boxes = [];
    for (const m of cfg.marks || []) {
      const loc = page.locator(m.sel).nth(m.nth || 0);
      if (await loc.count() === 0) { missing.push(m.no); continue; }
      let bb = await loc.boundingBox();
      if (bb && m.fit === 'text') bb = (await loc.evaluate(el => {
        const r = document.createRange(); r.selectNodeContents(el); const b = r.getBoundingClientRect();
        return b.width ? { x: b.x, y: b.y, width: b.width, height: b.height } : null;
      })) || bb;
      if (!bb) { missing.push(m.no); continue; }
      boxes.push({ no: m.no, side: m.side || 'left', ...bb });
    }
    // 番号の丸が重なる組を知らせる（どちらかの side を変えるか、fit を指定する）
    const at = b => ({ x: Math.max(0, b.side === 'right' ? b.x + b.width + 4 : b.x - 12), y: Math.max(0, b.side === 'right' ? b.y + b.height / 2 - 10 : b.y - 14) });
    const overlaps = [];
    boxes.forEach((a, i) => boxes.slice(i + 1).forEach(b => {
      const p = at(a), q = at(b);
      if (Math.abs(p.x - q.x) < 20 && Math.abs(p.y - q.y) < 20) overlaps.push(`${a.no}と${b.no}`);
    }));
    const scroll = await page.evaluate(() => ({ x: window.scrollX, y: window.scrollY }));
    await page.evaluate(({ boxes, scroll }) => {
      for (const b of boxes) {
        const x = b.x + scroll.x, y = b.y + scroll.y;
        const frame = document.createElement('div');
        frame.style.cssText = `position:absolute;left:${x - 2}px;top:${y - 2}px;width:${b.width + 4}px;height:${b.height + 4}px;` +
          'border:2px solid #d0021b;border-radius:3px;z-index:2147483646;pointer-events:none;box-sizing:border-box';
        const tag = document.createElement('div');
        tag.textContent = String(b.no);
        // 画面の左端・上端の項目の番号が切れないように、0より外には置かない
        const tx = Math.max(0, b.side === 'right' ? x + b.width + 4 : x - 12), ty = Math.max(0, b.side === 'right' ? y + b.height / 2 - 10 : y - 14);
        tag.style.cssText = `position:absolute;left:${tx}px;top:${ty}px;min-width:20px;height:20px;padding:0 4px;` +
          'border-radius:10px;background:#d0021b;color:#fff;font:bold 12px/20px sans-serif;text-align:center;' +
          'z-index:2147483647;pointer-events:none;box-sizing:border-box';
        document.body.append(frame, tag);
      }
    }, { boxes, scroll });
    const out = path.join(path.dirname(cfgPath), phaseOut || cfg.out);
    if (cfg.padding !== undefined && boxes.length) {
      const p = cfg.padding;
      const x1 = Math.max(0, Math.min(...boxes.map(b => b.x + scroll.x)) - p);
      const y1 = Math.max(0, Math.min(...boxes.map(b => b.y + scroll.y)) - p);
      const x2 = Math.max(...boxes.map(b => b.x + scroll.x + b.width + (b.side === 'right' ? 30 : 0))) + p;
      const y2 = Math.max(...boxes.map(b => b.y + scroll.y + b.height)) + p;
      await page.screenshot({ path: out, fullPage: true, clip: { x: x1, y: y1, width: x2 - x1, height: y2 - y1 } });
    } else {
      await page.screenshot({ path: out, fullPage: true });
    }
    console.log(`書いた: ${out}（印 ${boxes.length} 個）`);
    if (overlaps.length) console.log(`番号が重なる: ${overlaps.join(', ')}`);
    if (missing.length) console.log(`見つからない項目の番号: ${missing.join(', ')}（この状態の画面に出ない項目か、セレクタの誤り）`);
  } finally {
    await browser.close();
  }
}
main().catch(e => { console.error(e.message); process.exit(1); });
