import asyncio
from ddgs import DDGS
from tools.webpage_reader import read_webpage

MAX_SEARCH_RESULTS = 20
MAX_PAGES_PER_SEARCH = 3
MAX_READ_ATTEMPTS = 6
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


def discover_urls(query: str, max_results: int = 6):

    max_results = min(max(1, max_results), MAX_SEARCH_RESULTS)
    try:

        results = DDGS().text(
            query,
            max_results=min(max_results * 2, MAX_SEARCH_RESULTS)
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

async def web_search(query: str, max_results: int = 6):
    search = await asyncio.to_thread(discover_urls, query, max_results)
    results = search.get("results", [])
    pages, errors = [], []
    for item in results[:MAX_READ_ATTEMPTS]:
        if len(pages) >= MAX_PAGES_PER_SEARCH:
            break
        page = await read_webpage(item["url"])
        if page.get("success"):
            pages.append({"url": page.get("url") or item["url"],
                          "title": item["title"], "content": page["content"]})
        else:
            errors.append({"url": item["url"], "error": page.get("error")})
    return {"success": bool(results), "query": query, "results": results,
            "pages": pages, "errors": errors,
            "discovered_urls": list(dict.fromkeys(
                [item["url"] for item in results] + [page["url"] for page in pages])),
            "error": search.get("error")}
