import os


def list_recordings(folder):
    items = []
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".wav"):
            continue                          
        speaker, sentence_id = name[:-4].split("_")         # "UZ01_02.wav" → "UZ01", "02"
        items.append({
            "speaker": speaker,
            "group": speaker[:2],             # "UZ" or "KR"
            "id": str(int(sentence_id)),      # "02" → "2", same as in the CSV
            "path": os.path.join(folder, name),
        })
    return items


if __name__ == "__main__":
    folder = "data/fake_recordings"
    os.makedirs(folder, exist_ok=True)
    for name in ["UZ01_02.wav", "UZ01_15.wav", "KR01_02.wav", "notes.txt"]:
        open(os.path.join(folder, name), "w").close()    

    for item in list_recordings(folder):
        print(item)