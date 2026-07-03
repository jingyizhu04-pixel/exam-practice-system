#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""解析广告设计师题库 txt，生成完整 QUESTION_BANK JSON"""

import re
import json
import sys

sys.stdout.reconfigure(encoding='utf-8')

TXT_PATH = r"C:\Users\Amelian\Desktop\广告设计师题库.txt"
OUT_JSON = r"C:\Users\Amelian\CodeBuddy\20260623101704\question_bank.json"

with open(TXT_PATH, 'r', encoding='utf-8') as f:
    raw_lines = f.readlines()

# ============ 预处理：清理垃圾字符 ============
junk_chars = {'料', '资', '部', '内', '侨', '中'}
cleaned_lines = []
for line in raw_lines:
    t = line.strip()
    if not t:
        continue
    # 移除纯页码行
    if re.match(r'^-\s*\d+\s*-+\s*$', t):
        continue
    # 检查是否为纯垃圾字符行
    has_content = any(ch not in junk_chars and ch != ' ' for ch in t)
    if not has_content:
        continue
    # 清理行内垃圾字符
    for jc in junk_chars:
        t = re.sub(r'\b' + re.escape(jc) + r'\b', '', t)
    t = t.strip()
    if t:
        cleaned_lines.append(t)

# ============ 合并跨行题目 ============
merged = []
for line in cleaned_lines:
    # 判断是否是题目编号开头
    if re.match(r'^\d+[\.\．]', line):
        merged.append(line)
    elif re.match(r'^[A-E][\.\．\s]', line):
        # 选项行
        if merged:
            merged[-1] += ' ' + line
        else:
            merged.append(line)
    else:
        # 继续上一行
        if merged:
            merged[-1] += ' ' + line
        else:
            merged.append(line)

# 移除答案区域之前的标记
merged_final = []
for line in merged:
    # 跳过答案区域标记
    if re.match(r'^[一二三]、.*答案', line):
        continue
    merged_final.append(line)

# ============ 找各部分边界 ============
judgment_start = -1
single_start = -1
multiple_start = -1

for i, line in enumerate(merged_final):
    if '判断题' in line or ('判断' in line and '填入' in line):
        judgment_start = i + 1
    elif '单项选择题' in line:
        single_start = i + 1
    elif '多项选择题' in line:
        multiple_start = i + 1

print(f"判断题起始行: {judgment_start}")
print(f"单选题起始行: {single_start}")
print(f"多选题起始行: {multiple_start}")

# 判断题范围: judgment_start ~ single_start-1
# 单选题范围: single_start ~ multiple_start-1
# 多选题范围: multiple_start ~ 第一个答案标记

# 找答案起始位置
answer_start = -1
for i in range(multiple_start, len(merged_final)):
    if re.match(r'^\d+[\.\．]\s*[✓×]', merged_final[i]):
        answer_start = i
        break

print(f"答案起始行: {answer_start}")

# ============ 解析判断题 ============
judgment_questions = []
for i in range(judgment_start, single_start - 1):
    line = merged_final[i]
    m = re.match(r'^(\d+)[\.\．]\s*(.+)', line)
    if m:
        qnum = int(m.group(1))
        text = m.group(2).strip()
        # 移除结尾的 ( ) 或 （ ）
        text = re.sub(r'[\（\(]\s*[\）\)]\s*$', '', text).strip()
        # 移除末尾垃圾字符
        text = re.sub(r'[\s料资部内侨中]+$', '', text).strip()
        judgment_questions.append({'num': qnum, 'question': text})

print(f"判断题解析数量: {len(judgment_questions)}")

# ============ 解析单选题 ============
single_questions = []
for i in range(single_start, multiple_start - 1):
    line = merged_final[i]
    m = re.match(r'^(\d+)[\.\．]\s*(.+)', line)
    if m:
        qnum = int(m.group(1))
        rest = m.group(2).strip()
        # 分离题干和选项
        # 找到第一个 A． 或 A.
        opt_match = re.search(r'\s+A[\.\．\s]', rest)
        if opt_match:
            question_text = rest[:opt_match.start()].strip()
            options_text = rest[opt_match.start():].strip()
        else:
            question_text = rest
            options_text = ''
        
        # 移除题干结尾的 （ ） 或 ( )
        question_text = re.sub(r'[\（\(]\s*[\）\)]\s*$', '', question_text).strip()
        question_text = re.sub(r'[\s料资部内侨中]+$', '', question_text).strip()
        
        # 解析选项
        options = []
        opt_parts = re.split(r'(?=[A-E][\.\．])', options_text)
        for opt in opt_parts:
            opt = opt.strip()
            if re.match(r'^[A-E][\.\．]', opt):
                options.append(opt)
        
        single_questions.append({'num': qnum, 'question': question_text, 'options': options})

print(f"单选题解析数量: {len(single_questions)}")

# ============ 解析多选题 ============
multiple_questions = []
for i in range(multiple_start, answer_start):
    line = merged_final[i]
    m = re.match(r'^(\d+)[\.\．]\s*(.+)', line)
    if m:
        qnum = int(m.group(1))
        rest = m.group(2).strip()
        # 分离题干和选项
        opt_match = re.search(r'\s+A[\.\．\s]', rest)
        if opt_match:
            question_text = rest[:opt_match.start()].strip()
            options_text = rest[opt_match.start():].strip()
        else:
            question_text = rest
            options_text = ''
        
        question_text = re.sub(r'[\（\(]\s*[\）\)]\s*$', '', question_text).strip()
        question_text = re.sub(r'[\s料资部内侨中]+$', '', question_text).strip()
        
        # 解析选项
        options = []
        opt_parts = re.split(r'(?=[A-E][\.\．])', options_text)
        for opt in opt_parts:
            opt = opt.strip()
            if re.match(r'^[A-E][\.\．]', opt):
                options.append(opt)
        
        multiple_questions.append({'num': qnum, 'question': question_text, 'options': options})

