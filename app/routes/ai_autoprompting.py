from agents.planner import generate_plan
from agents.executor import task_executor
from agents.evaluator import evaluation
from agents.reporter import make_report
from agents.prompt_manager import prompt_selector

from core.config import settings
import asyncio
from fastapi import APIRouter,Depends
from database.connection import get_db
from sqlalchemy.orm import Session
from schema.user_query import MessageCreate
import json
from services.ai_service import LLM_call
from basic.app.agents.reporter import make_report


router=APIRouter()


@router.post("/chat")
async def autopromting(query: MessageCreate,
    db:Session=Depends(get_db)
    ):

    agent_state={
        "objective": "",

        "information_still_needed":"",

        "plan": [],

        "current_task": None,

        "completed_tasks": [],

        "tool_results": [],

        "observations": [],

        "iteration": 0,

        "max_iterations": 15,

        "status": "initial",

        "evaluation": None,

        "final_report": None
    }

    # formatted=[
    #     {"role":"system","content":system_prompt},
    #     {"role":"user","content":query.content}
    # ]
    
    while agent_state["iteration"]<agent_state["max_iterations"]:
        try:
            
            # formatted.append({"role":"assistant","content":json.dumps(answer["content"])})
            # print(json.dumps(answer["content"]))
            prompt=prompt_selector(agent_state["status"])

            if agent_state["status"]=="initial":
                formatted=[{"role":"system","content":prompt},{"role":"user","content":query.content}]
                objective =await LLM_call(formatted)["objective"]
                agent_state["objective"]=objective
                agent_state["status"]="planning"

            if agent_state["status"]=="planning":
                prompt=prompt_selector(agent_state["status"])
                response=generate_plan(prompt,agent_state)

                agent_state["plan"]=[]

                for task in response:
                    agent_state["plan"].append(task)
                
                agent_state["status"]="execution"
            

            if agent_state["status"]=="execution":
                prompt=prompt_selector(agent_state["status"])

                response=task_executor(prompt,agent_state)
                agent_state["status"]="evaluation"

            if agent_state["status"]=="evaluation":
                prompt=prompt_selector(agent_state["status"])
                response=evaluation(prompt,response["tasks"],response["observations"],agent_state)

                agent_state["completed_tasks"]=response["tasks_completed"]
                agent_state["observations"].append(response["combined_observation"])

                agent_state["information_still_needed"]=response["information_needed"]

                
                agent_state["status"]=response["loop_status"]

            if agent_state["status"]=="continue":

                agent_state["status"]="planning"
        
            else:
                # final report 
                prompt=prompt_selector("final_report")
                report=make_report(prompt,agent_state)
                agent_state["final_report"]=report["report"]
                return agent_state["final_report"]

            agent_state["iteration"]+=1

     
            
            

        except Exception as e:
            
            return f"AI service is temporarily unavailable. because {str(e)}"
