from agents.planner import generate_plan
from agents.executor import task_executor
from agents.evaluator import evaluation
from agents.reporter import make_report
from agents.prompt_manager import prompt_selector

from core.config import settings
import asyncio
from fastapi import APIRouter,Depends,HTTPException
from database.connection import get_db
from sqlalchemy.orm import Session
from schema.user_query import MessageCreate
import json
# from services.ai_service import LLM_call
from services.ergo_llm import LLM_call
# from services.openai_service import LLM_call



router=APIRouter()


@router.post("/chat")
async def autopromting(query: MessageCreate,
    db:Session=Depends(get_db)
    ):

    agent_state = {
        "user_query": query.content,

        "research_strategy": {},

        "objective": "",

        "information_still_needed": [],

        "plan": [],

        "plan_history": [],

        "current_task": None,

        "completed_tasks": [],

        "tool_results": [],

        "observations": [],

        "known_urls": [],

        "available_documents": [],

        "iteration": 0,

        "max_iterations": 4,

        "status": "initial",

        "evaluation": None,

        "termination_reason": None,

        "final_report": None
    }

    # formatted=[
    #     {"role":"system","content":system_prompt},
    #     {"role":"user","content":query.content}
    # ]
    sys_prompt = await prompt_selector(agent_state)
            
    try:
        # 1) objective
        agent_state["status"]="initial"
        
        out = await LLM_call([
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": query.content},
        ])
    
        

        agent_state["objective"] = out["objective"]

        while agent_state["iteration"]<agent_state["max_iterations"]:
            agent_state["iteration"]+=1
            
            agent_state["status"]="planning"
   

            

            if agent_state["status"]=="planning":
                prompt=await prompt_selector(agent_state)
                
                 
                plan=await generate_plan(prompt,agent_state)
                
                # print(plan)
                tasks = plan["tasks"]

                if not tasks:

                    agent_state["termination_reason"] = (
                        "Planner returned no executable tasks"
                    )

                    break

                agent_state["plan"] = tasks
                

                agent_state["plan_history"].extend(tasks)
            
                
                agent_state["status"]="execution"

                
            

            if agent_state["status"]=="execution":
                prompt=await prompt_selector(agent_state)
               
                executed=await task_executor(prompt,agent_state)
                
                # print(executed)

                agent_state["tool_results"].append({
                    "iteration": agent_state["iteration"],
                    "tasks": executed["tasks"],
                    "observations": executed["observations"]
                })

                for url in executed.get("discovered_urls", []):

                    if url not in agent_state["known_urls"]:

                        agent_state["known_urls"].append(url)


                agent_state["status"]="evaluation"

            if agent_state["status"]=="evaluation":
                prompt=await prompt_selector(agent_state)
                # response=evaluation(prompt,response["tasks"],response["observations"],agent_state)

                ev = await evaluation(prompt,
                                  executed["tasks"], executed["observations"], agent_state)
                agent_state["evaluation"] = ev
                # print(ev)
                
                for task_id in ev["tasks_completed"]:
                    if task_id not in agent_state["completed_tasks"]:
                        agent_state["completed_tasks"].append(task_id)


                agent_state["observations"].append(ev["combined_observation"])
                agent_state["information_still_needed"] = ev["information_needed"]

                if ev["loop_status"] == "finish":

                    agent_state["termination_reason"] = (
                        f"Evaluator returned: {ev['loop_status']}"
                    )

                    break

                if not ev["information_needed"]:

                    agent_state["termination_reason"] = (
                        "Evaluator identified no remaining gaps"
                    )

                    break
                
        agent_state["status"] = "final_report"
        prompt=await prompt_selector(agent_state)
        result = await make_report(prompt, agent_state)
        agent_state["final_report"] = result["report"]

        agent_state["status"] = "completed"
        return agent_state["final_report"]
     
            


    except Exception as exc:

        agent_state["status"] = "failed"

        

        raise HTTPException(
            status_code=500,
            detail="Research agent failed to complete the request."
        ) from exc