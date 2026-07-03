#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Final parser v2 - handles compact answer format."""
import re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

RAW = r"C:\Users\Amelian\CodeBuddy\20260623101704\question_bank.txt"
OUT = r"C:\Users\Amelian\CodeBuddy\20260623101704\questions_data.js"

with open(RAW, 'r', encoding='utf-8') as f:
    lines = f.readlines()

junk = {'\u6599', '\u8d44', '\u90e8', '\u5185', '\u4fa8', '\u4e2d'}

# Phase 1: Clean
cleaned = []
for line in lines:
    t = line.strip()
    if not t: continue
    if re.match(r'^-\s*\d+\s*-+\s*$', t): continue
    has_real = any(ch not in junk and ch != ' ' for ch in t)
    if not has_real: continue
    cleaned.append(t)

# Phase 2: Merge
merged = []
current = ""
for line in cleaned:
    if re.match(r'^[一二三四五六七八九十]、', line):
        if current: merged.append(current); current = ""
        merged.append("@@SEC@@ " + line)
        continue
    if re.match(r'^\d+[.\uff0e]', line):
        if current: merged.append(current)
        current = line
    elif re.match(r'^[A-E][.\uff0e]', line):
        if current: current += " " + line
        else: current = line
    else:
        if current: current += " " + line
        else: current = line
if current: merged.append(current)

# Known boundaries
J_START, J_END = 1, 216
S_START, S_END = 217, 647
M_START, M_END = 648, 862
JA_START, JA_END = 862, 889
SA_START, SA_END = 890, 952
MA_START = 952

def extract_question(rest):
    opt_match = re.search(r'\s+A[.\uff0e]', rest)
    if opt_match:
        qtext = rest[:opt_match.start()].strip()
        opt_str = rest[opt_match.start():].strip()
    else:
        qtext = rest.strip(); opt_str = ""
    qtext = re.sub(r'\s*[\uff08\(]\s*[\uff09\)]\s*$', '', qtext).strip()
    options = []
    for opt in re.split(r'(?=[A-E][.\uff0e])', opt_str):
        opt = opt.strip()
        if re.match(r'^[A-E][.\uff0e]', opt) and len(opt) > 2:
            for jc in junk: opt = opt.replace(jc, '')
            options.append(opt.strip())
    return qtext, options

# Parse questions
judgment_qs = []
for i in range(J_START, J_END):
    l = merged[i]
    if l.startswith('@@SEC@@'): continue
    m = re.match(r'^(\d+)[.\uff0e]\s*(.+)', l)
    if m:
        num = int(m.group(1))
        rest = m.group(2)
        for jc in junk: rest = rest.replace(jc, '')
        qtext = re.sub(r'\s*[\uff08\(]\s*[\uff09\)]\s*$', '', rest).strip()
        if qtext and 1 <= num <= 215:
            judgment_qs.append({"num": num, "q": qtext})

single_qs = []
for i in range(S_START, S_END):
    l = merged[i]
    if l.startswith('@@SEC@@'): continue
    m = re.match(r'^(\d+)[.\uff0e]\s*(.+)', l)
    if m:
        num = int(m.group(1)); rest = m.group(2)
        for jc in junk: rest = rest.replace(jc, '')
        qtext, options = extract_question(rest)
        if qtext and 1 <= num <= 430:
            single_qs.append({"num": num, "q": qtext, "opts": options})

multi_qs = []
for i in range(M_START, M_END):
    l = merged[i]
    if l.startswith('@@SEC@@'): continue
    m = re.match(r'^(\d+)[.\uff0e]\s*(.+)', l)
    if m:
        num = int(m.group(1)); rest = m.group(2)
        for jc in junk: rest = rest.replace(jc, '')
        qtext, options = extract_question(rest)
        if qtext and 1 <= num <= 215:
            multi_qs.append({"num": num, "q": qtext, "opts": options})

# Parse answers - use more flexible regex (no \s* between number and mark)
CHK = '\u221a'; CRS = '\u00d7'

