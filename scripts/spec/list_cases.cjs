#!/usr/bin/env node
/*
 * 値ごとに展開したテストの中身を、テストのコードから一覧にする（テスト仕様書 §3.1）。
 * 「検索条件（70件）」のように1行にまとめたケースの、値と期待結果を人が読めるようにするため。
 *
 * 使い方（プロジェクトのルートで）:
 *   node scripts/spec/list_cases.cjs <テスト本体.spec.ts>                          一覧を出す
 *   node scripts/spec/list_cases.cjs <テスト本体.spec.ts> --write <03_test_spec.md>  文書の印の間を書き換える
 *   node scripts/spec/list_cases.cjs <テスト本体.spec.ts> --check <03_test_spec.md>  文書とコードのずれを点検する
 *                                                                                （5件以上の展開が無ければ、文書に印が無くてよい）
 *   node scripts/spec/list_cases.cjs --self-test
 *   --min <件数>      一覧にする最小の件数（既定5）
 *   --labels <json>   名前と値の読み替え。既定は tests/data/<ID>/case_labels.json（あれば）
 *
 * 文書には次の印を置く:  <!-- cases:begin -->  と  <!-- cases:end -->
 * 仕様書の本文は「08#5」（ケースの番号の下2桁と、登録の順の番号）で参照する。--check は、範囲に無い番号も見つける。
 * 番号がずれないように、値はコードの表の末尾に足す。
 *
 * 仕組み: テスト本体の型を除き、import を空の代用品に替えて、テストの登録だけを動かす（ブラウザもDBも使わない）。
 * test() を for の中で呼んだときの、その回の値を記録する。
 *
 * 読み替えの形（どれも省略できる）:
 *   { "names":   { "項目名": "日本語名", "親.項目名": "置き場所で意味が違うときの日本語名" },
 *     "values":  { "項目名": { "1": "男性" } },
 *     "columns": { "24": ["種類", "番号", ""] },   値を配列で並べた表と、値が1つだけの表の見出し（ケースの下2桁ごと。空の見出しの列は出さない）
 *     "records": { "from": "customers", "hit": "hit", "base": "基本の会員" } }
 *   records は、用意したデータの組（from）と、そのうち当たるもの（hit）を、「当たる」「当たらない」の2列にする。
 *   "flatten": ["cols"] を足すと、その入れ物の中の項目を1段上げて出す。
 *
 * 読めない書き方: 取り込んだ補助関数に渡した処理の中でテストを登録しているもの。
 * 一覧から黙って落とさず、読み取れなかったケースの番号を出して止まる。
 *
 * Node.js 22.13 以上（型を除く標準の機能を使う）。
 */
const fs = require('fs');
const path = require('path');
const { stripTypeScriptTypes } = require('module');

const BEGIN = '<!-- cases:begin -->';
const END = '<!-- cases:end -->';

