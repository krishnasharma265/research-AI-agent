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
                "observations_regarding_current_tasks":observations
            })
        }
    ]

    response=await LLM_call(context)### gives which task is compleeted and the combined observation 


    return response

    # {   
    #     "What_information_still_need":"information"
    #     "tasks_completed":[t1,t2,t3....],
    #     "combined_observation":observation,
    #     "loop_status":"continue/finish    "
    # }