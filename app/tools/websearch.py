from ddgs import DDGS


def web_search(query: str, max_results: int = 5) -> dict:
    try:
        results = DDGS().text(query, max_results=min(max(1, max_results), 20))
        return {'success': True, 'results': [
            {'title': r.get('title'), 'url': r.get('href'), 'snippet': r.get('body')}
            for r in results]}
    except Exception as exc:
        return {'success': False, 'results': [], 'error': str(exc)}
