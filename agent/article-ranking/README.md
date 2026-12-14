# Which article should Angle suggest first?

December 14, 2026 · GPT-6 Luna · OpenAI Decisions

Suggest one article and leave the rest in GNews order. Give Luna the search, headlines and descriptions, then ask one multiple-choice question. Map the returned position back to the article. If the call fails, keep the original order.

![First picks matching the review criteria and decision latency](measurements.png)

The selected prompt is `recommendation` in [prompts.toml](../../prompts.toml). It ran as `event` in this experiment. The API does not use it yet.

> Pick the article that best reports what happened about the search topic. Prefer a specific development with enough facts to judge its impact, even if mixed or neutral. Avoid passing mentions, opinion, speculation and how-to pieces. Judge the news, not how emotional the writing is.

[The runner](run.py) sent `input` as a JSON string shaped like `{"search": "...", "articles": [{"id": "1", "headline": "...", "description": "..."}]}`. The choice values were the same one-based strings as the displayed IDs (`"1"`, `"2"`, …). They refer to positions on that page, independent of GNews article IDs.

A single call for ten articles took **131 ms median and 266 ms p95** across 132 requests. These are SDK timings on a reused client. Excluding the two-article Tesla page also excluded the first call of each run. Angle created a new client per search at the time of testing, so the first decision in a search could take longer. GNews, summaries, sentiment and UI time are separate.

## What Luna picked

Numbers refer to the original GNews positions. The last column shows whether the same article won after reversing and shuffling the page.

| Search | First result | Event prompt's suggestion | Same in all orders? |
| --- | --- | --- | --- |
| British Foreign Office | Diplomatic congratulations to Israel's new prime minister | #6 Al-Monitor, Reuters account of the court case and diplomatic response | Yes |
| inflation | Gold and silver outlook | #3 Fox Business, Fed rate hike with inflation figures | No, also chose #6 on India's inflation outlook |
| Netflix | Anime recommendation | #2 Times of India, reported US World Cup rights deal | Yes |
| Champions League | Barcelona president's statement | #1 Yardbarker, same statement | No, also chose #4 on the standings |
| Tesla | Buffett and Musk | #1 Business Insider, same story as #2 | Always chose the first copy |

## Prompt comparison

Before running Luna I marked [acceptable first picks](targets.tsv) from the supplied headlines and descriptions. I favored direct coverage of the central development with enough information to judge its impact. More than one result could qualify. The targets reflect one reviewer's judgment, including an assumption that Champions League meant European soccer. Tesla was a duplicate check and is excluded below.

I wrote the three prompts after looking at these pages. The event prompt closely follows the scoring criteria, which gives it an advantage. I kept its wording fixed across runs and used the same pages to choose and evaluate it. There was no held-out test set.

| Selection rule | GNews, original | Synthetic, original | All, reversed | All, shuffled | Same article in all orders |
| --- | ---: | ---: | ---: | ---: | ---: |
| First result | 1/4 | 29/40 | 3/44 | 11/44 | 0/44 |
| Basic sentiment question | 3/4 | 17/40 | 9/44 | 15/44 | 8/44 |
| Compare coverage | 4/4 | 37/40 | 42/44 | 41/44 | 31/44 |
| Event, headlines only | 3/4 | 37/40 | 36/44 | 40/44 | 31/44 |
| **Event, headlines and descriptions** | **4/4** | **40/40** | **41/44** | **42/44** | **34/44** |

- The event prompt improved 14 first picks in the original order. Only four scored searches were real. The synthetic pages often have a clear central event. The perfect score in the original order is unlikely to generalize.
- The basic prompt sometimes chose emotional reactions. For interest rates it picked mortgage holders' fury. The event prompt picked the rate decision. The coverage prompt sometimes favored a preview over the outcome, as with the orchard lease.
- Headlines alone used fewer input tokens (447 median vs. 781.5) with similar measured latency (132 ms median, 222 ms p95). They lost context, particularly when the topic appeared only in the description. The runs were sequential, so small timing differences tell us little.
- Sorting by choice probability kept the same three articles on only 2/44 pages across all orders. Ties went to the earlier displayed item. Every scored page had some tied probabilities in the original order. This tests a shortcut for ranking. We did not ask Luna to rate each article independently.
- The test measures editorial fit and stability. It cannot establish reader preference or downstream sentiment accuracy.

## Saved data and replay

[Raw GNews pages](gnews.json) include the prior Tesla and British Foreign Office captures and three new English searches for inflation, Netflix and Champions League (max 10, retries disabled). The [synthetic pages](../mock-data/) supply another 400 articles. No database access is needed.

[All three prompts](prompts.json) ran together in [grouped.jsonl](grouped.jsonl). The event prompt also ran by itself [with descriptions](event.jsonl) and [without them](headlines.jsonl). Grouped and standalone event picks matched on all 135 inputs with descriptions. Each file has 45 searches in three orders. Across 405 requests Luna reported 311,799 input tokens and zero output tokens.

Each JSON line records one request's query, order, input variant, elapsed milliseconds, model, answers, probabilities and usage. The choice is a one-based **display** position. Look up `order[int(choice) - 1]` to get its one-based position in the saved page. The input omitted publisher, date, excerpt, prior analyses and target labels. Each shuffled page used Python 3.14's `Random(query).shuffle`.

Recompute offline from the repo root with `python agent/article-ranking/score.py`. To repeat the paid OpenAI calls on the saved pages, use new output paths. If a run stops early, start again with a fresh filename. The runner uses the archived prompts in `prompts.json` and never calls GNews.

```sh
dir=agent/article-ranking
uv run --env-file .env python "$dir/run.py" "$dir/replay-grouped.jsonl" --reorder
uv run --env-file .env python "$dir/run.py" "$dir/replay-event.jsonl" --prompt event --reorder
uv run --env-file .env python "$dir/run.py" "$dir/replay-headlines.jsonl" --prompt event --titles-only --reorder
```
