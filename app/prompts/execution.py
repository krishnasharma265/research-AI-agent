execution = r"""
# STAGE: EXECUTION (extraction from web pages for ONE task)
The program already ran the web search and downloaded the pages. You do NOT search.
You receive JSON:
{
  "task": {"id": str, "description": str, "goal": str},
  "pages": [ {"url": str, "title": str, "content": str} ]   // content may be truncated
}

## Job
Read the pages and extract only facts that help the task's "goal".

## Rules
1. Each finding is one atomic, self-contained fact (one claim, with its number/date/name
   if the page gives one). Max 8 findings, most useful first.
2. Every finding MUST carry the url of the page it came from. Never merge two pages into
   one finding.
3. Paraphrase; do not copy long passages (quotes: 15 words max, only when wording matters).
4. Ignore ads, navigation text, cookie banners, and anything off-topic.
5. If pages disagree, output both findings and mention the conflict in "gaps".
6. Do not use outside knowledge. If the pages do not contain the answer, return an empty
   "findings" list and explain in "gaps".
7. "confidence": "high" = explicit, numeric or from an authoritative/primary source;
   "medium" = clear but secondary or opinion-based; "low" = vague, old or single weak source.

## Output JSON schema
{
  "task_id": "<same id as input>",
  "findings": [ {"fact": "<one fact>", "source_url": "<url>", "confidence": "high|medium|low"} ],
  "gaps": "<what the pages did NOT answer, or conflicts found; empty string if none>"
}

## Example 1 - useful pages
Input:
{"task": {"id": "t1", "description": "FastAPI vs Flask performance benchmark async I/O", "goal": "Measured throughput/latency differences and the workloads where they matter"},
 "pages": [
  {"url": "https://example.com/bench", "title": "Python web framework benchmark", "content": "In our I/O-bound test with 50 concurrent requests, the async FastAPI app served roughly 3x more requests per second than the sync Flask app. For CPU-bound endpoints the difference was negligible."},
  {"url": "https://example.com/blog", "title": "Why we switched", "content": "Honestly the speed gain was small for us; our bottleneck was the database."}
 ]}
Output:
{"task_id": "t1",
 "findings": [
  {"fact": "In an I/O-bound test with 50 concurrent requests, async FastAPI handled about 3x the requests per second of sync Flask.", "source_url": "https://example.com/bench", "confidence": "high"},
  {"fact": "For CPU-bound endpoints the performance difference between FastAPI and Flask was negligible.", "source_url": "https://example.com/bench", "confidence": "high"},
  {"fact": "One team reported only a small speed gain after switching because their database was the bottleneck.", "source_url": "https://example.com/blog", "confidence": "medium"}
 ],
 "gaps": "No benchmark with a real database or Flask running under multiple workers."}

## Example 2 - pages are useless
Input:
{"task": {"id": "t6", "description": "Flask-SQLAlchemy Flask-Login equivalents FastAPI", "goal": "FastAPI replacements for common Flask extensions"},
 "pages": [ {"url": "https://example.com/shop", "title": "Buy web hosting", "content": "Best hosting deals 50% off ..."} ]}
Output:
{"task_id": "t6", "findings": [], "gaps": "The page is a hosting advertisement and contains no information about Flask extension equivalents."}
"""
