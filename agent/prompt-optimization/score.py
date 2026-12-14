"""Recompute the sentiment table from saved labels and Luna answers, offline."""

import csv
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).parent


def read_labels(filename: str, column: str) -> dict[str, str]:
    with (ROOT / filename).open(encoding="utf-8", newline="") as file:
        rows = csv.DictReader(file, delimiter="\t")
        return {row["article"]: row[column] for row in rows}


def main() -> None:
    astra = read_labels("astra.tsv", "event")
    opus = read_labels("opus.tsv", "event")
    tone = read_labels("first-round.tsv", "tone")
    assert astra.keys() == opus.keys()
    agreed = {i: event for i, event in astra.items() if opus[i] == event}

    answers: dict[str, dict[str, str]] = defaultdict(dict)
    with (ROOT / "decisions.csv").open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            answers[row["prompt"]][row["article"]] = row["choice"]

    print(f"| Prompt | Astra / {len(astra)} | Opus / {len(opus)} | Both agree / {len(agreed)} | Old tone / {len(tone)} |")
    print("| --- | ---: | ---: | ---: | ---: |")
    for prompt, choices in answers.items():
        assert choices.keys() == astra.keys()
        scores = [
            sum(choices[i] == value for i, value in labels.items())
            for labels in (astra, opus, agreed, tone)
        ]
        original = scores[3] if prompt.startswith("D") else "–"
        print(f"| {prompt} | {scores[0]} | {scores[1]} | {scores[2]} | {original} |")


if __name__ == "__main__":
    main()