j_answers = {}
j_text = " ".join(merged[i] for i in range(JA_START, JA_END) if not merged[i].startswith('@@SEC@@'))
for jc in junk: j_text = j_text.replace(jc, '')
# Match: number followed by optional dot/space then check/cross
for m in re.finditer(r'(\d+)\s*[.\uff0e]?\s*([\u221a\u00d7])', j_text):
    n = int(m.group(1))
    if 1 <= n <= 215:
        j_answers[n] = "true" if m.group(2) == CHK else "false"

print(f"Judgment answers: {len(j_answers)}")

s_answers = {}
s_text = " ".join(merged[i] for i in range(SA_START, SA_END) if not merged[i].startswith('@@SEC@@'))
for jc in junk: s_text = s_text.replace(jc, '')
# Match: number followed by optional dot/space then single letter
# Need to handle compact format like "139.C140.B"
for m in re.finditer(r'(\d+)\s*[.\uff0e]?\s*([A-E])\b', s_text):
    n = int(m.group(1))
    if 1 <= n <= 430:
        s_answers[n] = m.group(2)

print(f"Single answers: {len(s_answers)}")

m_answers = {}
m_text = " ".join(merged[i] for i in range(MA_START, len(merged)) if not merged[i].startswith('@@SEC@@'))
for jc in junk: m_text = m_text.replace(jc, '')
for m in re.finditer(r'(\d+)\s*[.\uff0e]?\s*([A-E]{2,})', m_text):
    n = int(m.group(1))
    if 1 <= n <= 215:
        m_answers[n] = m.group(2)

print(f"Multiple answers: {len(m_answers)}")

# Debug: check remaining mismatches
j_missing = [n for n in range(1, 216) if n not in j_answers]
print(f"J missing ({len(j_missing)}): {j_missing[:20]}")
s_missing = [n for n in range(1, 431) if n not in s_answers]
print(f"S missing ({len(s_missing)}): {s_missing[:20]}")

# For remaining missing, try to find them in text
if j_missing:
    # Check if numbers like "1." are followed by check/cross without space
    for n in j_missing[:5]:
        # Find this number in raw text
        for line in merged[JA_START:JA_END]:
            if str(n) in line:
                print(f"  J{n} in: {line[:100]}")
                break

if s_missing:
    for n in s_missing[:5]:
        for line in merged[SA_START:SA_END]:
            if str(n) in line:
                print(f"  S{n} in: {line[:100]}")
                break

# Generate JS
def esc(s):
    return s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', ' ').replace('\r', '')

js_lines = []
js_lines.append("// Auto-generated question bank - Full question set")
js_lines.append("const QUESTION_BANK = [")

qid = 1
for q in judgment_qs:
    ans = j_answers.get(q['num'])
    if ans is None: continue
    js_lines.append(f'  {{"id":{qid},"part":"Part3","type":"judgment","question":"{esc(q["q"])}","options":[],"answer":{ans},"explanation":""}},')
    qid += 1

for q in single_qs:
    ans = s_answers.get(q['num'])
    if ans is None: continue
    opts = "[" + ",".join(f'"{esc(o)}"' for o in q['opts']) + "]"
    js_lines.append(f'  {{"id":{qid},"part":"Part1","type":"single","question":"{esc(q["q"])}","options":{opts},"answer":"{ans}","explanation":""}},')
    qid += 1

for q in multi_qs:
    ans = m_answers.get(q['num'])
    if ans is None: continue
    opts = "[" + ",".join(f'"{esc(o)}"' for o in q['opts']) + "]"
    ans_arr = "[" + ",".join(f'"{c}"' for c in ans) + "]"
    js_lines.append(f'  {{"id":{qid},"part":"Part2","type":"multiple","question":"{esc(q["q"])}","options":{opts},"answer":{ans_arr},"explanation":""}},')
    qid += 1

js_lines.append("];")

with open(OUT, 'w', encoding='utf-8') as f:
    f.write('\n'.join(js_lines))

print(f"\n=== TOTAL: {qid-1} questions ===")
print(f"Output: {OUT}")
