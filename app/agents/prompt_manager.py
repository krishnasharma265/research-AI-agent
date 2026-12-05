
from prompts.system_prompt import system,objective
from prompts.planning_prompt import planning
from prompts.execution import execution
from prompts.evaluation import evaluation
from prompts.final_report import report


SEP = "\n\n" + "=" * 60 + "\n\n"

get_prompt = {
    "initial": system + SEP + objective,
    "planning": system + SEP + planning,
    "execution": system + SEP + execution,
    "evaluation": system + SEP + evaluation,
    "final_report": system + SEP + report,
}

async def prompt_selector(agent_state):
    if agent_state["status"] not in get_prompt:
        raise ValueError(f"Unknown stage '{status}'. Valid: {list(PROMPTS)}")

    prompt=get_prompt[agent_state["status"]]
   
    return prompt


