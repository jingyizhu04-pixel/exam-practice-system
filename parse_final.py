#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Final parser - uses known line boundaries from debug output."""
import re

RAW = r"C:\Users\Amelian\CodeBuddy\20260623101704\question_bank.txt"
OUT = r"C:\Users\Amelian\CodeBuddy\20260623101704\questions_data.js"

with open(RAW, 'r', encoding='utf-8') as f:
    lines = f.readlines()

junk = {'\u6599', '\u8d44', '\u90e8', '\u5185', '\u4fa8', '\u4e2d'}

# Phase 1: Clean lines
cleaned = []
for line in lines:
    t = line.strip()
    if not t:
        continue
    if re.match(r'^-\s*\d+\s*-+\s*$', t):
        continue
    has_real = any(ch not in junk and ch != ' ' for ch in t)
    if not has_real:
        continue
    cleaned.append(t)

# Phase 2: Merge multi-line questions
merged = []
current = ""
for line in cleaned:
    # Skip section headers (一、二、三、 etc)
    if re.match(r'^[一二三四五六七八九十]、', line):
        if current:
            merged.append(current)
            current = ""
        merged.append("@@SEC@@ " + line)
        continue
    
    # Numbered items
    if re.match(r'^\d+[.\uff0e]', line):
        if current:
            merged.append(current)
        current = line
    elif re.match(r'^[A-E][.\uff0e]', line):
        if current:
            current += " " + line
        else:
            current = line
    else:
        if current:
            current += " " + line
        else:
            current = line
if current:
    merged.append(current)

print(f"Total merged: {len(merged)}")

# Now find exact boundaries
J_START = 1       # Line 1 is first judgment question
J_END = 216       # Line 216 is section header for single choice
S_START = 217     # Line 217 is first single choice question
S_END = 647       # Line 647 is where multiple choice starts (check actual)
M_START = 648     # First multiple choice question
M_END = 862       # End of multiple choice

# Verify boundaries
print(f"J_END line: {merged[J_END][:80]}")
print(f"S_START line: {merged[S_START][:80]}")
print(f"S_END line: {merged[S_END-1][:80]}")
print(f"M_START line: {merged[M_START][:80]}")
print(f"M_END line: {merged[M_END-1][:80]}")

# Find answer sections
JA_START = -1
SA_START = -1
MA_START = -1

for i in range(len(merged)):
    l = merged[i]
    if l.startswith('@@SEC@@'):
        h = l[7:].strip()
        if '\u7b54\u6848' in h:
            if '\u5355\u9879' in h or ('\u4e8c' in h and '\u9009' in h):
                SA_START = i + 1
            elif '\u591a\u9879' in h or ('\u4e09' in h and '\u9009' in h):
                MA_START = i + 1
            elif '\u4e00' in h or '\u5224\u65ad' in h:
                JA_START = i + 1

# If JA_START not found, find first line with check/cross marks
if JA_START < 0:
    for i in range(M_END, len(merged)):
        if not merged[i].startswith('@@SEC@@') and ('\u221a' in merged[i] or '\u00d7' in merged[i]):
            JA_START = i
            break

# Find JA_END (first section header or single answer section)
JA_END = len(merged)
for i in range(JA_START + 1, len(merged)):
    if merged[i].startswith('@@SEC@@'):
        JA_END = i
        break

print(f"\nJA_START={JA_START}, JA_END={JA_END}")
print(f"SA_START={SA_START}, MA_START={MA_START}")

# ========== Parse questions ==========
def extract_question(rest):
    """Extract question text from rest, splitting options"""
    opt_match = re.search(r'\s+A[.\uff0e]', rest)
    if opt_match:
        qtext = rest[:opt_match.start()].strip()
        opt_str = rest[opt_match.start():].strip()
    else:
        qtext = rest.strip()
        opt_str = ""
    qtext = re.sub(r'\s*[\uff08\(]\s*[\uff09\)]\s*$', '', qtext).strip()
    
    options = []
    for opt in re.split(r'(?=[A-E][.\uff0e])', opt_str):
        opt = opt.strip()
        if re.match(r'^[A-E][.\uff0e]', opt) and len(opt) > 2:
            for jc in junk:
                opt = opt.replace(jc, '')
            options.append(opt.strip())
    return qtext, options

judgment_qs = []
for i in range(J_START, J_END):
    l = merged[i]
    if l.startswith('@@SEC@@'):
        continue
    m = re.match(r'^(\d+)[.\uff0e]\s*(.+)', l)
    if m:
        num = int(m.group(1))
        rest = m.group(2)
        for jc in junk:
            rest = rest.replace(jc, '')
        qtext = re.sub(r'\s*[\uff08\(]\s*[\uff09\)]\s*$', '', rest).strip()
        if qtext and 1 <= num <= 215:
            judgment_qs.append({"num": num, "q": qtext})

print(f"Judgment Q parsed: {len(judgment_qs)}")

