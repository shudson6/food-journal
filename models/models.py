import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, model_validator

from .units import QuantityField, ureg

class Food(BaseModel):
    # can't be None in the db; nullable because they get id from the db
    # after insertion
    id: Optional[int] = None
    name: str
    serves: int
    serving: list[QuantityField]
    calories: int
    carbs: int
    protein: int
    is_recipe: bool = False

    @staticmethod
    def from_row(row: tuple) -> "Food":
        food_id, name, serves, serving_size, unit,\
            serving_size_metric, unit_metric,\
            calories, carbs, protein, is_recipe = row
        serving = [ureg.Quantity(Decimal(str(serving_size)), unit)]
        if serving_size_metric is not None:
            serving.append(
                ureg.Quantity(Decimal(str(serving_size_metric)), unit_metric)
            )
        return Food(
            id=food_id, name=name, serves=serves,
            serving=serving,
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
    meal: Optional[str] = None
    time: Optional[datetime.time] = None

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
    
    def compute_macros(self, foods: dict[int, Food]) -> "Recipe":
        cal, carb, pro = 0, 0, 0
        for ing in self.ingredients:
            food = foods[ing.food_id]
            factor = self.compute_factor(ing.amount, food)
            cal += food.calories * factor
            carb += food.carbs * factor
            pro += food.protein * factor
        
        # Update the recipe's macro values
        self.calories = int(round(cal / self.serves, 0))
        self.carbs = int(round(carb / self.serves, 0))
        self.protein = int(round(pro / self.serves, 0))

        return self

    @staticmethod
    def compute_factor(amt: QuantityField, food: Food):
        for serving in food.serving:
            if amt.dimensionality == serving.dimensionality:
                return (amt / serving).to('dimensionless').magnitude
        raise ValueError(f"Could not convert units for {food.name}")
