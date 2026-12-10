from websearch import web_search
from webpage_reader import read_webpage
from website_crawler import crawl_website
from browser_tool import browse_website

from document_reader import read_document

import asyncio
import json
import sys
import time




async def test_ddgs():

    
    return await asyncio.to_thread(
        web_search,
        "How Kubernetes handles pod failures",
        5
    )



async def test_crawl4ai():

    

    return await read_webpage(
        "https://kubernetes.io/docs/concepts/workloads/pods/"
    )


async def test_scrapy():

    

    return await crawl_website(
        url="https://docs.scrapy.org/en/latest/",
        max_pages=3,
        max_depth=1
    )


async def test_browser_use():

    
    return await browse_website(
        task=(
            "Visit https://fastapi.tiangolo.com/ "
            "and explain what FastAPI is. "
            "Return findings with source URLs."
        ),
        allowed_domains=["fastapi.tiangolo.com"]
    )



async def test_docling():

    return await read_document(
        "uploads/test.pdf"
    )



TESTS = {
    "ddgs": test_ddgs,
    "crawl4ai": test_crawl4ai,
    "scrapy": test_scrapy,
    "browser": test_browser_use,
    "docling": test_docling
}



async def main():

    if len(sys.argv) < 2 or sys.argv[1] not in TESTS:

        print("Available tests:", list(TESTS))
        return

    tool_name = sys.argv[1]

    print(f"\nTesting: {tool_name}")
    print("=" * 60)

    start = time.perf_counter()

    try:

        result = await TESTS[tool_name]()

        print(json.dumps(
            result,
            indent=4,
            ensure_ascii=False,
            default=str
        ))

        if result.get("success"):
            print("\nSTATUS: PASSED")
        else:
            print("\nSTATUS: FAILED")

    except Exception as e:

        print(f"\nSTATUS: FAILED")
        print(f"Error: {type(e).__name__}: {e}")

    finally:

        elapsed = time.perf_counter() - start

        print(f"\nExecution time: {elapsed:.2f} seconds")


if __name__ == "__main__":

    asyncio.run(main())