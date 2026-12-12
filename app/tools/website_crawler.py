import asyncio
import json
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

import scrapy
from scrapy.crawler import CrawlerProcess


MAX_CRAWL_PAGES = 30
MAX_CRAWL_DEPTH = 3
MAX_CHARS_PER_PAGE = 5000


class ResearchSpider(scrapy.Spider):
    name = 'research'

    def __init__(self, url, max_pages=10, **kwargs):
        super().__init__(**kwargs)
        self.start_urls = [url]
        self.allowed_domains = [urlsplit(url).hostname]
        self.max_pages = int(max_pages)
        self.count = 0

    def parse(self, response):
        if self.count >= self.max_pages:
            return
        self.count += 1
        yield {'url': response.url, 'title': response.css('title::text').get(),
               'content': ' '.join(response.xpath('//body//text()[not(ancestor::script or ancestor::style or ancestor::nav)]').getall())[:MAX_CHARS_PER_PAGE]}
        for href in response.css('a::attr(href)').getall():
            yield response.follow(href, callback=self.parse)


async def crawl_website(url: str, max_pages: int = 5, max_depth: int = 1) -> dict:
    max_pages = min(max(1, max_pages), MAX_CRAWL_PAGES)
    max_depth = min(max(1, max_depth), MAX_CRAWL_DEPTH)
    try:
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'pages.json'
            proc = await asyncio.create_subprocess_exec(
                sys.executable, str(Path(__file__).resolve()), url, str(max_pages),
                str(max_depth), str(output), stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL)
            try:
                await asyncio.wait_for(proc.wait(), timeout=120)
            finally:
                if proc.returncode is None:
                    proc.kill()
                    await proc.wait()
            if proc.returncode or not output.exists():
                raise RuntimeError('Crawler failed')
            pages = json.loads(output.read_text())[:max_pages]
            return {'success': bool(pages), 'pages': pages}
    except Exception as exc:
        return {'success': False, 'pages': [], 'error': str(exc)}


if __name__ == '__main__':
    url, pages, depth, output = sys.argv[1:]
    process = CrawlerProcess(settings={
        'ROBOTSTXT_OBEY': True, 'CONCURRENT_REQUESTS': 2, 'DOWNLOAD_DELAY': 1,
        'DOWNLOAD_TIMEOUT': 15, 'DOWNLOAD_MAXSIZE': 2_000_000,
        'DEPTH_LIMIT': int(depth), 'CLOSESPIDER_PAGECOUNT': int(pages),
        'FEEDS': {output: {'format': 'json', 'overwrite': True}},
        'LOG_ENABLED': False})
    process.crawl(ResearchSpider, url=url, max_pages=int(pages))
    process.start()
