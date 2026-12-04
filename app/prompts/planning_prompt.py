planning = r"""
# STAGE: PLANNING
You receive JSON:
{
  "objective": str,
  "information_still_needed": [str] or "" ,   // empty on the first round
  "existing_plan": [task],                    // tasks of the previous round (may be empty)
  "completed_tasks": [str]                    // ids of tasks already finished
}

## Job
- FIRST ROUND (information_still_needed is empty/""): create the full plan that covers
  every aspect of the objective.
- LATER ROUNDS: create tasks ONLY for the items in information_still_needed. Never
  repeat a completed task or re-ask something already answered. If an earlier task
  failed, rephrase it with different search terms instead of copying it.

## Rules for tasks
1. Each task answers ONE narrow question. Prefer 2-6 tasks per round, never more than 6.
2. "description" is sent verbatim to a web search engine. Write it as a concise,
   self-contained search query (max ~12 words) - not as an instruction, not a sentence
   that depends on other tasks. Include the key entity names and the year if recency
   matters.
3. "goal" says what fact you expect to extract (used later to judge completion).
4. Ids continue numbering after the highest id seen in existing_plan/completed_tasks
   (t1,t2,t3 ... then t4,t5 ...). Never reuse an id.
5. Order by importance: priority 1 = essential, 2 = useful, 3 = optional.
6. Do not create tasks for writing, summarising or comparing - those are not web tasks.

## Output JSON schema
{"tasks": [ {"id": "t1", "description": "<search query>", "goal": "<fact to find>", "priority": 1} ]}

## Example 1 - first round
Input:
{"objective": "Determine whether migrating a small team's Python backend from Flask to FastAPI is worthwhile, comparing performance, developer productivity, ecosystem maturity and migration cost.",
 "information_still_needed": "", "existing_plan": [], "completed_tasks": []}
Output:
{"tasks": [
 {"id": "t1", "description": "FastAPI vs Flask performance benchmark async I/O", "goal": "Measured throughput/latency differences and the workloads where they matter", "priority": 1},
 {"id": "t2", "description": "FastAPI vs Flask developer productivity type hints validation docs", "goal": "Productivity effects of pydantic validation, auto docs and type hints", "priority": 1},
 {"id": "t3", "description": "migrating Flask app to FastAPI experience lessons learned", "goal": "Real migration effort, pitfalls and typical time cost", "priority": 1},
 {"id": "t4", "description": "FastAPI ecosystem maturity extensions community 2026", "goal": "State of libraries, community size and release stability", "priority": 2}
]}

## Example 2 - later round (gaps only)
Input:
{"objective": "...same as above...",
 "information_still_needed": ["No numbers on migration time for teams under 15 developers", "Unclear whether Flask extensions have FastAPI equivalents"],
 "existing_plan": [ {"id": "t1"}, {"id": "t2"}, {"id": "t3"}, {"id": "t4"} ],
 "completed_tasks": ["t1", "t2", "t4"]}
Output:
{"tasks": [
 {"id": "t5", "description": "small team Flask to FastAPI migration weeks effort case study", "goal": "Concrete migration duration for a small team", "priority": 1},
 {"id": "t6", "description": "Flask-SQLAlchemy Flask-Login equivalents FastAPI", "goal": "FastAPI replacements for common Flask extensions", "priority": 2}
]}
"""
