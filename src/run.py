import csv
import os
import sys
import numpy as np
import whisper
from gtts import gTTS
from check import load_sentences, check_sentences
from noise import add_noise
from recordings import list_recordings
from score import cer, wer, negation_flip, critical_error
from transcribe import transcribe

# python src/run.py                    → computer voice
# python src/run.py data/recordings    → real recordings
SOURCE = sys.argv[1] if len(sys.argv) > 1 else "tts"
model_name = sys.argv[2] if len(sys.argv) > 2 else "medium"

kind = "tts" if SOURCE == "tts" else "recordings"
OUTPUT = f"results/{kind}_{model_name}.csv"




def tts_items(rows):
    items = []
    for row in rows:
        path = f"data/tts/{row['id']}.mp3"
        if not os.path.exists(path):
            gTTS(row["text"], lang="ko").save(path)
        items.append({"speaker": "TTS", "group": "TTS", "id": row["id"], "take": "1", "path": path})
    return items


rows = load_sentences()
print("Sentences:", len(rows))
if check_sentences(rows) > 0:
    raise SystemExit("Fix the sentences first.")

os.makedirs("data/tts", exist_ok=True)
os.makedirs("results", exist_ok=True)

items = tts_items(rows) if SOURCE == "tts" else list_recordings(SOURCE)
by_id = {row["id"]: row for row in rows}        # id → its whole row
print("Audio files:", len(items))

ESC = "/content/ESC-50"
noises = {}
with open(f"{ESC}/meta/esc50.csv", encoding="utf-8") as f:
    for line in csv.DictReader(f):
        name = line["category"]
        if name in ["engine", "chainsaw"] and name not in noises:
            noises[name] = whisper.load_audio(f"{ESC}/audio/{line['filename']}")


model = whisper.load_model(model_name)

results = []
for item in items:
    row = by_id[item['id']]     # the sentence for this recording
    correct = row["text"]
    speech = whisper.load_audio(item["path"])
    noises["white"] = np.random.default_rng(0).normal(size=len(speech))

    conditions = [("none", "clean")]
    for name in noises:
        for level in [20, 10, 5, 0]:
            conditions.append((name, level))

    for name, level in conditions:
        if level == "clean":
            audio = speech
        else:
            audio = add_noise(speech, noises[name], level)
        heard = transcribe(model, audio.astype(np.float32))

        results.append({
            "speaker": item["speaker"],
            "group": item["group"],
            "id": row["id"],
            "take": item["take"],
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
        print(item["speaker"], name, level, correct, "->", heard)

with open(OUTPUT, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=results[0].keys())
    writer.writeheader()
    writer.writerows(results)

print("Saved", len(results), "results to", OUTPUT)