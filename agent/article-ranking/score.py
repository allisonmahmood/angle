"""Score saved Decisions answers offline. Original positions start at 1."""
import csv
import json
from collections import defaultdict
from math import ceil
from pathlib import Path
from statistics import median

ROOT = Path(__file__).parent
with (ROOT / "targets.tsv").open() as file:
    targets = {
        row["query"]: set(map(int, row["picks"].split()))
        for row in csv.DictReader(file, delimiter="\t")
    }
gnews = set(json.loads((ROOT / "gnews.json").read_text()))
mocks = targets.keys() - gnews
real = gnews - {"Tesla"}  # Two copies of one story.

picks = defaultdict(lambda: defaultdict(list))
top_three = defaultdict(list)
for run in ("grouped", "event", "headlines"):
    times, tokens = [], []
    with (ROOT / f"{run}.jsonl").open() as file:
        for line in file:
            row = json.loads(line)
            query, order = row["query"], row["order"]
            if query != "Tesla":
                times.append(row["ms"])
                tokens.append(row["usage"]["input_tokens"])
            if run == "grouped":
                picks["first"][query].append(order[0])
            for answer in row["answers"]:
                name = f"{run}/{answer['name']}"
                # The API chooses a displayed ID. Map it back before comparing orders.
                picks[name][query].append(order[int(answer["choice"]) - 1])
                if run == "event" and query != "Tesla":
                    ranked = sorted(answer["probabilities"],
                                    key=lambda p: (-p["probability"], int(p["value"])))
                    top_three[query].append({order[int(p["value"]) - 1] for p in ranked[:3]})
    p95 = sorted(times)[ceil(0.95 * len(times)) - 1]
    print(run, len(times), "calls, median/p95 ms", median(times), p95,
          "median input tokens", median(tokens))

assert picks["event/event"].keys() == targets.keys()
assert all(len(orders) == 3 for orders in picks["event/event"].values())
assert picks["grouped/event"] == picks["event/event"]
print("\nMatches in original, reversed and shuffled order. Stable = same article all three times.")
for name, results in picks.items():
    print(name)
    for group, queries in [("GNews", real), ("Mock", mocks), ("All", real | mocks)]:
        hits = [sum(results[q][i] in targets[q] for q in queries) for i in range(3)]
        stable = sum(len(set(results[q])) == 1 for q in queries)
        print(f"  {group} ({len(queries)}) {hits}   stable {stable}")

stable_sets = sum(a == b == c for a, b, c in top_three.values())
print("Stable top-three sets from event probabilities", stable_sets, "of", len(top_three))
