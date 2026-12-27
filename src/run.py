import csv
from score import has_negation
import os
import whisper
from gtts import gTTS
from transcribe import transcribe
import numpy as np
from noise import   add_noise
from score import has_negation, cer, wer, negation_flip, critical_error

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


rng = np.random.default_rng(0)
levels = ["clean", 20, 10, 5, 0]


ESC = "/content/ESC-50"
noises = {}
with open(f"{ESC}/meta/esc50.csv", encoding="utf-8") as f:
    for item in csv.DictReader(f):
        name = item["category"]
        if name in ["engine", "chainsaw"] and name not in noises:
            noises[name] = whisper.load_audio(f"{ESC}/audio/{item['filename']}")

for row in rows:
    correct = row["text"]
    audio_path = f"data/tts/{row['id']}.mp3"

    if not os.path.exists(audio_path):
        gTTS(correct, lang="ko").save(audio_path)

    speech = whisper.load_audio(audio_path)
    noises["white"] = rng.normal(size=len(speech))

    # first: build the full to-do list
    conditions = [("none", "clean")]
    for name in noises:
        for level in [20, 10, 5, 0]:
            conditions.append((name, level))

    # then: run every test on the list
    for name, level in conditions:
        if level == "clean":
            audio = speech
        else:
            audio = add_noise(speech, noises[name], level)

        audio = audio.astype(np.float32)
        heard = transcribe(model, audio)

        results.append({
            "id": row["id"],
            "model": model_name,
            "noise": name,
            "snr": level,
            "correct": correct,
            "heard": heard,
            "cer": cer(correct, heard),
            "wer": wer(correct, heard),
            "flip": negation_flip(correct, heard),
            "critical": critical_error(correct, heard, row["keys"]),
        })
        print(name, level, correct, "->", heard)


with open('results/tts_noise.csv', 'w', encoding='utf-8-sig', newline="") as f:
    writer = csv.DictWriter(f,fieldnames= results[0].keys())
    writer.writeheader()
    writer.writerows(results)

print("Saved", len(results), "results")