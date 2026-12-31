import csv
import sys
from check import load_sentences
from score import negation_flip, critical_error

by_id = {row["id"]: row for row in load_sentences()}

for path in sys.argv[1:]:
    with open(path, encoding="utf-8-sig") as f:
        results = list(csv.DictReader(f))

    for r in results:
        r["flip"] = negation_flip(r["correct"], r["heard"])
        r["critical"] = critical_error(r["correct"], r["heard"], by_id[r["id"]]["keys"])

    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)

    print(path, "flips:", sum(r["flip"] for r in results),
          "critical:", sum(r["critical"] for r in results))