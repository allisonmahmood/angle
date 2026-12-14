"""Replay a prompt comparison on saved pages. Only calls OpenAI."""
import argparse
import json
from pathlib import Path
from random import Random
from time import perf_counter

from openai import OpenAI

ROOT = Path(__file__).parent
PROMPTS = json.loads((ROOT / "prompts.json").read_text())


def pages():
    for path in [ROOT / "gnews.json", *sorted((ROOT.parent / "mock-data").glob("*.json"))]:
        for query, page in json.loads(path.read_text()).items():
            yield query, page["articles"]


def decide(client, query, articles, order, prompts, titles_only):
    candidates = []
    for label, index in enumerate(order, 1):
        article = articles[index - 1]
        item = {"id": str(label), "headline": article["title"]}
        if not titles_only:
            item["description"] = article["description"]
        candidates.append(item)
    choices = [{"value": item["id"]} for item in candidates]
    questions = [
        {"type": "choice", "name": name, "instructions": PROMPTS[name], "choices": choices}
        for name in prompts
    ]
    text = json.dumps({"search": query, "articles": candidates}, ensure_ascii=False)
    start = perf_counter()
    response = client.decisions.create(model="gpt-6-luna", input=text, questions=questions)
    elapsed = round((perf_counter() - start) * 1000)
    return {"query": query, "order": order, "titles_only": titles_only, "ms": elapsed,
            **response.model_dump()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New JSONL file")
    parser.add_argument("--prompt", choices=PROMPTS)
    parser.add_argument("--titles-only", action="store_true")
    parser.add_argument("--reorder", action="store_true", help="Also reverse and shuffle")
    args = parser.parse_args()
    prompts = [args.prompt] if args.prompt else list(PROMPTS)
    with args.output.open("x") as output, OpenAI(timeout=30, max_retries=0) as client:
        for query, articles in pages():
            original = list(range(1, len(articles) + 1))
            orders = [original]
            if args.reorder:
                shuffled = original.copy()
                Random(query).shuffle(shuffled)
                orders.extend([original[::-1], shuffled])
            for order in orders:
                row = decide(client, query, articles, order, prompts, args.titles_only)
                print(json.dumps(row, ensure_ascii=False, separators=(",", ":")), file=output, flush=True)
                print(query, row["ms"], [answer.get("choice") for answer in row["answers"]])


if __name__ == "__main__":
    main()
