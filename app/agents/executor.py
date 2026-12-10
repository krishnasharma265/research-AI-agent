# from tools.websearch import web_search
# from tools.webpage_reader import read_webpage
# import json
# import asyncio
# # from services.ai_service import LLM_call
# from services.ergo_llm import LLM_call


# MAX_PAGES_PER_TASK = 3
# MAX_CHARS_PER_PAGE = 3000
# CONCURRENCY = 2   
# CANDIDATE_URLS = 6  


# _sem = asyncio.Semaphore(CONCURRENCY)


# async def _run_task(prompt,task):
#     search=await asyncio.to_thread(web_search,task["description"])
#     results= (search or {}).get("results",[])[:CANDIDATE_URLS]

#     pages=[]
#     errors = []

#     if search and not search.get("success") and search.get("error"):
#         errors.append(f"search -> {search['error']}")

#     for item in results:
#         if len(pages) >= MAX_PAGES_PER_TASK:
#             break

#         page=await asyncio.to_thread(read_webpage,item["url"])

#         if page and page.get("success"):
#             # ASSUMPTION: the reader returns the text under "content" (or "text").
#             text=page.get("content") or page.get("text") or ""

#             pages.append({
#                 "url": item["url"],
#                 "title": item.get("title", ""),
#                 "content": text[:MAX_CHARS_PER_PAGE],
#             })
#         else:
#             errors.append(f"{item['url']} -> {(page or {}).get('error', 'unknown')}")


#     if not pages:
#         print(f"[executor] {task['id']} query={task['description']!r} "
#               f"search_results={len(results)} errors={errors}")
#         return {
#             "task_id": task["id"],
#             "findings": [],
#             "gaps": f"No readable pages. Search returned {len(results)} results. "
#                     f"Read errors: {errors[:3]}",
#         }

#     context = [
#         {"role": "system", "content": prompt},
#         {"role": "user", "content": json.dumps({"task": task, "pages": pages})},
#     ]

#     async with _sem:                       # avoid bursts that hit the token limit
#         return await LLM_call(context, max_tokens=8192)


# async def task_executor(prompt,agent_state):
#     tasks=agent_state["plan"]

#     outcomes=await asyncio.gather(*[_run_task(prompt,t) for t in tasks],return_exceptions=True)

#     observations=[]
#     for task,out in zip(tasks,outcomes):
#         if isinstance(out,Exception):
#             out={"task_id": task["id"], "findings": [], "gaps": f"Execution error: {out}"}

            
        
#         observations.append(out)

#     return {
#         "tasks":tasks,
#         "observations":observations
#     }

#     # {
#     #     "tasks":tasks,
#     #     "observations":observations
#     # }
            



import asyncio
import json

from tools.registory import execute_tool
from services.ergo_llm import LLM_call


MAX_PAGES_PER_TASK = 3
MAX_CHARS_PER_PAGE = 5000
MAX_TOOL_CONTENT = 20000

CONCURRENCY = 2
CANDIDATE_URLS = 6


async def search_and_read(query, max_results=6):

    search = await execute_tool(
        "web_search",
        {
            "query": query,
            "max_results": max_results
        }
    )

    if not search.get("success"):
        return search

    results = search.get("results", [])[:CANDIDATE_URLS]

    pages = []
    errors = []

    for item in results:

        if len(pages) >= MAX_PAGES_PER_TASK:
            break

        url = item.get("url")

        if not url:
            continue

        page = await execute_tool(
            "read_webpage",
            {"url": url}
        )

        if page.get("success"):

            pages.append({
                "url": page.get("url", url),
                "title": item.get("title"),
                "content": page.get("content", "")[
                    :MAX_CHARS_PER_PAGE
                ]
            })

        else:

            errors.append({
                "url": url,
                "error": page.get("error")
            })

    return {
        "success": bool(pages),
        "query": query,
        "pages": pages,
        "errors": errors
    }


async def _run_task(prompt, task, sem):

    async with sem:

        task_id = task["id"]

        tool_name = task.get("tool", "web_search")

        arguments = task.get("arguments") or {
            "query": task["description"]
        }

        print(f"[Executor] Task: {task_id}")
        print(f"[Executor] Tool: {tool_name}")

        # 1. Execute the selected tool

        if tool_name == "web_search":

            result = await search_and_read(
                query=arguments["query"],
                max_results=arguments.get(
                    "max_results",
                    CANDIDATE_URLS
                )
            )

        else:

            result = await execute_tool(
                tool_name,
                arguments
            )

        # 2. Handle tool failure

        if not result or not result.get("success"):

            return {
                "task_id": task_id,
                "findings": [],
                "gaps": (result or {}).get(
                    "error",
                    "Tool returned no usable information"
                )
            }

        # 3. Prepare evidence

        evidence = json.dumps(
            result,
            ensure_ascii=False,
            default=str
        )[:MAX_TOOL_CONTENT]

        # 4. Prepare conversation

        context = [
            {
                "role": "system",
                "content": prompt
            },
            {
                "role": "user",
                "content": json.dumps({
                    "task": task,
                    "tool": tool_name,
                    "evidence": evidence
                }, ensure_ascii=False)
            }
        ]

        # 5. Analyze evidence using LLM

        observation = await LLM_call(
            context,
            max_tokens=4096
        )

        if isinstance(observation, str):
            observation = json.loads(observation)

        if not isinstance(observation, dict):
            raise ValueError("Invalid LLM observation")

        observation["task_id"] = task_id

        return observation


async def task_executor(prompt, agent_state):

    tasks = agent_state["plan"]

    sem = asyncio.Semaphore(CONCURRENCY)

    outcomes = await asyncio.gather(
        *[
            _run_task(prompt, task, sem)
            for task in tasks
        ],
        return_exceptions=True
    )

    observations = []

    for task, outcome in zip(tasks, outcomes):

        if isinstance(outcome, Exception):

            outcome = {
                "task_id": task["id"],
                "findings": [],
                "gaps": f"Execution error: {outcome}"
            }

        observations.append(outcome)

    return {
        "tasks": tasks,
        "observations": observations
    }