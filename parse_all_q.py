#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Parse all questions from the clean text file."""

import re, json, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

with open('question_bank_full.txt', 'r', encoding='utf-8') as f:
    text = f.read()

# Split into sections
# Find section boundaries
lines = text.split('\n')

# Find all numbered question blocks
# Pattern for judgment questions: number followed by chinese period and question text
# Pattern for single choice: number followed by chinese period and question text + options A.B.C.D.
# Pattern for multi choice: same but with A.B.C.D.E. options

# First, extract answer sections
answer_section_match = re.search(r'参考答案', text)
if answer_section_match:
    answer_text = text[answer_section_match.end():]
else:
    answer_text = ""

# Parse answer text
# Judgment answers: format like "1.✓ 2.× 3.✓ ..."
# Single choice answers: format like "1.C 2.B 3.B ..."
# Multi choice answers: format like "1.ABCE 2.ABCD ..."

answer_lines = answer_text.strip().split('\n')
judgment_answers = {}
single_answers = {}
multi_answers = {}

current_section = None
for line in answer_lines:
    line = line.strip()
    if not line:
        continue
    
    if '判断题' in line:
        current_section = 'judgment'
        continue
    elif '单项选择题' in line:
        current_section = 'single'
        continue
    elif '多选题' in line:
        current_section = 'multi'
        continue
    
    if current_section == 'judgment':
        # Match patterns like "1.✓" or "1.×" or "1．✓" or "1．×"
        # Also handle "7.×8.✓" (no space between)
        matches = re.findall(r'(\d+)\s*[.\u3001\uff0e]?\s*([\u2713\u2714\u00d7\u221a\u2717])', line)
        for num, mark in matches:
            judgment_answers[int(num)] = mark in ('✓', '✔', '√', '\u2713', '\u2714', '\u221a')
    
    elif current_section == 'single':
        # Match patterns like "1.C" or "1．C"
        matches = re.findall(r'(\d+)\s*[.\u3001\uff0e]?\s*([A-Ea-e])', line)
        for num, letter in matches:
            single_answers[int(num)] = letter.upper()
    
    elif current_section == 'multi':
        # Match patterns like "1.ABCE" or "1．ABCE"
        matches = re.findall(r'(\d+)\s*[.\u3001\uff0e]?\s*([A-Ea-e]+)', line)
        for num, letters in matches:
            multi_answers[int(num)] = letters.upper()

print(f"Judgment answers: {len(judgment_answers)}")
print(f"Single answers: {len(single_answers)}")
print(f"Multi answers: {len(multi_answers)}")

# Now parse the questions from the main text (before 参考答案)
main_text = text[:answer_section_match.start()] if answer_section_match else text

# Clean up section headers and garbage characters
# Remove page numbers like "-1-", "-2-", etc.
main_text = re.sub(r'-\d+\s*-', '', main_text)
# Remove garbage chars between sections
main_text = re.sub(r'[料资部内侨中]', '', main_text)

# Find question blocks
# Split by "number．" or "number." at start of line or after newline
# But first, find section boundaries in main_text

# Find section headers
sec1 = re.search(r'一、\s*判断题', main_text)
sec2 = re.search(r'二、\s*单项选择题', main_text)
sec3 = re.search(r'三、\s*多[项选]选择题', main_text)

print(f"\nSection boundaries:")
print(f"  Judgment start: {sec1.end() if sec1 else 'NOT FOUND'}")
print(f"  Single start: {sec2.end() if sec2 else 'NOT FOUND'}")
print(f"  Multi start: {sec3.end() if sec3 else 'NOT FOUND'}")

if not sec1 or not sec2 or not sec3:
    print("ERROR: Could not find all section headers!")
    sys.exit(1)

judgment_text = main_text[sec1.end():sec2.start()]
single_text = main_text[sec2.end():sec3.start()]

# Multi text: from section header to answer section
ans_pos = main_text.find('参考答案')
if ans_pos > 0:
    multi_text = main_text[sec3.start():ans_pos]
else:
    multi_text = main_text[sec3.start():]

# Remove "三、多项选择题" header from multi_text
multi_text = re.sub(r'^.*三、\s*多[项选]选择题[^1]*', '', multi_text)

