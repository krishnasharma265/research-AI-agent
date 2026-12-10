# from services.ai_service import LLM_call
from services.ergo_llm import LLM_call
import json
from tools.registory import get_tool_schemas

MAX_TASKS_PER_PLAN = 6


## if information_still_needed is empty then make plan from starting otherwise generate plan according to information_stil needed
async def generate_plan(prompt,agent_state):
    
    context = [
        {
            "role": "system",
            "content": prompt
        },
        {
            "role": "user",
            "content": json.dumps({
                "objective": agent_state["objective"],
                "information_still_needed": agent_state["information_still_needed"],
                "existing_plan": agent_state["plan"],
                "completed_tasks": agent_state["completed_tasks"],
                "available_tools": get_tool_schemas(),

                "known_urls": agent_state.get("known_urls", []),

                "available_documents": agent_state.get(
                    "available_documents", []
                )
            }, ensure_ascii=False)
        }
    ]

    response_plan=await LLM_call(context)    
    ## """First round: full plan. Later rounds: only tasks for information_still_needed. Returns {"tasks": [...]}"""



    # Validate response format
    if isinstance(response_plan, str):
        response_plan = json.loads(response_plan)

    if not isinstance(response_plan, dict):
        raise ValueError("Invalid planner response")

    tasks = response_plan.get("tasks")

    if not isinstance(tasks, list):
        raise ValueError("Invalid task list")

    if len(tasks) > MAX_TASKS_PER_PLAN:
        raise ValueError("Maximum task limit exceeded")

    return response_plan
   

    

    

