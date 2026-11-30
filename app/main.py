from database.connection import db_init
from fastapi import FastAPI
from routes import ai_autoprompting


db_init()
app=FastAPI()

app.include_router(ai_autoprompting.router)
