import csv
from score import has_negation

with open("prompts/sentences.csv", encoding='utf-8') as f:
    rows = list(csv.DictReader(f))

print("Sentences:", len(rows))

for row in rows:
    label = row['negation'] == "1"
    rule = has_negation(text=row['text'])
    if label != rule :
        print("Check this one:", row["text"])
