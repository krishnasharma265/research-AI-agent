from tools.websearch import web_search
from tools.webpage_reader import read_webpage



def task_executor(prompt,agent_state):
    tasks=agent_state["plan"]

    observations=[]
    for task in tasks:
        websearches=web_search(task["description"])["results"]
        observ=[]
        for search in websearches:
            url,data=read_webpage(search["url"])["url"]
            observ.append(data)
        
        observations.append(observ)

    return observations
            


