from ddgs import DDGS


def web_search(query:str,max_results:int=5):
    if not query.strip():
        return {
            "success": False,
            "error": "search query cannot be empty "
        }

    try:
        search_results=DDGS().text(
            query.strip(),max_results=max_results,backend="google"
        )

        results=[]

        for result in search_results:

            results.append(
                {
                    "title":result.get("title"),
                    "url":result.get("href"),
                    "snippet":result.get("body")
                }
            )

        return {
            "success": True,
            "query":query,
            "total_results":len(results),
            "results": results
        }

    except Exception as e:

        return {
            "success": False,
            "error": str(e)
        }