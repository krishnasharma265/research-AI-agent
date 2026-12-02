from groq import Groq
from core.config import settings
import asyncio
import json

client=Groq(
    api_key=settings.GROQ_API_KEY
    )

async def LLM_call(formatted):
    try:
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            lambda: client.chat.completions.create(
                model="openai/gpt-oss-120b",
                messages=formatted,
                max_tokens=1024,
                temperature=0.7,
            )
        )

        answer={
            "content":json.loads(response.choices[0].message.content) ,
            "prompt_tokens":response.usage.prompt_tokens,
            "output_tokens":response.usage.completion_tokens,
            "total_tokens":response.usage.total_tokens
            }
        
        return answer["content"]
        

    except Exception as e:
                
        return f"AI service is temporarily unavailable. because {str(e)}"
