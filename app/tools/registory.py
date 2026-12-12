import asyncio
import inspect

from tools.websearch import web_search
from tools.webpage_reader import read_webpage
from tools.website_crawler import crawl_website
from tools.document_reader import read_document

TOOLS = {
    "web_search": web_search,
    "read_webpage": read_webpage,
    "crawl_website": crawl_website,
    "read_document": read_document
}

TOOL_SCHEMAS = [
    {
        "name": "web_search",

        "description": (
            "Discover relevant webpages, documentation, "
            "research papers, repositories and public information. "
            "Use when relevant source URLs are unknown. "
            "Returns search results and reads up to three relevant webpages."
        ),

        "arguments": {
            "query": {
                "type": "string",
                "description": "Concise and specific search query",
                "required": True
            },
            "max_results": {
                "type": "integer",
                "description": "Maximum search results",
                "required": False,
                "default": 6,
                "minimum": 1,
                "maximum": 20
            }
        }
    },

    {
        "name": "read_webpage",

        "description": (
            "Extract textual content from a specific webpage. "
            "Use when a relevant URL is already known. "
            "Supports JavaScript-rendered webpages."
        ),

        "arguments": {
            "url": {
                "type": "string",
                "description": "Known webpage URL",
                "required": True
            }
        }
    },

    {
        "name": "crawl_website",

        "description": (
            "Crawl multiple related webpages within a website. "
            "Use for documentation, knowledge bases and websites "
            "where required information spans multiple pages. "
            "Avoid using it when a single webpage is sufficient."
        ),

        "arguments": {
            "url": {
                "type": "string",
                "description": "Known starting URL",
                "required": True
            },
            "max_pages": {
                "type": "integer",
                "description": "Maximum pages to collect",
                "required": False,
                "default": 5,
                "minimum": 1,
                "maximum": 30
            },
            "max_depth": {
                "type": "integer",
                "description": "Maximum crawling depth",
                "required": False,
                "default": 1,
                "minimum": 1,
                "maximum": 3
            }
        }
    },

    {
        "name": "read_document",

        "description": (
            "Extract structured textual content from an available "
            "local document using Docling. "
            "Use for uploaded PDFs, DOCX and other supported documents. "
            "Only use file paths supplied in available_documents."
        ),

        "arguments": {
            "file_path": {
                "type": "string",
                "description": "Authorized local document path",
                "required": True
            }
        }
    }
]

def get_tool_schemas():
    return TOOL_SCHEMAS

async def execute_tool(tool_name: str, arguments: dict):

    tool = TOOLS.get(tool_name)

    if tool is None:
        return {
            "success": False,
            "error": f"Unknown tool: {tool_name}"
        }

    try:
        # Do not let the planner override the upload directory.
        if tool_name == "read_document":
            arguments = {
                "file_path": arguments["file_path"]
            }

        if inspect.iscoroutinefunction(tool):

            return await tool(**arguments)

        return await asyncio.to_thread(
            tool,
            **arguments
        )

    except Exception as exc:

        return {
            "success": False,
            "error": str(exc)
        }