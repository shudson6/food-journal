from contextlib import asynccontextmanager
import datetime
import logging
from typing import Annotated

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Form, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from psycopg import Connection

from db import common, db
from models.models import Food, JournalEntry, Recipe
from models.units import Unit, ureg

load_dotenv()

logging.basicConfig(
    level=logging.NOTSET,
    format='%(asctime)s - %(levelname)s - %(name)s::%(funcName)s:%(lineno)d '
           '- %(message)s',
)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    common.open_pool()
    yield
    # shutdown code
    if common.pool is not None:
        common.pool.close()

app = FastAPI(lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)
Conn = Annotated[Connection, Depends(common.get_connection, scope="function")]

@app.get("/api/entries")
def get_entries(start: datetime.date, end: datetime.date, conn: Conn):
    entries = db.get_journal_entries(conn, start, end)
    return entries


@app.post("/api/entries")
def add_entry(data: Annotated[JournalEntry, Form()], conn: Conn):
    db.add_journal_entry(conn, data)
    return Response(status_code=201)


@app.get("/api/foods")
def get_foods(conn: Conn):
    return db.get_foods(conn)


@app.get("/api/foods/ingredient")
def get_ingredients(conn: Conn):
    return db.get_ingredients(conn)


@app.post("/api/foods/ingredient")
def add_food(data: Food, conn: Conn):
    ing = db.add_ingredient(conn, data)
    return ing

@app.delete("/api/foods/{food_id}")
def delete_food(food_id: int, conn: Conn):
    return db.delete_food(conn, food_id)

@app.post("/api/foods/recipe")
def add_recipe(data: Recipe, conn: Conn):
    ingredients = {
        ing.id: ing
        for ing in db.get_foods(conn, [ing.food_id for ing in data.ingredients])
        if ing.id is not None
        # ing.id can't be None in the db; this filter just satisfies the linter
    }
    data = data.compute_macros(ingredients)
    return db.add_recipe(conn, data)


@app.get("/api/foods/recipe/{food_id}/ingredients")
def get_recipe_ingredients(food_id: int, conn: Conn):
    return db.get_recipe_ingredients(conn, food_id)


@app.get("/api/units")
def get_units():
    return [{
        "value": u.value,
        "label": u.label,
        "system": u.system,
        "type": u.type,
        "factor": ureg.Quantity(1, u.value).to_base_units().magnitude,
    } for u in Unit]


# Serve the frontend from the same origin as the API. Mounted last so the
# /api routes above take precedence over the catch-all "/".
app.mount("/", StaticFiles(directory="static", html=True), name="web")
