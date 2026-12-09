from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig


async def read_webpage(url: str) -> dict:
    try:
        async with AsyncWebCrawler(config=BrowserConfig(headless=True)) as crawler:
            result = await crawler.arun(url=url, config=CrawlerRunConfig(page_timeout=30000))
            if not result.success:
                return {'success': False, 'error': result.error_message}
            markdown = result.markdown
            content = getattr(markdown, 'raw_markdown', markdown) or ''
            return {'success': bool(content), 'url': result.url,
                    'content': str(content)[:20000]}
    except Exception as exc:
        return {'success': False, 'error': str(exc)}
