import csv
from score import has_negation
import os
import whisper
from gtts import gTTS
from transcribe import transcribe
from score import has_negation, cer, wer, negation_flip

with open("prompts/sentences.csv", encoding='utf-8') as f:
    rows = list(csv.DictReader(f))

print("Sentences:", len(rows))

for row in rows:
    label = row['negation'] == "1"
    rule = has_negation(text=row['text'])
    if label != rule :
        print("Check this one:", row["text"])


os.makedirs('data/tts', exist_ok=True)
os.makedirs('results', exist_ok= True)
model_name = 'medium'
model = whisper.load_model(model_name)


results = []
for row in rows:
    correct = row['text']
    audio_path = f'data/tts/{row['id']}.mp3'

    gTTS(correct, lang="ko").save(audio_path)
    heard = transcribe(model, audio_path)

    results.append({
        "id": row["id"],
        "model": model_name,
        "correct": correct,
        "heard": heard,
        "cer": cer(correct, heard),
        "wer": wer(correct, heard),
        "flip": negation_flip(correct,heard),
    })
    print(correct, "->", heard)



with open('results/tts_clean.csv', 'w', encoding='utf-8-sig', newline="") as f:
    writer = csv.DictWriter(f,fieldnames= results[0].keys())
    writer.writeheader()
    writer.writerows(results)

print("Saved", len(results), "results")