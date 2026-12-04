from tools.websearch import web_search
from tools.webpage_reader import read_webpage
import json
import asyncio
from services.ai_service import LLM_call


MAX_PAGES_PER_TASK = 3
MAX_CHARS_PER_PAGE = 6000


async def _run_task(prompt,task):
    search=await asyncio.to_thread(web_search,task["description"])
    results= (search or {}).get("results",[])[:MAX_PAGES_PER_TASK]

    pages=[]

    for item in results:
        page=await asyncio.to_thread(read_webpage,item["url"])

        if page and page.get("success"):
            # ASSUMPTION: the reader returns the text under "content" (or "text").
            text=page.get("content") or page.get("text") or ""

            pages.append({
                "url": item["url"],
                "title": item.get("title", ""),
                "content": text[:MAX_CHARS_PER_PAGE],
            })

    if not pages:
        return {"task_id": task["id"], "findings": [],
                "gaps": "No readable web pages were found for this search query."}

    context = [
        {"role": "system", "content": prompt},
        {"role": "user", "content": json.dumps({"task": task, "pages": pages})},
    ]
    return await LLM_call(context)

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
            


