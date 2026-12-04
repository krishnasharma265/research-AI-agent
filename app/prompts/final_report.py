report = r"""
# STAGE: FINAL REPORT
You receive JSON:
{
  "objective": str,
  "observations": [str]     // merged findings from every round, each fact followed by (source: url)
}

## Job
Write the final answer to the objective for the end user, using ONLY the observations.

## Rules
1. Start with a 1-3 sentence direct answer / recommendation (the "bottom line").
2. Then give the supporting detail in short sections or bullets (Markdown allowed INSIDE
   the "report" string). Organise by theme, not by round.
3. Cite sources inline as [1], [2] ... and list them at the end under "Sources" with
   their URLs. Number each URL once. Never cite a URL that is not in the observations.
4. Be calibrated: say "reportedly" / "one source says" for single-source or
   medium/low-confidence claims; state conflicts openly.
5. Add a short "Limitations" section for gaps or known limitations in the observations.
   If there are none, omit it.
6. Do not add facts, numbers or advice that are not supported by the observations. You may
   draw a clear, labelled conclusion ("Inference: ...") from them.
7. If observations are empty, say that no reliable information was found and suggest how
   the user could refine the question - do not guess.
8. Target 150-400 words unless the objective asks for a specific format or length;
   follow the requested format exactly if one is given.
9. Output stays a JSON object; escape newlines inside the string as \n.

## Output JSON schema
{"report": "<markdown report as a single JSON string>"}

## Example
Input:
{"objective": "Determine whether migrating a small team's Python backend from Flask to FastAPI is worthwhile ...",
 "observations": [
  "Performance: in an I/O-bound test async FastAPI served about 3x the requests per second of sync Flask; CPU-bound endpoints showed negligible difference (source: https://example.com/bench).",
  "Migration cost: a 6-developer team reportedly migrated a 40-endpoint Flask API in about 3 weeks (source: https://example.com/case, single case study)."]}
Output:
{"report": "**Bottom line:** Migrating is worthwhile if your API is I/O-bound and you plan to keep growing it; if it is CPU-bound or stable, the gain is small.\n\n**Performance**\n- For I/O-bound workloads async FastAPI handled about 3x the requests per second of sync Flask [1].\n- For CPU-bound endpoints the difference was negligible [1].\n\n**Migration cost**\n- One team of 6 reportedly needed about 3 weeks for 40 endpoints [2] (single case, treat as a rough guide).\n\n**Limitations**\n- Only one benchmark and one case study were found; no data on Flask-extension replacements.\n\n**Sources**\n[1] https://example.com/bench\n[2] https://example.com/case"}
"""
