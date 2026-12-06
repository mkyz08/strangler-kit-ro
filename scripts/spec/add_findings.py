# 課題台帳（docs/findings_register.md）に FND-ALL-<連番> の行を追記する（オーケストレーター用）。
# 使い方: python3 -I scripts/spec/add_findings.py <rows.json> [登録日 YYYY-MM-DD（既定: 今日）]
# rows.json: [[件名,分類,発見者,単位,内容,扱い,情報,参照], ...]（件名は docs/rules/writing_style.md §1）
import sys, json, re, datetime, pathlib
p = pathlib.Path(__file__).resolve().parents[2] / 'docs' / 'findings_register.md'
day = sys.argv[2] if len(sys.argv) > 2 else datetime.date.today().isoformat()
s = p.read_text(encoding='utf-8')
n = max(int(x) for x in re.findall(r'^\| FND-ALL-(\d+)', s, re.M))
out = ''
for r in json.load(open(sys.argv[1], encoding='utf-8')):
    n += 1; title, c, who, unit, body, how, info, ref = r
    out += f"| FND-ALL-{n:02d} | {title} | {c} | {who} | {day} | {unit} | {body} | {how} | {info} | {ref} |\n"
i = s.index('\n- ID: `FND-'); s = s[:i].rstrip('\n') + '\n' + out + s[i:]
p.write_text(s, encoding='utf-8'); print('last', n)
