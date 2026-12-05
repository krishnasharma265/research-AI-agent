# from services.ai_service import LLM_call
from services.ergo_llm import LLM_call
import json

async def make_report(prompt,agent_state):
    
    context = [
        {
            "role": "system",
            "content": prompt
        },
        {
            "role": "user",
            "content": json.dumps({
                "objective": agent_state["objective"],
                "observations": agent_state["observations"]
                
                
            })
        }
    ]

    response=await LLM_call(context)  ## return final report on the basis of objective and observations
    return response
    
    
    # {"report": "<markdown>"}