/** 開き括弧の位置から、対応する閉じ括弧の位置を返す（文字列・コメント・正規表現の中は数えない） */
function closing(src, open) {
  const pairs = { '(': ')', '[': ']', '{': '}' };
  const stack = [];
  for (let i = open; i < src.length; i++) {
    const c = src[i];
    if (c === "'" || c === '"') { for (i++; src[i] !== c; i++) if (src[i] === '\\') i++; continue; }
    if (c === '`') { i = template(src, i); continue; }
    if (c === '/' && src[i + 1] === '/') { i = src.indexOf('\n', i); continue; }
    if (c === '/' && src[i + 1] === '*') { i = src.indexOf('*/', i) + 1; continue; }
    if (c === '/' && /[(,=:[!&|?{;>]\s*$/.test(src.slice(Math.max(0, i - 20), i))) {
      for (i++; src[i] !== '/'; i++) { if (src[i] === '\\') i++; else if (src[i] === '[') while (src[i] !== ']') { if (src[i] === '\\') i++; i++; } }
      continue;
    }
    if (pairs[c]) stack.push(pairs[c]);
    else if (c === stack[stack.length - 1]) { stack.pop(); if (!stack.length) return i; }
  }
  throw new Error('括弧の対応が取れない');
}
function template(src, start) {
  let i = start + 1;
  for (; src[i] !== '`'; i++) {
    if (src[i] === '\\') i++;
    else if (src[i] === '$' && src[i + 1] === '{') i = closing(src, i + 1);
  }
  return i;
}
/** `for (const x of 式)` の式を __each(式) で包む */
function wrapLoops(src) {
  let out = '', at = 0;
  for (const m of src.matchAll(/\bfor \(const /g)) {
    if (m.index < at) continue;
    const open = m.index + 4;
    let i = open + 7;
    if (src[i] === '[' || src[i] === '{') i = closing(src, i) + 1; else i += src.slice(i).match(/^\w+/)[0].length;
    const of = src.slice(i).match(/^\s+of\s+/);
    if (!of) continue;
    const from = i + of[0].length, to = closing(src, open);
    // 式の中に for があっても、外側の1つだけを包む（登録には影響しない）
    out += src.slice(at, from) + '__each(' + src.slice(from, to) + ')';
    at = to;
  }
  return out + src.slice(at);
}
/** 何をしても自分を返す代用品（import した補助関数・Page Object の代わり） */
/** 繰り返しの外で書いたテスト（値が無い）の印。一覧では値の欄を空にする */
const NONE = Symbol('値なし');
let onCall = () => {};
const dummy = new Proxy(function () {}, {
  get: (_, k) => (k === Symbol.iterator ? function* () {} : k === Symbol.toPrimitive ? () => '（実行時の値）' : k === 'then' ? undefined : dummy),
  apply: (_, __, a) => { onCall(a); return dummy; }, construct: () => dummy,
});

/** テスト本体を登録だけ動かし、[{ title, item }] を返す */
function collect(source) {
  // 型を除くだけでは読めない書き方（constructor の readonly 等）は、引数の印を落としてから読む
  let src = stripTypeScriptTypes(source.replace(/([(,]\s*)(?:(?:public|private|protected|readonly)\s+)+(?=\w+\??:)/g, '$1'));
  const names = [], aliases = [];
  src = src.replace(/^import\s+([\s\S]*?)\s+from\s+['"][^'"]+['"];?/gm, (_, what) => {
    for (const m of what.replace(/[{}]/g, ',').replace(/\*\s+as\s+/g, '').split(',')) {
      const name = m.trim().replace(/^type\s+.*/, '').split(/\s+as\s+/).pop().trim();
      if (name) names.push(name);
      if (/^test\s+as\s/.test(m.trim())) aliases.push(name); // import { test as base }
    }
    return '';
  }).replace(/^import\s+['"][^'"]+['"];?/gm, '').replace(/^export /gm, '');
  const stack = [], found = [];
  const each = function* (list) { for (const x of list) { stack.push(x); try { yield x; } finally { stack.pop(); } } };
  const noop = () => {};
  const test = (title) => { found.push({ title: String(title), item: stack.length ? stack[stack.length - 1] : NONE, outer: stack.slice(0, -1) }); };
  test.describe = (...a) => { const f = a[a.length - 1]; if (typeof f === 'function') f(); };
  Object.assign(test.describe, { configure: noop, serial: test.describe, parallel: test.describe });
  for (const k of ['beforeAll', 'beforeEach', 'afterAll', 'afterEach', 'use', 'setTimeout', 'slow']) test[k] = noop;
  for (const k of ['skip', 'fixme', 'fail', 'only']) test[k] = (...a) => { if (typeof a[0] === 'string') test(...a); };
  test.extend = () => test;
  // 共通部品で作った別名のテスト関数（deviceTest 等）も、登録として数える
  const runners = names.filter((n) => /test$/i.test(n) || aliases.includes(n)), stubs = names.filter((n) => !runners.includes(n));
  // 共通部品が作って返したテスト関数（const test = withSharedRun(準備) 等）は、題を付けて呼ばれたら登録として数える
  onCall = (a) => { if (/^TC-[A-Z]+-\d+-\d+/.test(a[0]) && typeof a[a.length - 1] === 'function') test(a[0]); };
  // 取り込んだ関数そのものは数えない（処理の中で登録する部品かもしれないので、読み取れないケースとして知らせる）
  const stub = new Proxy(function () {}, { get: (_, k) => dummy[k], apply: () => dummy, construct: () => dummy });
  new Function('__each', '__dirname', '__filename', ...runners, ...stubs, `"use strict";${wrapLoops(src)}`)(each, '.', '.', ...runners.map(() => test), ...stubs.map(() => stub));
  // 題がコードにあるのに登録されなかったケース（読み取れない書き方）を、黙って落とさない
  const seen = new Set(found.map((f) => f.title.match(/^TC-[A-Z]+-\d+-\d+/)?.[0]));
  const missing = [...new Set([...src.matchAll(/\w\(\s*[`'"](TC-[A-Z]+-\d+-\d+)/g)].map((m) => m[1]))].filter((id) => !seen.has(id));
  if (missing.length) throw new Error(`読み取れなかったケース: ${missing.join('、')}`);
  return found;
}

// ---- 値を読める形にする ----

const esc = (s) => String(s).replace(/\|/g, '\\|').replace(/</g, '&lt;').replace(/\r?\n/g, '（改行）');
const code = (s) => '`' + String(s).replace(/(.)\1{19,}/gu, (m, c) => `（${c}×${[...m].length}文字）`)
  .replace(/[\x00-\x08\x0b\x0c\x0e-\x1f]/g, (c) => `（制御文字U+${c.charCodeAt(0).toString(16).toUpperCase().padStart(4, '0')}）`).replace(/\|/g, '\\|').replace(/\r/g, '（CR）').replace(/\n/g, '（LF）').replace(/`/g, 'ˋ') + '`';
/** 名前は「親.項目」で書いた読み替えを先に見る（同じ名前の項目が、置き場所で意味が違うとき） */
const last = (key) => key.split('.').pop();
const nameOf = (key, L) => L.names?.[key] ?? L.names?.[last(key)] ?? last(key);
function scalar(v, key, L) {
  if (v === null || v === undefined) return '未設定';
  if (typeof v === 'function') return '（処理）';
  if (typeof v === 'boolean') return v ? 'はい' : 'いいえ';
  const s = String(v), named = (L.values?.[key] ?? L.values?.[last(key)])?.[s];
  if (named) return named;
  if (s === '') return '空';
  if (/^[ 　\t]+$/.test(s)) return `空白だけ（${[...s].map((c) => ({ ' ': '半角', '　': '全角' })[c] ?? 'タブ').join('と')}）`;
  const chars = [...s];
  if (chars.length >= 9 && chars.every((c) => c === chars[0])) return code(`${chars[0]}×${chars.length}文字`);
  const edge = [/^[ 　]/.test(s) && `前に${s[0] === ' ' ? '半角' : '全角'}空白`, /[ 　]$/.test(s) && `後ろに${s.at(-1) === ' ' ? '半角' : '全角'}空白`].filter(Boolean);
  return code(s) + (edge.length ? `（${edge.join('、')}）` : '');
}
function text(v, key, L) {
  if (v === dummy) return '（実行時の値）';
  if (Array.isArray(v)) {
    if (!v.length) return 'なし';
    return v.map((x) => (x && typeof x === 'object' ? (v.length > 1 ? `（${text(x, key, L)}）` : text(x, key, L)) : scalar(x, key, L))).join('・');
  }
  if (v instanceof RegExp) return code(v);
  if (v && typeof v === 'object') return Object.entries(v).map(([k, x]) => [key ? `${last(key)}.${k}` : k, x]).map(([k, x]) => `${nameOf(k, L)}＝${x && typeof x === 'object' && !(x instanceof RegExp) && typeof (Array.isArray(x) ? x[0] : x) === 'object' ? `［${text(x, k, L)}］` : text(x, k, L)}`).join('、') || '指定なし';
  return scalar(v, key, L);
}
/** 関数の値は、目印 ZT と仮の番号（101〜）を渡して値にする */
function evaluate(item, L) {
  if (!item || typeof item !== 'object' || Array.isArray(item)) return item;
  const from = L.records?.from, out = {};
  const call = (f, ids) => { try { const v = f('ZT', ids); return v === undefined ? f : v; } catch { return f; } };
  let ids = {};
  if (from && from in item) {
    out[from] = typeof item[from] === 'function' ? call(item[from], {}) : item[from];
    // records.flatten に書いた入れ物（cols 等）は、中の項目を1段上げる
    out[from] = Object.fromEntries(Object.entries(out[from]).map(([k, x]) => [k, Object.fromEntries(
      Object.entries(x).flatMap(([n, v]) => (L.records.flatten?.includes(n) ? Object.entries(v) : [[n, v]])))]));
    ids = Object.fromEntries(Object.keys(out[from]).map((k, i) => [k, 101 + i]));
  }
  for (const [k, v] of Object.entries(item)) if (k !== from) out[k] = typeof v === 'function' ? call(v, ids) : v;
  return out;
}

function render(cases, L, min) {
  const groups = new Map();
  for (const c of cases) {
    const id = c.title.match(/^TC-[A-Z]+-\d+-(\d+)/);
    if (id) groups.set(id[0], [...(groups.get(id[0]) ?? []), c]);
  }
  const blocks = [], counts = {};
  for (const [id, list] of groups) {
    counts[id.slice(-2)] = list.length;
    if (list.length < min) continue;
    const no = id.match(/\d+$/)[0], R = L.records;
    const cols = L.columns?.[no];
    const items = list.map((c) => evaluate(c.item, L)).map((x) => {
      if (!cols || x === NONE) return x;
      if (!Array.isArray(x) && cols.length === 1 && (x === null || typeof x !== 'object')) x = [x]; // 値が1つだけ（役割の名前等）の表
      if (!Array.isArray(x) || x.length > cols.length) throw new Error(`${id}: columns の見出し${cols.length}個と、値の数が合わない`);
      return Object.fromEntries(x.map((v, i) => [cols[i], v]).filter(([k]) => k));
    });
    const valued = items.filter((x) => x !== NONE);
    const isObject = valued.length > 0 && valued.every((x) => x && typeof x === 'object' && !Array.isArray(x));
    const hasRecords = isObject && R && valued.every((x) => x[R.from] && x[R.hit]);
    // 題（title・label）は「確かめること」に出るので、値の列にしない
    const keys = isObject ? [...new Set(valued.flatMap((x) => Object.keys(x)))].filter((k) => !['title', 'label', 'id', 'tag'].includes(k) && !(hasRecords && [R.from, R.hit].includes(k))) : [];
    const heads = [...(isObject ? keys.map((k) => L.names?.[k] ?? k) : ['値']), ...(hasRecords ? ['当たる', '当たらない'] : [])];
    const record = (x, k) => {
      const entries = Object.entries(x[R.from][k]);
      return entries.length ? text(x[R.from][k], R.from, L) : `${R.base ?? '指定なし'}（${k}）`;
    };
    const rows = list.map((c, i) => {
      const x = items[i];
      if (x === NONE) return `| ${no}#${i + 1} | ${esc(c.title.slice(id.length).trim()).replace(/。(?=.)/gu, '。<br>')} | ${heads.map(() => '').join(' | ')} |`;
      const cells = isObject ? keys.map((k) => (k in x ? cell(x[k], k, L) : '')) : [cell(x, '', L)];
      if (hasRecords) {
        const all = Object.keys(x[R.from]);
        for (const k of x[R.hit]) if (!all.includes(k)) throw new Error(`${c.title}: 当たるはずの「${k}」がデータに無い`);
        const some = (ks) => ks.map((k) => record(x, k)).join('<br>') || 'なし';
        cells.push(some(x[R.hit]), some(all.filter((k) => !x[R.hit].includes(k))));
      }
      return `| ${no}#${i + 1} | ${esc(c.title.slice(id.length).trim()).replace(/。(?=.)/gu, '。<br>')} | ${cells.join(' | ')} |`;
    });
    blocks.push(`<details>\n<summary>${id}（${list.length}件）</summary>\n\n| No | 確かめること | ${heads.join(' | ')} |\n|${'---|'.repeat(heads.length + 2)}\n${rows.join('\n')}\n\n</details>`);
  }
  return { body: blocks.join('\n\n'), counts };
}
/** 文言の一覧のように、文字だけの配列は1行ずつ出す */
function cell(v, k, L) {
  if (Array.isArray(v) && v.length && v.every((x) => typeof x === 'string') && !L.values?.[k]) return v.map((x) => (x.length > 8 ? esc(x) : scalar(x, k, L))).join('<br>');
  // ［表示の行, 文言］の組は「行: 文言」にする
  if (Array.isArray(v) && v.length && v.every((x) => Array.isArray(x) && x.length === 2 && x.every((y) => typeof y === 'string'))) return v.map((x) => `${esc(x[0])}: ${esc(x[1])}`).join('<br>');
  return typeof v === 'object' || typeof v === 'function' ? text(v, k, L) : scalar(v, k, L);
}

function between(doc) {
  const a = doc.indexOf(BEGIN), b = doc.indexOf(END);
  if (a < 0 || b < a) throw new Error(`文書に印 ${BEGIN} と ${END} が無い`);
  return [a + BEGIN.length, b];
}
/** 文書のずれと、範囲に無い参照を返す */
// 台帳IDの後ろに足した件名（annotate_names.py）は、一覧のずれに数えない
const dropTitles = (s) => s.replace(/(FND-[A-Z]+(?:-\d{3})?-\d+)（(?:[^（）]|（[^（）]*）)*）/g, '$1');

function check(doc, body, counts, min = 5) {
  const problems = [], many = Object.keys(counts).filter((k) => counts[k] >= min);
  // 5件以上に展開したケースが無い文書は、§3.1が「なし」で印も無くてよい
  const none = !doc.includes(BEGIN) && !doc.includes(END);
  const [a, b] = none ? [doc.length, doc.length] : between(doc);
  if (none) { if (many.length) problems.push(`一覧の印が無い（${min}件以上に展開したケース: ${many.join('、')}）`); }
  else if (dropTitles(doc.slice(a, b).trim()) !== dropTitles(body.trim())) problems.push('一覧がテストのコードと違う（--write で書き直し、本文の参照も見直す）');
  const prose = doc.slice(0, a) + doc.slice(b);
  for (const m of prose.matchAll(/(?<![\w#-])(\d{2})#(\d+)(?:〜(?:\d{2})?#(\d+))?/g)) {
    // 「SCR-045の31#2」「SCR-045（会員登録）の31#2」は、ほかの単位の参照なので調べない
    if (/(?:SCR|BAT|RPT|IF)-\d{3}(?:（[^（）]*）)?の$/.test(prose.slice(0, m.index))) continue;
    const max = counts[m[1]];
    if (!max || Number(m[2]) < 1 || Number(m[3] ?? m[2]) > max) problems.push(`参照「${m[0]}」に当たるテストが無い（${m[1]}は${max ?? 0}件）`);
  }
  return problems;
}

function selfTest() {
  const spec = `import { test as base, expect } from '../lib/test';
const test = base.extend<{ x: void }>({});
import { helper, deviceTest, type T } from '../lib/helper';
type Row = { title: string; input: string };
class Kit { constructor(readonly a: string, private b: number) {} }
const CASES: Row[] = [{ title: '上限', input: 'あ'.repeat(51) }, { title: '空(', input: '' }];
const SEARCH = [{ title: '1つ', people: (m: string) => ({ a: { sex: 1, item: [{ name: m }] }, b: {} }), hit: ['a'] }, { title: '無し', people: () => ({ a: {} }), hit: [] }];
const PAIRS = [{ title: '組', cols: 'a'.repeat(30) + '@x\u0001', errors: [['行', '文言']] }];
const FLAT = [{ title: '入れ物', people: () => ({ a: { box: { sex: 1 } } }), hit: ['a'] }];
test.describe('SCR-001 x', { tag: '@SCR-001' }, () => {
  test.beforeAll(async () => { await helper.run(); });
  for (const c of CASES) {
    test(\`TC-SCR-001-01 \${c.title}\`, async () => { for (const x of [1]) expect(x).toBe(1); });
  }
  for (const c of SEARCH) test(\`TC-SCR-001-02 \${c.title}\`, async () => {});
  for (const c of PAIRS) test(\`TC-SCR-001-05 \${c.title}\`, async () => {});
  for (const c of FLAT) test(\`TC-SCR-001-06 \${c.title}\`, async () => {});
  for (const [i, v] of [[1, 'a|b'], [2, ' ']] as const) { test(\`TC-SCR-001-03 値\${i}\`, async () => {}); }
  deviceTest('TC-SCR-001-04 1件だけ', async () => {});
});`;
  const L = { names: { input: '入力', name: '氏名', 'item.name': '品名' }, values: { sex: { 1: '男性' } }, records: { from: 'people', hit: 'hit', base: '基本の人', flatten: ['box'] } };
  const { body, counts } = render(collect(spec), L, 2);
  const single = render(collect(spec), L, 1).body;
  const doc = `本文 01#2 と 02#1〜#2\n${BEGIN}\n${body}\n${END}\n`;
  const ok = [
    ['件数を数える', JSON.stringify(counts) === '{"01":2,"02":2,"05":1,"06":1,"03":2,"04":1}'],
    ['長い繰り返しを文字数で出す', body.includes('| 01#1 | 上限 | `あ×51文字` |')],
    ['空を「空」と出す', body.includes('| 01#2 | 空( | 空 |')],
    ['当たる・当たらないに分ける', body.includes('| 02#1 | 1つ | sex＝男性、item＝［品名＝`ZT`］ | 基本の人（b） |')],
    ['区切りの文字を逃がす', body.includes('a\\|b')],
    ['文字の中の長い繰り返しと制御文字を読める形にする', single.includes('`（a×30文字）@x（制御文字U+0001）`')],
    ['行と文言の組を1行ずつ出す', single.includes('| 行: 文言 |')],
    ['入れ物の中の項目を1段上げる', single.includes('| 06#1 | 入れ物 | sex＝男性 | なし |')],
    ['少ないケースは出さない', !body.includes('04#1')],
    ['ずれが無ければ問題なし', check(doc, body, counts).length === 0],
    ['台帳IDの後ろの件名は、ずれに数えない', check(doc.replace('上限', '上限 FND-SCR-001-01（件名（補足））'), body.replace('上限', '上限 FND-SCR-001-01'), counts).length === 0],
    ['台帳IDの違いは、ずれに数える', check(doc.replace('上限', '上限 FND-SCR-001-02（件名）'), body.replace('上限', '上限 FND-SCR-001-01'), counts).length === 1],
    ['一覧のずれを見つける', check(doc.replace('上限', '下限'), body, counts).length === 1],
    ['範囲外の参照を見つける', check(doc.replace('01#2 と', '01#3 と'), body, counts).length === 1],
    ['ほかの単位の参照は調べない', check(doc.replace('01#2 と', 'SCR-045（会員登録）の31#2 と'), body, counts).length === 0],
    ['印が無くても、展開したケースが無ければ問題なし', check('本文 04#1', body, counts, 3).length === 0],
    ['印が無く、展開したケースがあれば知らせる', check('本文', body, counts, 2).length === 1],
    ['範囲の終わりの超過を見つける', check(doc.replace('〜#2', '〜#9'), body, counts).length === 1],
  ];
  const made = collect("import { share } from './y';\nconst made = share(async () => {});\nconst test = (t: string, f: () => void) => made(t, { tag: [] }, () => f());\nfor (const x of [1, 2]) test(`TC-SCR-001-08 ${x}`, () => {});");
  ok.push(['部品が返したテスト関数も数える', made.length === 2 && made[1].item === 2]);
  const named = render(collect(spec), { columns: { '03': ['', '記号'] } }, 2).body;
  ok.push(['配列の値に見出しを付け、空の見出しの列は出さない', named.includes('| No | 確かめること | 記号 |') && named.includes('| 03#1 | 値1 | `a\\|b` |')]);
  const mixed = "import { test } from './x';\nfor (const r of [['a', 1]]) test(`TC-SCR-001-07 ${r[0]}`, () => {});\ntest('TC-SCR-001-07 外', () => {});";
  ok.push(['繰り返しの外のテストは、値の欄を空にする', render(collect(mixed), { columns: { '07': ['名前', '数'] } }, 2).body.includes('| 07#2 | 外 |  |  |')]);
  const oneValue = "import { test } from './x';\nfor (const r of ['A', 'B']) test(`TC-SCR-001-08 ${r}`, () => {});";
  ok.push(['値が1つだけの表にも見出しを付ける', render(collect(oneValue), { columns: { '08': ['役割'] } }, 2).body.includes('| No | 確かめること | 役割 |')]);
  let missed = '';
  try { collect("import { it } from './x';\nit('TC-SCR-001-09 別の関数', () => {});"); } catch (e) { missed = e.message; }
  ok.push(['読み取れないケースを知らせる', missed.includes('TC-SCR-001-09')]);
  for (const [name, pass] of ok) console.log(`${pass ? 'OK' : 'NG'} ${name}`);
  if (ok.some(([, p]) => !p)) { console.log(body); process.exit(1); }
}

function main(argv) {
  if (argv.includes('--self-test')) return selfTest();
  const opt = (k) => { const i = argv.indexOf(k); return i < 0 ? undefined : argv.splice(i, 2)[1]; };
  const min = Number(opt('--min') ?? 5), write = opt('--write'), checked = opt('--check'), labels = opt('--labels');
  const [spec] = argv;
  if (!spec) { console.error('使い方: list_cases.cjs <テスト本体.spec.ts> [--write|--check <03_test_spec.md>] [--min 件数] [--labels json]（詳しくはファイルの先頭）'); process.exit(2); }
  const id = path.basename(spec).match(/^[A-Z]+-\d+/)?.[0];
  const near = path.resolve(path.dirname(spec), '../../data', id ?? '', 'case_labels.json');
  const file = labels ?? (fs.existsSync(near) ? near : undefined);
  const { body, counts } = render(collect(fs.readFileSync(spec, 'utf8')), file ? JSON.parse(fs.readFileSync(file, 'utf8')) : {}, min);
  const total = Object.values(counts).reduce((a, b) => a + b, 0);
  if (write) {
    const doc = fs.readFileSync(write, 'utf8'), [a, b] = between(doc);
    fs.writeFileSync(write, `${doc.slice(0, a)}\n${body}\n${doc.slice(b)}`);
  }
  if (write || checked) {
    const problems = check(fs.readFileSync(write ?? checked, 'utf8'), body, counts, min);
    for (const p of problems) console.log(`問題: ${p}`);
    console.log(`テスト ${total}件、問題 ${problems.length}件`);
    process.exit(problems.length ? 1 : 0);
  }
  console.log(body);
  console.error(`テスト ${total}件（${Object.keys(counts).length}ケース）`);
}
main(process.argv.slice(2));
