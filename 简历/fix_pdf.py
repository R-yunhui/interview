import re

with open(r'D:\ryh\personal\interview\generate_pdf.py', 'r', encoding='utf-8') as f:
    content = f.read()

replacements = {
    '“': "'",  # left double quote
    '”': "'",  # right double quote
    '‘': "'",  # left single quote
    '’': "'",  # right single quote
    '—': '-',  # em dash
    '：': ':',  # fullwidth colon
}

for old, new in replacements.items():
    count = content.count(old)
    if count:
        print(f"Replaced {count} occurrences of U+{ord(old):04X}")
    content = content.replace(old, new)

with open(r'D:\ryh\personal\interview\generate_pdf.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("Done fixing")
