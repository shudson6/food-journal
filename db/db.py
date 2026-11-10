import datetime

from .common import db_func
from models.models import Food, JournalEntry, Recipe
from models.units import Unit

@db_func
def add_journal_entry(je: JournalEntry,*, cursor) -> None:
    cursor.execute(
        "INSERT INTO food_journal.journal_entry "
        "(date, name, calories, carbs, protein, meal, time) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s)",
        (je.date, je.name, je.calories, je.carbs, je.protein, je.meal, je.time)
    )


@db_func
def add_ingredient(ing: Food, *, cursor) -> Food:
    cursor.execute(
        "INSERT INTO food_journal.food "
        "(name, serves, serving_size, unit, calories, carbs, protein) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s) "
        "RETURNING food_id;",
        (ing.name, ing.serves, ing.serving.magnitude, Unit(ing.serving.units),
         ing.calories, ing.carbs, ing.protein)
    )
    ing.id = cursor.fetchone()[0]
    return ing


@db_func
def add_recipe(recipe: Recipe, *, cursor) -> Food:
    cursor.callproc(
        "food_journal.add_recipe",
        (recipe.model_dump_json(),)
    )
    # cut off the entered_at column
    return Food.from_row(cursor.fetchone()[:-1])


@db_func
def get_foods(selected: list[int] | None = None, *, cursor) -> list[Food]:
    q = ("SELECT food_id, name, serves, serving_size, unit, "
         "calories, carbs, protein, is_recipe "
         "FROM food_journal.food")
    if selected is not None:
        q += " WHERE food_id IN %s;"
        cursor.execute(q, (tuple(selected),))
    else:
        q += ";"
        cursor.execute(q)
    return [Food.from_row(row) for row in cursor.fetchall()]
    

@db_func
def get_ingredients(*, cursor) -> list[Food]:
    cursor.execute(
        "SELECT food_id, name, serves, serving_size, unit, "
        "calories, carbs, protein, is_recipe "
        "FROM food_journal.food "
        "WHERE is_recipe = false;"
    )
    return [Food.from_row(row) for row in cursor.fetchall()]


@db_func
def get_journal_entries(
    start: datetime.date,
    end: datetime.date,
    *,
    cursor
) -> list[JournalEntry]:
    cursor.execute(
        "SELECT date, name, calories, carbs, protein, meal, time "
        "FROM food_journal.journal_entry "
        "WHERE date BETWEEN %s AND %s;",
        (start, end)
    )
    return [JournalEntry.from_row(row) for row in cursor.fetchall()]
