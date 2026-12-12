from services.ergo_llm import LLM_call
import json


async def evaluation(prompt, tasks, observations, agent_state):

    current_iteration = agent_state["iteration"]

    # 1. Collect previous evidence

    previous_evidence = [
        observation
        for result in agent_state.get("tool_results", [])
        if result.get("iteration", 0) < current_iteration
        for observation in result.get("observations", [])
    ]

    # 2. Prepare evaluator context

    context = [
        {
            "role": "system",
            "content": prompt
        },
        {
            "role": "user",
            "content": json.dumps({

                "objective": agent_state["objective"],

                "research_strategy": agent_state.get(
                    "research_strategy", {}
                ),

                "existing_plan": agent_state["plan_history"],

                "completed_tasks": agent_state["completed_tasks"],

                "previous_observations": agent_state["observations"],

                "previous_evidence": previous_evidence,

                "current_tasks": tasks,

                "observations_regarding_current_tasks": observations,

                "known_urls": agent_state.get(
                    "known_urls", []
                ),

                "previous_information_needed": agent_state.get(
                    "information_still_needed", []
                ),

                "iteration": current_iteration,

                "max_iterations": agent_state["max_iterations"]

            }, ensure_ascii=False)
        }
    ]

    # 3. Evaluate evidence

    response = await LLM_call(context)

    if isinstance(response, str):
        response = json.loads(response)

    if not isinstance(response, dict):
        raise ValueError("Invalid evaluator response")

    # 4. Validate required fields

    required_fields = {
        "tasks_completed": list,
        "combined_observation": str,
        "information_needed": list,
        "loop_status": str
    }

    for field, expected_type in required_fields.items():

        if field not in response:
            raise ValueError(
                f"Evaluator response missing field: {field}"
            )

        if not isinstance(response[field], expected_type):
            raise ValueError(
                f"Invalid type for field: {field}"
            )

    if response["loop_status"] not in ["continue", "finish"]:
        raise ValueError("Invalid loop status")

    # 5. Validate completed tasks

    valid_task_ids = {
        task["id"]
        for task in tasks
    }

    tasks_with_findings = {
        observation["task_id"]
        for observation in observations
        if observation.get("task_id")
        and observation.get("findings")
    }

    response["tasks_completed"] = list(dict.fromkeys(
        task_id
        for task_id in response["tasks_completed"]
        if isinstance(task_id, str)
        and task_id in valid_task_ids
        and task_id in tasks_with_findings
    ))

    # 6. Validate and deduplicate information gaps

    if any(
        not isinstance(gap, str)
        for gap in response["information_needed"]
    ):
        raise ValueError("Invalid information gap")

    response["information_needed"] = list(dict.fromkeys(
        gap.strip()
        for gap in response["information_needed"]
        if gap.strip()
    ))

    # 7. Ensure consistent termination decision

    response["loop_status"] = (
        "continue"
        if response["information_needed"]
        else "finish"
    )

    return response