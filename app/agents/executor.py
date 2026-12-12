import asyncio
import json
from urllib.parse import urlsplit

from tools.registory import execute_tool
from services.ergo_llm import LLM_call

CONCURRENCY = 2
MAX_TOOL_CONTENT = 20000


def collect_urls(result):
    candidates = list(result.get('discovered_urls') or [])

    candidates.append(result.get('url'))
    
    for key in ('results', 'pages'):
        candidates.extend(item.get('url') for item in result.get(key, []) if isinstance(item, dict))
    urls = []
    for url in candidates:
        if not isinstance(url, str):
            continue
        try:
            parsed = urlsplit(url)
            if parsed.scheme in ('http', 'https') and parsed.hostname and url not in urls:
                urls.append(url)
        except ValueError:
            continue
    return urls


def prepare_evidence(result):
    # Preserve valid JSON; shrink text and then drop trailing records if necessary.
    data = json.loads(json.dumps(result, ensure_ascii=False, default=str))
    def encode():
        return json.dumps(data, ensure_ascii=False)
    if len(encode()) <= MAX_TOOL_CONTENT:
        return encode()
    data['truncated'] = True
    data.pop('discovered_urls', None)
    records = [data] + [item for key in ('pages', 'results') for item in data.get(key, []) if isinstance(item, dict)]
    while len(encode()) > MAX_TOOL_CONTENT:
        fields = [(record, key) for record in records for key in ('content', 'snippet') if isinstance(record.get(key), str) and record[key]]
        if not fields:
            break
        record, key = max(fields, key=lambda pair: len(pair[0][pair[1]]))
        record[key] = record[key][:len(record[key]) // 2]
    for key in ('errors', 'results', 'pages'):
        while len(encode()) > MAX_TOOL_CONTENT and data.get(key):
            data[key].pop()
    if len(encode()) > MAX_TOOL_CONTENT:
        return json.dumps({'success': False, 'truncated': True, 'error': 'Evidence metadata exceeds input limit'})
    return encode()


async def _run_task(prompt, task, sem):
    async with sem:
        task_id = task['id']
        urls = []
        try:
            tool_name = task['tool']
            result = await execute_tool(tool_name, task.get('arguments', {}))
            result = result or {}
            urls = collect_urls(result)
            if not result.get('success'):
                return {'task_id': task_id, 'findings': [], 'gaps': result.get('error') or 'Tool returned no usable information'}, urls
            context = [
                {'role': 'system', 'content': prompt},
                {'role': 'user', 'content': json.dumps({'task': task, 'tool': tool_name, 'evidence': prepare_evidence(result)}, ensure_ascii=False)}
            ]
            observation = await LLM_call(context, max_tokens=4096)
            if isinstance(observation, str):
                observation = json.loads(observation)
            if not isinstance(observation, dict) or not isinstance(observation.get('findings'), list) or not isinstance(observation.get('gaps'), str):
                raise ValueError('Invalid LLM observation')
            observation['task_id'] = task_id
            return observation, urls
        except Exception as exc:
            return {'task_id': task_id, 'findings': [], 'gaps': f'Execution error: {exc}'}, urls


async def task_executor(prompt, agent_state):
    tasks = agent_state['plan']
    sem = asyncio.Semaphore(CONCURRENCY)
    outcomes = await asyncio.gather(*(_run_task(prompt, task, sem) for task in tasks))
    observations = [observation for observation, _ in outcomes]
    discovered_urls = list(dict.fromkeys(url for _, urls in outcomes for url in urls))
    known_urls = list(dict.fromkeys([*agent_state.get('known_urls', []), *discovered_urls]))
    return {'tasks': tasks, 'observations': observations,
            'discovered_urls': discovered_urls, 'known_urls': known_urls}
