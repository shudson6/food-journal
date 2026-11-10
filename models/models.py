import datetime
from decimal import Decimal

from pydantic import BaseModel

class Food(BaseModel):
    id: int | None = None
    name: str
    serves: int
    serving_size: Decimal
    unit: str
    calories: int
    carbs: int
    protein: int
    is_recipe: bool = False

    @staticmethod
    def from_row(row: tuple) -> "Food":
        return Food(**dict(zip(Food.model_fields, row)))


class JournalEntry(BaseModel):
    """ Keep in sync with the database schema for the journal_entry table
        or at least the fields in the SELECT statement in get_journal_entries()
        in db.py
    """
    date: datetime.date
    name: str
    calories: int
    carbs: int
    protein: int
    meal: str | None = None
    time: datetime.time | None = None

    @staticmethod
    def from_row(row: tuple) -> "JournalEntry":
        return JournalEntry(**dict(zip(JournalEntry.model_fields, row)))


class Recipe(BaseModel):
    class Ingredient(BaseModel):
        food_id: int
        servings: Decimal

    name: str
    serves: int
    serving_size: Decimal
    unit: str
    ingredients: list[Ingredient]
