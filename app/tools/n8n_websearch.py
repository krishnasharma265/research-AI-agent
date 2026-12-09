import requests

URL = "http://localhost:5678/webhook/75629ec3-7092-4882-b733-f5e7469a97ca"


def n8n_web_search(message: dict):

    try:
        response = requests.post(
            URL,
            json=message,
            timeout=120
        )

        response.raise_for_status()

        try:
            data = response.json()

        except ValueError:
            data = response.text

        return {
            "success": True,
            "data": data
        }

    except requests.RequestException as e:

        return {
            "success": False,
            "error": str(e)
        }