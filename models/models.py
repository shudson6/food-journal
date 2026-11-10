import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, model_validator

from db import db
from .units import QuantityField, ureg

class Food(BaseModel):
    id: int | None = None
    name: str
    serves: int
    serving: QuantityField
    calories: int
    carbs: int
    protein: int
    is_recipe: bool = False

    @staticmethod
    def from_row(row: tuple) -> "Food":
        id, name, serves, serving_size, unit,\
            calories, carbs, protein, is_recipe = row
        return Food(
            id=id, name=name, serves=serves,
            serving=ureg.Quantity(Decimal(str(serving_size)), unit),
            calories=calories, carbs=carbs, protein=protein,
            is_recipe=is_recipe
        )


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
        amount: QuantityField

    name: str
    serves: int
    serving: QuantityField
    calories: Optional[int] = None
    carbs: Optional[int] = None
    protein: Optional[int] = None
    ingredients: list[Ingredient]

    @model_validator(mode="after")
    def compute_macros(self) -> "Recipe":
        ingredients = {
            ing.id: ing
            for ing in db.get_foods([ing.food_id for ing in self.ingredients])
        }
        cal, carb, pro = 0, 0, 0
        for ing in self.ingredients:
            food = ingredients[ing.food_id]
            factor = (ing.amount / food.serving).to('dimensionless').magnitude
            cal += food.calories * factor
            carb += food.carbs * factor
            pro += food.protein * factor
        
        # Update the recipe's macro values
        self.calories = int(round(cal / self.serves, 0))
        self.carbs = int(round(carb / self.serves, 0))
        self.protein = int(round(pro / self.serves, 0))

        return self
