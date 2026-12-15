import json
from datetime import date

from services.ergo_llm import LLM_call
from tools.registory import get_tool_schemas
from prompts.strategy_prompt import strategy
from workflows.registory import get_workflow_schemas, load_workflow, WORKFLOWS

MAX_TASKS_PER_PLAN = 6


def as_object(value):
    if isinstance(value, str):
        value = json.loads(value)
    if not isinstance(value, dict):
        raise ValueError('Expected a JSON object')
    return value


async def select_strategy(objective):
    result = as_object(await LLM_call([
        {'role': 'system', 'content': strategy},
        {'role': 'user', 'content': json.dumps({
            'objective': objective,
            'available_workflows': get_workflow_schemas(),
        }, ensure_ascii=False)},
    ], max_tokens=2048))
    if result.get('workflow') not in WORKFLOWS:
        raise ValueError('Unknown selected workflow')
    for key in ('requirements', 'constraints'):
        if not isinstance(result.get(key), list) or not all(
            isinstance(x, str) and x.strip() for x in result[key]
        ):
            raise ValueError(f'Invalid strategy {key}')
    if not result['requirements']:
        raise ValueError('Strategy has no requirements')
    return result


def validate_plan(response, history, completed, schemas, documents):
    tasks = response.get('tasks')
    if not isinstance(tasks, list) or len(tasks) > MAX_TASKS_PER_PLAN:
        raise ValueError('Invalid task list or task limit exceeded')
    tools = {item['name']: item['arguments'] for item in schemas}
    used_ids = {t['id'] for t in history} | set(completed)
    highest = max((int(i[1:]) for i in used_ids if isinstance(i, str) and i.startswith('t') and i[1:].isdigit()), default=0)
    signatures = set()
    for task in tasks:
        if not isinstance(task, dict) or set(task) != {'id','description','goal','priority','tool','arguments'}:
            raise ValueError('Invalid task fields')
        for key in ('description', 'goal'):
            if not isinstance(task[key], str) or not task[key].strip():
                raise ValueError(f'Invalid {key}')
        if type(task['priority']) is not int or task['priority'] not in (1, 2, 3):
            raise ValueError('Invalid priority')
        if task['tool'] not in tools or not isinstance(task['arguments'], dict):
            raise ValueError('Invalid tool or arguments')
        spec = tools[task['tool']]
        args = task['arguments']
        if set(args) - set(spec):
            raise ValueError('Unsupported tool argument')
        for key, rule in spec.items():
            if key not in args:
                if rule.get('required'):
                    raise ValueError(f'Missing argument: {key}')
                continue
            value = args[key]
            if rule['type'] == 'string' and (not isinstance(value, str) or not value.strip()):
                raise ValueError(f'Invalid string: {key}')
            if rule['type'] == 'integer' and (type(value) is not int or not rule.get('minimum', value) <= value <= rule.get('maximum', value)):
                raise ValueError(f'Invalid integer: {key}')
        if task['tool'] == 'read_document' and args['file_path'] not in documents:
            raise ValueError('Document not available to this session')
        signature = (task['tool'], json.dumps(args, sort_keys=True))
        if signature in signatures:
            raise ValueError('Duplicate tool call in plan')
        signatures.add(signature)
    # IDs are assigned deterministically, not trusted to the model.
    tasks.sort(key=lambda t: t['priority'])
    for index, task in enumerate(tasks, highest + 1):
        task['id'] = f't{index}'
    return {'tasks': tasks}


async def generate_plan(prompt, agent_state):
    history = agent_state.get('plan_history') or agent_state.get('plan', [])
    completed = agent_state.get('completed_tasks', [])
    gaps = agent_state.get('information_still_needed', [])
    if (history or completed) and not gaps:
        return {'tasks': []}

    if not agent_state["research_strategy"] :
        agent_state['research_strategy'] = await select_strategy(agent_state['objective'])
    selected = agent_state["research_strategy"]
    
    schemas = get_tool_schemas()
    documents = agent_state.get('available_documents', [])
    context = [
        {'role': 'system', 'content': prompt + '\n\n# SELECTED WORKFLOW\n' + load_workflow(selected['workflow'])},
        {'role': 'user', 'content': json.dumps({
            'objective': agent_state['objective'],
            'research_strategy': selected,
            'current_date': date.today().isoformat(),
            'information_still_needed': gaps,
            'existing_plan': history,
            'completed_tasks': completed,
            'available_tools': schemas,
            'known_urls': agent_state.get('known_urls', []),
            'available_documents': documents,
        }, ensure_ascii=False)},
    ]
    
    response = as_object(await LLM_call(context))

    x= validate_plan(response, history, completed, schemas, documents)
    
    return x

