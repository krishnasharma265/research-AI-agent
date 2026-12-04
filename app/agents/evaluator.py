from services.ai_service import LLM_call
import json

def evaluation(prompt,observations,agent_state):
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
                "observations_regarding_existing_plan_tasks":observations
            })
        }
    ]

    response=await LLM_call(context)### gives which task is compleeted and the combined observation 


    return response

    # {
    #     "tasks_completed":[t1,t2,t3....],
    #     "combined_observation":observation,
    #     "loop_status":"continue/ends"
    # }