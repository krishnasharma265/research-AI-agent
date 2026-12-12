import json

from services.ergo_llm import LLM_call


async def make_report(prompt, agent_state):

    # 1. Collect original evidence from every iteration

    evidence = [
        observation
        for result in agent_state.get("tool_results", [])
        for observation in result.get("observations", [])
    ]

    # 2. Prepare reporter context

    payload = {

        "user_query": agent_state.get(
            "user_query",
            agent_state["objective"]
        ),

        "objective": agent_state["objective"],

        "research_strategy": agent_state.get(
            "research_strategy", {}
        ),

        "observations": agent_state.get(
            "observations", []
        ),

        "evidence": evidence,

        "information_still_needed": agent_state.get(
            "information_still_needed", []
        ),

        "termination_reason": agent_state.get(
            "termination_reason"
        )
    }

    context = [
        {
            "role": "system",
            "content": prompt
        },
        {
            "role": "user",
            "content": json.dumps(
                payload,
                ensure_ascii=False
            )
        }
    ]

    # 3. Generate final report

    response = await LLM_call(
        context,
        max_tokens=8192
    )

    # 4. Parse response

    if isinstance(response, str):
        response = json.loads(response)

    # 5. Validate response

    if not isinstance(response, dict):
        raise ValueError("Invalid reporter response")

    if "report" not in response:
        raise ValueError("Reporter response missing report")

    if not isinstance(response["report"], str):
        raise ValueError("Invalid report format")

    if not response["report"].strip():
        raise ValueError("Reporter returned empty report")

    return {
        "report": response["report"].strip()
    }