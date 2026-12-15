import asyncio
import json
import time

from agents.planner import generate_plan
from prompts.planning_prompt import planning


async def main():

    query = (
        "Design a production-grade backend architecture "
        "capable of supporting one million concurrent "
        "WebSocket connections."
    )

    agent_state = {
        "user_query": query,
        "research_strategy": {},
        "objective": query,
        "information_still_needed": [],
        "plan": [],
        "plan_history": [],
        "current_task": None,
        "completed_tasks": [],
        "tool_results": [],
        "observations": [],
        "known_urls": [],
        "available_documents": [],
        "iteration": 1,
        "max_iterations": 4,
        "status": "planning",
        "evaluation": None,
        "termination_reason": None,
        "final_report": None
    }

    start = time.perf_counter()

    result = await generate_plan(
        planning,
        agent_state
    )

    elapsed = time.perf_counter() - start

    print("\n========== RESEARCH STRATEGY ==========\n")

    print(json.dumps(
        agent_state["research_strategy"],
        indent=4,
        ensure_ascii=False
    ))

    print("\n========== GENERATED PLAN ==========\n")

    print(json.dumps(
        result,
        indent=4,
        ensure_ascii=False
    ))

    print("\n========== METRICS ==========\n")

    print(f"Total tasks: {len(result['tasks'])}")
    print(f"Execution time: {elapsed:.2f} seconds")


if __name__ == "__main__":
    asyncio.run(main())