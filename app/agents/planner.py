from services.ai_service import LLM_call
import json



def generate_plan(prompt,agent_state):
    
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
                "completed_tasks": agent_state["completed_tasks"]
            })
        }
    ]

    response_plan=await LLM_call(context)## give  plan(tasks)  [] list format

    return response_plan

    

    