def parse_judgment_questions(text_block):
    """Parse judgment (true/false) questions."""
    questions = []
    # Split by number followed by ． or .
    # Pattern: "1．question text（ ）"
    parts = re.split(r'(?:^|\n)\s*(\d+)\s*[．.]', text_block)
    # parts[0] is empty/before first number, then alternating: number, text
    
    i = 1
    while i < len(parts):
        num = int(parts[i])
        qtext = parts[i+1] if i+1 < len(parts) else ""
        i += 2
        
        # Clean up question text
        qtext = re.sub(r'[\r\n]+', '', qtext).strip()
        qtext = re.sub(r'（\s*）\s*$', '', qtext)
        qtext = qtext.strip()
        
        if not qtext or len(qtext) < 5:
            continue
        
        answer = judgment_answers.get(num, None)
        questions.append({
            'id': f'J{num}',
            'type': 'judgment',
            'question': qtext,
            'answer': answer
        })
    
    return questions

def parse_single_questions(text_block):
    """Parse single choice questions."""
    questions = []
    # Split by number followed by ． or .
    parts = re.split(r'(?:^|\n)\s*(\d+)\s*[．.]', text_block)
    
    i = 1
    while i < len(parts):
        num = int(parts[i])
        qtext = parts[i+1] if i+1 < len(parts) else ""
        i += 2
        
        # Separate question stem from options
        # Options are like "A．xxx B．xxx C．xxx D．xxx"
        # First find the stem (everything before the first option letter)
        opt_match = re.search(r'[A-Ea-e][．.\s]', qtext)
        if not opt_match:
            continue
        
        stem = qtext[:opt_match.start()].strip()
        opt_text = qtext[opt_match.start():]
        
        # Extract options
        options = re.findall(r'([A-Ea-e])[．.\s]\s*(.+?)(?=[A-Ea-e][．.\s]|$)', opt_text, re.DOTALL)
        opt_dict = {}
        for letter, opt in options:
            opt_dict[letter.upper()] = opt.strip()
        
        if not stem or len(opt_dict) < 3:
            continue
        
        answer = single_answers.get(num, '')
        
        questions.append({
            'id': f'S{num}',
            'type': 'single',
            'question': stem,
            'options': opt_dict,
            'answer': answer
        })
    
    return questions

def parse_multi_questions(text_block):
    """Parse multi choice questions."""
    questions = []
    parts = re.split(r'(?:^|\n)\s*(\d+)\s*[．.]', text_block)
    
    i = 1
    while i < len(parts):
        num = int(parts[i])
        qtext = parts[i+1] if i+1 < len(parts) else ""
        i += 2
        
        opt_match = re.search(r'[A-Ea-e][．.\s]', qtext)
        if not opt_match:
            continue
        
        stem = qtext[:opt_match.start()].strip()
        opt_text = qtext[opt_match.start():]
        
        options = re.findall(r'([A-Ea-e])[．.\s]\s*(.+?)(?=[A-Ea-e][．.\s]|$)', opt_text, re.DOTALL)
        opt_dict = {}
        for letter, opt in options:
            opt_dict[letter.upper()] = opt.strip()
        
        if not stem or len(opt_dict) < 4:
            continue
        
        answer = multi_answers.get(num, '')
        
        questions.append({
            'id': f'M{num}',
            'type': 'multi',
            'question': stem,
            'options': opt_dict,
            'answer': answer
        })
    
    return questions

print("\nParsing judgment questions...")
judgment_qs = parse_judgment_questions(judgment_text)
print(f"  Found: {len(judgment_qs)}")

print("Parsing single choice questions...")
single_qs = parse_single_questions(single_text)
print(f"  Found: {len(single_qs)}")

print("Parsing multi choice questions...")
multi_qs = parse_multi_questions(multi_text)
print(f"  Found: {len(multi_qs)}")

# Print stats
j_with_ans = sum(1 for q in judgment_qs if q['answer'] is not None)
s_with_ans = sum(1 for q in single_qs if q['answer'])
m_with_ans = sum(1 for q in multi_qs if q['answer'])

print(f"\n=== FINAL STATS ===")
print(f"Judgment: {len(judgment_qs)} questions, {j_with_ans} with answers")
print(f"Single:   {len(single_qs)} questions, {s_with_ans} with answers")
print(f"Multi:    {len(multi_qs)} questions, {m_with_ans} with answers")
print(f"TOTAL:    {len(judgment_qs) + len(single_qs) + len(multi_qs)} questions")

# Output as JS
all_qs = judgment_qs + single_qs + multi_qs

with open('questions_data.js', 'w', encoding='utf-8') as f:
    f.write('const QUESTION_BANK = ')
    json.dump(all_qs, f, ensure_ascii=False, indent=2)
    f.write(';\n')

print(f"\nWritten {len(all_qs)} questions to questions_data.js")
