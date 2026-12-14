"""uv run --env-file .env agent/scrap/probe_gnews.py"""

import json
from pathlib import Path
from urllib.request import HTTPRedirectHandler, build_opener, install_opener

from gnews_io import GNews, GNewsError


class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def main():
    path = Path(__file__).parent / "results" / "gnews.json"
    path.parent.mkdir(exist_ok=True)
    if path.exists():
        print(f"Already attempted. No request sent. See {path}")
        return

    client = GNews(max_retries=0, timeout=30)
    install_opener(build_opener(NoRedirects))
    # Reserve the file before sending so even a timeout can't trigger a second call.
    with path.open("x") as output:
        try:
            result = client.search("Tesla", lang="en", max=2)
        except GNewsError as exc:
            json.dump({"error": type(exc).__name__, "status": exc.status}, output)
            raise SystemExit(f"{type(exc).__name__} (status {exc.status})") from None
        json.dump(result.raw, output, ensure_ascii=False, indent=2)
    print(f"{len(result.articles)} articles saved to {path}")


if __name__ == "__main__":
    main()
