import os


def list_recordings(folder):
    items = []
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".wav"):
            continue
        parts = name[:-4].split("_")                 
        speaker, sentence_id = parts[0], parts[1]    
        take = parts[2] if len(parts) > 2 else "1"
        items.append({
            "speaker": speaker,
            "group": speaker[:2],
            "id": str(int(sentence_id)),
            "take": item["take"],
            "take": str(int(take)),
            "path": os.path.join(folder, name),
        })
    return items


if __name__ == "__main__":
    folder = "data/fake_recordings"
    os.makedirs(folder, exist_ok=True)
    for name in ["UZ01_02.wav", "UZ01_02_2.wav", "UZ01_15.wav", "KR01_02.wav", "notes.txt"]:
        open(os.path.join(folder, name), "w").close()

    for item in list_recordings(folder):
        print(item)