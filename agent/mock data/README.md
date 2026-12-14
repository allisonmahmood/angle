# Mock GNews searches

Each JSON file maps 10 search terms to raw English GNews responses. Each response contains the first 10 articles, newest first. `totalArticles` is the simulated match count across all pages.

| File | Example search |
| --- | --- |
| [fermy.json](fermy.json) | night train |
| [neon.json](neon.json) | lunar rover |
| [fable.json](fable.json) | coffee prices |
| [opus.json](opus.json) | film festival |

From the repo root, load a response offline with Python.

```python
import json
from pathlib import Path

searches = json.loads(Path("agent/mock data/fermy.json").read_text())
page = searches["night train"]
for article in page["articles"]:
    print(article["source"]["name"], article["title"])
```

All stories are synthetic. Article and image links use reserved `.example` domains. The [saved GNews sample](../scrap/README.md) explains the excerpt cutoff and how Angle uses the text for analysis.
