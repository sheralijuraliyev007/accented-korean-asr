import csv
import os
import numpy as np
import whisper
from gtts import gTTS
from check import load_sentences, check_sentences
from noise import add_noise
from score import cer, wer, negation_flip, critical_error
from transcribe import transcribe

rows = load_sentences()
print("Sentences:", len(rows))
if check_sentences(rows) > 0:
    raise SystemExit("Fix the sentences first.")


os.makedirs('data/tts', exist_ok=True)
os.makedirs('results', exist_ok= True)
model_name = 'medium'
model = whisper.load_model(model_name)


results = []


rng = np.random.default_rng(0)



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