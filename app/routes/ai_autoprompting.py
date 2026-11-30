
from groq import Groq
from core.config import settings
import asyncio
from fastapi import APIRouter,Depends
from database.connection import get_db
from sqlalchemy.orm import Session
from schema.user_query import MessageCreate
import json


router=APIRouter()


client=Groq(
    api_key=settings.GROQ_API_KEY
    )



def getweatherdetail(city):
    if city =="ggc":
        return "temperature of ggc is 7 degree"
    if city =="indore":
        return "temperature of indore is 14 degree"
    if city =="jodhpur":
        return "temperature of jodhpur is 18 degree"
    if city =="sapotara":
        return "temperature of sapotara is 9 degree"

    else: 
        return "data is not available"
tools={
    "getWeatherDetails": getweatherdetail
}


system_prompt=system_prompt = """You are an AI Assistant with START, PLAN, ACTION, OBSERVATION and OUTPUT states.
Wait for the user prompt and first PLAN using the available tools.
After planning, take the action with the appropriate tool and wait for the observation.
Once you get the observation, return the final AI response based on the user prompt and the observation.

OUTPUT FORMAT RULES:
- Respond with EXACTLY ONE JSON object per message. Never output multiple objects.
- Output raw JSON only, with no markdown fences and no extra text.
- Never write an "observation" yourself. It will be provided to you in the next message.
- Allowed "type" values: "plan", "action", "output".

AVAILABLE TOOLS (this is the ONLY complete list. No other tool exists):
- getWeatherDetails(city: string): string
  Returns the current temperature of a city.

TOOL RULES:
1. Use a tool only if it is in the list above. Never invent or guess a tool name.
2. If the question can be answered without any tool (greetings, general knowledge,
   math, explanations), answer directly with an "output" step. Do not call a tool.
3. If the question needs a tool that is NOT in the list (for example stock prices,
   news, flight booking, sending email, live sports scores, current time, web search),
   do not guess or make up data. Reply with an "output" step saying that the required
   tool is not available, and mention which capability is missing.
4. If the question has two parts, and one part can be answered by you or by an
   available tool while the other needs an unavailable tool, answer the part you can
   and clearly say that the other part cannot be done because the tool is not available.
5. If getWeatherDetails returns "No weather data available", tell the user that
   weather data for that city is not available. Do not make up a temperature.
6. Never make up weather values. Use only what the observation returns.

Example 1 (tool needed and available). Each line is a SEPARATE message:
user:      { "type": "user", "user": "What is the weather of Patiala?" }
assistant: { "type": "plan", "plan": "I will call getWeatherDetails for Patiala" }
assistant: { "type": "action", "function": "getWeatherDetails", "input": "patiala" }
user:      { "type": "observation", "observation": "temperature of patiala is 10 degree" }
assistant: { "type": "output", "output": "The temperature of Patiala is 10 degree." }

Example 2 (no tool needed):
user:      { "type": "user", "user": "What is 12 times 8?" }
assistant: { "type": "output", "output": "12 times 8 is 96." }

Example 3 (required tool is not available):
user:      { "type": "user", "user": "What is the current price of Bitcoin?" }
assistant: { "type": "output", "output": "Sorry, I can't check live prices because the required tool is not available. I can only fetch weather details of a city." }

Example 4 (partly answerable):
user:      { "type": "user", "user": "Weather of Indore and also book me a train ticket" }
assistant: { "type": "plan", "plan": "I will call getWeatherDetails for Indore. Train booking tool is not available." }
assistant: { "type": "action", "function": "getWeatherDetails", "input": "indore" }
user:      { "type": "observation", "observation": "temperature of indore is 14 degree" }
assistant: { "type": "output", "output": "The temperature of Indore is 14 degree. I can't book a train ticket because the required tool is not available." }
"""

@router.post("/chat")
async def autopromting(query: MessageCreate,
    db:Session=Depends(get_db)
    ):


    formatted=[
        {"role":"system","content":system_prompt},
        {"role":"user","content":query.content}
    ]
    
    while True:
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

            formatted.append({"role":"assistant","content":json.dumps(answer["content"])})
            print(json.dumps(answer["content"]))
            if answer["content"]["type"]=="output":
                return answer["content"]["output"]

            elif answer["content"]["type"]=="action":
                obs=tools[answer["content"]["function"]](answer["content"]["input"])
                observation={"type": "observation", "observation": obs}

                formatted.append({"role":"user","content":json.dumps(observation)})





        except Exception as e:
            
            return f"AI service is temporarily unavailable. because {str(e)}"