print(f"多选题解析数量: {len(multiple_questions)}")

# ============ 解析答案 ============
# 判断题答案
judgment_answers_raw = merged_final[answer_start]
# 可能跨多行，收集所有判断题答案
judgment_answer_lines = []
j_answer_found = False
for i in range(answer_start, len(merged_final)):
    line = merged_final[i]
    if re.match(r'^[一二三]、.*答案', line):
        break
    if re.search(r'[✓×]', line) and not re.match(r'^[一二三]、', line):
        judgment_answer_lines.append(line)
    elif '二、' in line and '答案' in line:
        break

# 把答案行合并
judgment_answers = {}
all_judgment_text = ' '.join(judgment_answer_lines)
# 匹配 数字.✓ 或 数字.× 或 数字 ✓ 或 数字 ×
j_parts = re.findall(r'(\d+)\s*[\.\．]?\s*([✓×])', all_judgment_text)
for num_str, mark in j_parts:
    n = int(num_str)
    judgment_answers[n] = '对' if mark == '✓' else '错'

print(f"判断题答案数量: {len(judgment_answers)}")

# 单选题答案
single_answer_start = -1
for i in range(answer_start, len(merged_final)):
    if '单项选择题答案' in merged_final[i] or ('二、' in merged_final[i] and '答案' in merged_final[i]):
        single_answer_start = i
        break

# 收集所有单选题答案行
single_answer_lines = []
for i in range(single_answer_start, len(merged_final)):
    line = merged_final[i]
    if '多项' in line and '答案' in line:
        break
    if '三、' in line and '答案' in line:
        break
    single_answer_lines.append(line)

all_single_text = ' '.join(single_answer_lines)
# 清理垃圾字符
for jc in junk_chars:
    all_single_text = all_single_text.replace(jc, '')
all_single_text = re.sub(r'[一二]、\s*单项选择题答案\s*', '', all_single_text)

single_answers = {}
s_parts = re.findall(r'(\d+)\s*[\.\．]?\s*([A-E])', all_single_text)
for num_str, letter in s_parts:
    n = int(num_str)
    single_answers[n] = letter

print(f"单选题答案数量: {len(single_answers)}")

# 多选题答案
multiple_answer_start = -1
for i in range(single_answer_start, len(merged_final)):
    if '多项' in merged_final[i] and '答案' in merged_final[i]:
        multiple_answer_start = i
        break
    if '三、' in merged_final[i] and '答案' in merged_final[i]:
        multiple_answer_start = i
        break

multiple_answer_lines = []
for i in range(multiple_answer_start, len(merged_final)):
    line = merged_final[i]
    # 清理垃圾字符
    for jc in junk_chars:
        line = line.replace(jc, '')
    line = re.sub(r'[一二三]、\s*多项[选]*题答案\s*', '', line)
    multiple_answer_lines.append(line)

all_multi_text = ' '.join(multiple_answer_lines)

multiple_answers = {}
m_parts = re.findall(r'(\d+)\s*[\.\．]?\s*([A-E]+)', all_multi_text)
for num_str, letters in m_parts:
    n = int(num_str)
    multiple_answers[n] = list(letters)

print(f"多选题答案数量: {len(multiple_answers)}")

# ============ 生成 QUESTION_BANK ============
question_bank = []
qid = 1

# 判断题 -> type: judgment
for q in judgment_questions:
    ans = judgment_answers.get(q['num'], '')
    if not ans:
        continue
    question_bank.append({
        'id': qid,
        'part': 'Part3',
        'type': 'judgment',
        'question': q['question'],
        'options': [],
        'answer': ans,
        'explanation': ''
    })
    qid += 1

print(f"有效判断题: {len([x for x in question_bank if x['type'] == 'judgment'])}")

# 单选题 -> type: single
for q in single_questions:
    ans = single_answers.get(q['num'], '')
    if not ans:
        continue
    question_bank.append({
        'id': qid,
        'part': 'Part1',
        'type': 'single',
        'question': q['question'],
        'options': q['options'],
        'answer': ans,
        'explanation': ''
    })
    qid += 1

print(f"有效单选题: {len([x for x in question_bank if x['type'] == 'single'])}")

# 多选题 -> type: multiple
for q in multiple_questions:
    ans = multiple_answers.get(q['num'], [])
    if not ans:
        continue
    question_bank.append({
        'id': qid,
        'part': 'Part2',
        'type': 'multiple',
        'question': q['question'],
        'options': q['options'],
        'answer': ans,
        'explanation': ''
    })
    qid += 1

print(f"有效多选题: {len([x for x in question_bank if x['type'] == 'multiple'])}")
print(f"题库总数: {len(question_bank)}")

# 保存 JSON
with open(OUT_JSON, 'w', encoding='utf-8') as f:
    json.dump(question_bank, f, ensure_ascii=False, indent=2)

print(f"\n题库已保存到: {OUT_JSON}")
