#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Parse question bank TXT and generate JS data file."""
import re, json, sys, os

RAW = r"C:\Users\Amelian\CodeBuddy\20260623101704\question_bank.txt"
OUT = r"C:\Users\Amelian\CodeBuddy\20260623101704\questions_data.js"

with open(RAW, 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Junk single-char lines
junk = {'\u6599', '\u8d44', '\u90e8', '\u5185', '\u4fa8', '\u4e2d'}

# Phase 1: Clean and merge lines
cleaned = []
for line in lines:
    t = line.strip()
    if not t:
        continue
    if re.match(r'^-\s*\d+\s*-+\s*$', t):
        continue
    # Check if only junk chars
    has_real = any(ch not in junk and ch != ' ' for ch in t)
    if not has_real:
        continue
    cleaned.append(t)

# Merge multi-line questions
merged = []
current = ""
for line in cleaned:
    # Section headers
    if re.match(r'^[一二三四五六七八九十]、', line):
        if current:
            merged.append(current)
            current = ""
        merged.append("@@SECTION@@ " + line)
        continue
    
    # Numbered items
    if re.match(r'^\d+[.\uff0e]', line):
        if current:
            merged.append(current)
        current = line
    # Option lines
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

# Phase 2: Detect state and extract
state = "none"
judgment_qs = []
single_qs = []
multi_qs = []
j_answers = {}
s_answers = {}
m_answers = {}

CHK = '\u221a'
CRS = '\u00d7'

for line in merged:
    if line.startswith('@@SECTION@@'):
        h = line[11:].strip()
        if '\u5224\u65ad' in h:  # pan4 duan4
            state = "judgment"
        elif '\u5355\u9879' in h:  # dan1 xiang4
            state = "single"
        elif '\u591a\u9879' in h:  # duo1 xiang4
            state = "multiple"
        elif '\u7b54\u6848' in h:  # da2 an4
            state = "answer"
        continue
    
    m = re.match(r'^(\d+)[.\uff0e]\s*(.+)', line)
    if not m:
        continue
    
    num = int(m.group(1))
    rest = m.group(2)
    
    # Clean junk chars from rest
    for jc in junk:
        rest = rest.replace(jc, '')
    rest = rest.strip()
    
    if state == "judgment" and 1 <= num <= 215:
        qtext = re.sub(r'\s*[\uff08\(]\s*[\uff09\)]\s*$', '', rest).strip()
        if qtext:
            judgment_qs.append({"num": num, "q": qtext})
    
    elif state == "single" and 1 <= num <= 430:
        # Split question from options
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
        
        if qtext:
            single_qs.append({"num": num, "q": qtext, "opts": options})
    
    elif state == "multiple" and 1 <= num <= 215:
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
        
        if qtext:
            multi_qs.append({"num": num, "q": qtext, "opts": options})
    
    elif state == "answer":
        # Judgment answers
        for m2 in re.finditer(r'(\d+)\s*[.\uff0e]?\s*([\u221a\u00d7])', rest):
            n = int(m2.group(1))
            mark = m2.group(2)
            j_answers[n] = "true" if mark == CHK else "false"
        
        # Multiple choice answers (2+ letters)
        for m2 in re.finditer(r'(\d+)\s*[.\uff0e]?\s*([A-E]{2,})', rest):
            n = int(m2.group(1))
            letters = m2.group(2)
            if n <= 215:
                m_answers[n] = letters
        
        # Single choice answers
        for m2 in re.finditer(r'(\d+)\s*[.\uff0e]?\s*([A-E])\b', rest):
            n = int(m2.group(1))
            letter = m2.group(2)
            if n <= 430:
                s_answers[n] = letter

print(f"Judgment: parsed={len(judgment_qs)}, answers={len(j_answers)}")
print(f"Single: parsed={len(single_qs)}, answers={len(s_answers)}")
print(f"Multiple: parsed={len(multi_qs)}, answers={len(m_answers)}")

# Phase 3: Generate JS output
js_lines = []
js_lines.append("// Auto-generated question bank - full question set")
js_lines.append("const QUESTION_BANK = [")

qid = 1

def esc(s):
    return s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', ' ').replace('\r', '')

# Judgment
for q in judgment_qs:
    ans = j_answers.get(q['num'])
    if ans is None:
        continue
    eq = esc(q['q'])
    js_lines.append(f'  {{"id":{qid},"part":"Part3","type":"judgment","question":"{eq}","options":[],"answer":{ans},"explanation":""}},')
    qid += 1

# Single
for q in single_qs:
    ans = s_answers.get(q['num'])
    if ans is None:
        continue
    eq = esc(q['q'])
    opts = "[" + ",".join(f'"{esc(o)}"' for o in q['opts']) + "]"
    js_lines.append(f'  {{"id":{qid},"part":"Part1","type":"single","question":"{eq}","options":{opts},"answer":"{ans}","explanation":""}},')
    qid += 1

# Multiple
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
print(f"\nTotal questions generated: {total}")
print(f"Output: {OUT}")