single_qs = []
for i in range(S_START, S_END):
    l = merged[i]
    if l.startswith('@@SEC@@'):
        continue
    m = re.match(r'^(\d+)[.\uff0e]\s*(.+)', l)
    if m:
        num = int(m.group(1))
        rest = m.group(2)
        for jc in junk:
            rest = rest.replace(jc, '')
        qtext, options = extract_question(rest)
        if qtext and 1 <= num <= 430:
            single_qs.append({"num": num, "q": qtext, "opts": options})

print(f"Single Q parsed: {len(single_qs)}")

multi_qs = []
for i in range(M_START, M_END):
    l = merged[i]
    if l.startswith('@@SEC@@'):
        continue
    m = re.match(r'^(\d+)[.\uff0e]\s*(.+)', l)
    if m:
        num = int(m.group(1))
        rest = m.group(2)
        for jc in junk:
            rest = rest.replace(jc, '')
        qtext, options = extract_question(rest)
        if qtext and 1 <= num <= 215:
            multi_qs.append({"num": num, "q": qtext, "opts": options})

print(f"Multiple Q parsed: {len(multi_qs)}")

# ========== Parse answers ==========
CHK = '\u221a'
CRS = '\u00d7'

j_answers = {}
for i in range(JA_START, JA_END):
    l = merged[i]
    if l.startswith('@@SEC@@'):
        continue
    for jc in junk:
        l = l.replace(jc, '')
    for m in re.finditer(r'(\d+)\s*[.\uff0e]?\s*([\u221a\u00d7])', l):
        n = int(m.group(1))
        mark = m.group(2)
        j_answers[n] = "true" if mark == CHK else "false"

print(f"Judgment answers: {len(j_answers)}")

s_answers = {}
m_answers = {}

# Find SA_END and MA_END
SA_END = MA_START - 1 if MA_START > 0 else len(merged)
MA_END_TOTAL = len(merged)

# Parse single answers
for i in range(SA_START, SA_END):
    l = merged[i]
    if l.startswith('@@SEC@@'):
        continue
    for jc in junk:
        l = l.replace(jc, '')
    for m in re.finditer(r'(\d+)\s*[.\uff0e]?\s*([A-E])\b', l):
        n = int(m.group(1))
        letter = m.group(2)
        if n <= 430:
            s_answers[n] = letter

print(f"Single answers: {len(s_answers)}")

# Parse multi answers
for i in range(MA_START, MA_END_TOTAL):
    l = merged[i]
    if l.startswith('@@SEC@@'):
        continue
    for jc in junk:
        l = l.replace(jc, '')
    for m in re.finditer(r'(\d+)\s*[.\uff0e]?\s*([A-E]{2,})', l):
        n = int(m.group(1))
        letters = m.group(2)
        if n <= 215:
            m_answers[n] = letters

print(f"Multiple answers: {len(m_answers)}")

# ========== Generate JS ==========
def esc(s):
    return s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', ' ').replace('\r', '')

js_lines = []
js_lines.append("// Auto-generated question bank - Full question set")
js_lines.append("// Total: judgment=215, single=430, multiple=215")
js_lines.append("const QUESTION_BANK = [")

qid = 1

for q in judgment_qs:
    ans = j_answers.get(q['num'])
    if ans is None:
        continue
    eq = esc(q['q'])
    js_lines.append(f'  {{"id":{qid},"part":"Part3","type":"judgment","question":"{eq}","options":[],"answer":{ans},"explanation":""}},')
    qid += 1

for q in single_qs:
    ans = s_answers.get(q['num'])
    if ans is None:
        continue
    eq = esc(q['q'])
    opts = "[" + ",".join(f'"{esc(o)}"' for o in q['opts']) + "]"
    js_lines.append(f'  {{"id":{qid},"part":"Part1","type":"single","question":"{eq}","options":{opts},"answer":"{ans}","explanation":""}},')
    qid += 1

for q in multi_qs:
    ans = m_answers.get(q['num'])
    if ans is None:
        continue
    eq = esc(q['q'])
    opts = "[" + ",".join(f'"{esc(o)}"' for o in q['opts']) + "]"
    ans_arr = "[" + ",".join(f'"{c}"' for c in ans) + "]"
    js_lines.append(f'  {{"id":{qid},"part":"Part2","type":"multiple","question":"{eq}","options":{opts},"answer":{ans_arr},"explanation":""}},')
    qid += 1

js_lines.append("];")

with open(OUT, 'w', encoding='utf-8') as f:
    f.write('\n'.join(js_lines))

total = qid - 1
print(f"\n=== TOTAL: {total} questions ===")
print(f"Judgment: {len([q for q in judgment_qs if q['num'] in j_answers])}")
print(f"Single: {len([q for q in single_qs if q['num'] in s_answers])}")
print(f"Multiple: {len([q for q in multi_qs if q['num'] in m_answers])}")
