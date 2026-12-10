# from services.ai_service import LLM_call
from services.ergo_llm import LLM_call
import json

async def evaluation(prompt,tasks,observations,agent_state):
    context = [
        {
            "role": "system",
            "content": prompt
        },
        {
            "role": "user",
            "content": json.dumps({
                "objective": agent_state["objective"],
                "existing_plan": agent_state["plan"],
                "completed_tasks": agent_state["completed_tasks"],
                "previous_observations":agent_state["observations"],
                "current_tasks":tasks,
                "observations_regarding_current_tasks":observations,
                "known_urls": agent_state.get("known_urls", []),

                "iteration": agent_state["iteration"],

                "max_iterations": agent_state["max_iterations"]
            }, ensure_ascii=False)
        }
    ]

    response=await LLM_call(context)### gives which task is compleeted and the combined observation 

    required_fields = [
        "tasks_completed",
        "combined_observation",
        "information_needed",
        "loop_status"
    ]

    for field in required_fields:
        if field not in response:
            raise ValueError(
                f"Evaluator response missing field: {field}"
            )

    if not isinstance(response["tasks_completed"], list):
        raise ValueError("Invalid completed tasks")

    if not isinstance(response["information_needed"], list):
        raise ValueError("Invalid information_needed")

    if not isinstance(response["combined_observation"], str):
        raise ValueError("Invalid combined observation")

    if response["loop_status"] not in ["continue", "finish"]:
        raise ValueError("Invalid loop status")

    # Validate completed task IDs
    valid_task_ids = {task["id"] for task in tasks}

    response["tasks_completed"] = [
        task_id
        for task_id in response["tasks_completed"]
        if task_id in valid_task_ids
    ]

    # Ensure consistent termination decision
    response["loop_status"] = (
        "continue" if response["information_needed"]
        else "finish"
    )

    return response
    

    # {   
    #     "What_information_still_need":"information"
    #     "tasks_completed":[t1,t2,t3....],
    #     "combined_observation":observation,
    #     "loop_status":"continue/finish    "
    # }