from tools.websearch import web_search
from tools.webpage_reader import read_webpage
import json
import asyncio
# from services.ai_service import LLM_call
from services.ergo_llm import LLM_call


MAX_PAGES_PER_TASK = 3
MAX_CHARS_PER_PAGE = 3000
CONCURRENCY = 2   
CANDIDATE_URLS = 6  


_sem = asyncio.Semaphore(CONCURRENCY)


async def _run_task(prompt,task):
    search=await asyncio.to_thread(web_search,task["description"])
    results= (search or {}).get("results",[])[:CANDIDATE_URLS]

    pages=[]
    errors = []

    if search and not search.get("success") and search.get("error"):
        errors.append(f"search -> {search['error']}")

    for item in results:
        if len(pages) >= MAX_PAGES_PER_TASK:
            break

        page=await asyncio.to_thread(read_webpage,item["url"])

        if page and page.get("success"):
            # ASSUMPTION: the reader returns the text under "content" (or "text").
            text=page.get("content") or page.get("text") or ""

            pages.append({
                "url": item["url"],
                "title": item.get("title", ""),
                "content": text[:MAX_CHARS_PER_PAGE],
            })
        else:
            errors.append(f"{item['url']} -> {(page or {}).get('error', 'unknown')}")


    if not pages:
        print(f"[executor] {task['id']} query={task['description']!r} "
              f"search_results={len(results)} errors={errors}")
        return {
            "task_id": task["id"],
            "findings": [],
            "gaps": f"No readable pages. Search returned {len(results)} results. "
                    f"Read errors: {errors[:3]}",
        }

    context = [
        {"role": "system", "content": prompt},
        {"role": "user", "content": json.dumps({"task": task, "pages": pages})},
    ]

    async with _sem:                       # avoid bursts that hit the token limit
        return await LLM_call(context, max_tokens=8192)


async def task_executor(prompt,agent_state):
    tasks=agent_state["plan"]

    outcomes=await asyncio.gather(*[_run_task(prompt,t) for t in tasks],return_exceptions=True)

    observations=[]
    for task,out in zip(tasks,outcomes):
        if isinstance(out,Exception):
            out={"task_id": task["id"], "findings": [], "gaps": f"Execution error: {out}"}

            
        
        observations.append(out)

    return {
        "tasks":tasks,
        "observations":observations
    }

    # {
    #     "tasks":tasks,
    #     "observations":observations
    # }
            


