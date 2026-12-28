import csv
from score import has_negation, lost_keys

def load_sentences(path =  "prompts/sentences.csv"):
    with open(path,encoding='utf-8') as f:
        return list(csv.DictReader(f))




def check_sentences(rows):
    problems = 0
    for row in rows:
        label = row['negation'] == '1'
        if label != has_negation(row['text']):
            print("Check label:", row ['id'], row['text'])
            problems += 1

        bad = lost_keys(row["text"],row['keys'])
        if bad:
            print("Bad key:", row["id"], bad)
            problems += 1

    return problems

if __name__ == "__main__":
    rows = load_sentences()
    print("Sentences:", len(rows))
    print("Problems:", check_sentences(rows))
