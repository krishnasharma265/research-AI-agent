
from prompts.system_prompt import system
from prompts.planning_prompt import planning
from prompts.execution import execution
from prompts.evaluation import evaluation
from prompts.final_report import report


get_prompt={
    "initial":system,
    "planning":system+planning,
    "execution":system+execution,
    "evaluation":system+evaluation,
    "final_report":system+report
}


def prompt_selector(agent_state):

    prompt=get_prompt(agent_state["status"])

    return prompt


