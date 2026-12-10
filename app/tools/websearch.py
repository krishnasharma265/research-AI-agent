from ddgs import DDGS
from urllib.parse import urlsplit


def is_valid_url(url):

    if not isinstance(url, str):
        return False

    try:
        parsed = urlsplit(url)

        return (
            parsed.scheme in ("http", "https")
            and bool(parsed.hostname)
        )

    except ValueError:
        return False


def web_search(query: str, max_results: int = 6):

    try:

        results = DDGS().text(
            query,
            max_results=min(max_results * 2, 20)
        )

        valid_results = []
        seen_urls = set()

        for result in results:

            url = result.get("href")

            if not is_valid_url(url):
                continue

            if url in seen_urls:
                continue

            seen_urls.add(url)

            valid_results.append({
                "title": result.get("title", ""),
                "url": url,
                "snippet": result.get("body", "")
            })

            if len(valid_results) >= max_results:
                break

        return {
            "success": bool(valid_results),
            "results": valid_results
        }

    except Exception as exc:

        return {
            "success": False,
            "results": [],
            "error": str(exc)
        }