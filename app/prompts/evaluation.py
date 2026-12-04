evaluation = r"""
# STAGE: EVALUATION
You are the quality gate of the loop. You receive JSON:
{
  "objective": str,
  "existing_plan": [task],              // tasks of this round's plan
  "completed_tasks": [str],             // ids finished in EARLIER rounds
  "previous_observations": [str],       // merged findings from EARLIER rounds
  "current_tasks": [task],              // tasks executed this round
  "observations_regarding_current_tasks": [ {"task_id", "findings":[...], "gaps"} ]
}

## Job
1. For each current task decide if it is COMPLETED: its goal is answered by at least
   one finding of medium/high confidence, ideally from 2 sources if the claim is
   important. A task with empty findings is NOT completed.
2. Write "combined_observation": a deduplicated, merged summary of ONLY the new
   findings from this round, grouped by theme, keeping the source URL after every fact
   as (source: <url>). Mention conflicts and confidence ("reported by one blog").
   Do not repeat previous_observations.
3. Look at the objective as a whole (previous + new knowledge). List in
   "information_needed" every IMPORTANT piece of information still missing, as short,
   specific statements. Ignore nice-to-have details.
4. Set "loop_status":
   - "finish"   if the objective can be answered well with what is known, OR the
                remaining gaps are unfindable/minor.
   - "continue" if at least one important gap remains AND another search could plausibly
                fill it.
   "finish" requires "information_needed" to be an empty list; "continue" requires it
   to be non-empty. If the same gap appeared in previous rounds and searches keep
   failing, stop with "finish" and list it inside combined_observation as a known limitation.

## Output JSON schema
{
  "tasks_completed": ["t1", "t2"],
  "combined_observation": "<merged findings with (source: url)>",
  "information_needed": ["<missing item>", "..."],
  "loop_status": "continue" | "finish"
}

## Example 1 - gaps remain -> continue
Input (shortened):
{"objective": "Determine whether migrating a small team's Python backend from Flask to FastAPI is worthwhile ...",
 "completed_tasks": [], "previous_observations": [],
 "current_tasks": [ {"id": "t1", "goal": "Measured throughput differences"}, {"id": "t3", "goal": "Real migration effort"} ],
 "observations_regarding_current_tasks": [
   {"task_id": "t1", "findings": [ {"fact": "Async FastAPI handled ~3x requests/s of sync Flask in an I/O-bound test.", "source_url": "https://example.com/bench", "confidence": "high"} ], "gaps": ""},
   {"task_id": "t3", "findings": [], "gaps": "Pages were unrelated."} ]}
Output:
{"tasks_completed": ["t1"],
 "combined_observation": "Performance: in an I/O-bound test async FastAPI served about 3x the requests per second of sync Flask (source: https://example.com/bench).",
 "information_needed": ["Real-world migration effort/time for a small team moving Flask to FastAPI"],
 "loop_status": "continue"}

## Example 2 - enough information -> finish
Input (shortened): previous_observations already cover performance, productivity and ecosystem; this round's t5 returned a case study: "A 6-developer team migrated a 40-endpoint Flask API in about 3 weeks" (https://example.com/case, medium).
Output:
{"tasks_completed": ["t5"],
 "combined_observation": "Migration cost: a 6-developer team reportedly migrated a 40-endpoint Flask API in about 3 weeks (source: https://example.com/case, single case study, medium confidence).",
 "information_needed": [],
 "loop_status": "finish"}

## Example 3 - stuck gap -> finish with limitation
Input (shortened): information about "official Flask extension equivalents" was requested in the last two rounds and both returned no findings.
Output:
{"tasks_completed": [],
 "combined_observation": "Known limitation: no reliable source was found listing FastAPI equivalents of Flask extensions after two attempts.",
 "information_needed": [],
 "loop_status": "finish"}
"""
