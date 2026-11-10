import datetime
import logging
from typing import Annotated

from dotenv import load_dotenv
from fastapi import FastAPI, Form, Response
from fastapi.middleware.cors import CORSMiddleware

from db import db
from models.models import Food, JournalEntry, Recipe

logging.basicConfig(
    level=logging.NOTSET,
    format='%(asctime)s - %(levelname)s - %(name)s::%(funcName)s:%(lineno)d '
           '- %(message)s',
)
logger = logging.getLogger(__name__)

load_dotenv()

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


@app.get("/api/entries")
def get_entries(start: datetime.date, end: datetime.date):
    entries = db.get_journal_entries(start, end)
    return entries


@app.post("/api/entries")
def add_entry(data: Annotated[JournalEntry, Form()]):
    db.add_journal_entry(data)
    return Response(status_code=201)


@app.get("/api/foods")
def get_foods():
    return db.get_foods()


@app.get("/api/foods/ingredient")
def get_ingredients():
    return db.get_ingredients()


@app.post("/api/foods/ingredient")
def add_food(data: Food):
    ing = db.add_ingredient(data)
    return ing

@app.post("/api/foods/recipe")
def add_recipe(data: Recipe):
    ingredients = {
        ing.id: ing
        for ing in db.get_foods([ing.food_id for ing in data.ingredients])
    }
    data = data.compute_macros(ingredients)
    return db.add_recipe(data)