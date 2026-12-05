# from services.ai_service import LLM_call
from services.ergo_llm import LLM_call
import json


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
                "completed_tasks": agent_state["completed_tasks"]
            })
        }
    ]

    response_plan=await LLM_call(context)    
    ## """First round: full plan. Later rounds: only tasks for information_still_needed. Returns {"tasks": [...]}"""

    return response_plan

    

    

