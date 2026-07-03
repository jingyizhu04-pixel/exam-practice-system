import zipfile, re, os, json
from xml.etree import ElementTree as ET

docx_path = r"C:\Users\Amelian\WorkBuddy\2026-06-18-14-53-48\广告设计师三级（新版教材）.docx"
out_path = r"C:\Users\Amelian\CodeBuddy\20260623101704\exam_questions_raw.txt"

with zipfile.ZipFile(docx_path) as z:
    xml = z.read('word/document.xml').decode('utf-8')

root = ET.fromstring(xml)
paragraphs = []
for p in root.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p'):
    texts = [t.text for t in p.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t') if t.text]
    if texts:
        paragraphs.append(''.join(texts))

full_text = '\n'.join(paragraphs)
with open(out_path, 'w', encoding='utf-8') as f:
    f.write(full_text)

print(f"Paragraphs: {len(paragraphs)}")
print(f"Characters: {len(full_text)}")
print("\n--- First 3000 chars ---")
print(full_text[:3000])
