import datetime
from typing import Optional

from psycopg import Connection

from models.models import Food, JournalEntry, Recipe, RecipeIngredient
from models.units import Unit, ureg

def add_journal_entry(conn: Connection, je: JournalEntry) -> None:
    with conn.cursor() as cursor:
        cursor.execute(
            "INSERT INTO food_journal.journal_entry "
            "(date, name, calories, carbs, protein, meal, time) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (je.date, je.name, je.calories, je.carbs, je.protein,
             je.meal, je.time)
        )


def add_ingredient(conn: Connection, ing: Food) -> Food:
    with conn.cursor() as cursor:
        cursor.execute(
            "INSERT INTO food_journal.food "
            "(name, serves, serving_size, unit, serving_size_metric, "
            "unit_metric, calories, carbs, protein) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) "
            "RETURNING food_id;",
            (ing.name, ing.serves, ing.serving[0].magnitude,
             Unit(ing.serving[0].units),
             ing.serving[1].magnitude if len(ing.serving) > 1 else None,
             Unit(ing.serving[1].units) if len(ing.serving) > 1 else None,
             ing.calories, ing.carbs, ing.protein)
        )
        row = cursor.fetchone()
        assert row is not None
        return row[0]


def add_recipe(conn: Connection, recipe: Recipe) -> Food:
    with conn.cursor() as cursor:
        cursor.execute(
            "SELECT * from food_journal.add_recipe(%s);",
            (recipe.model_dump_json(),)
        )
        # cut off the entered_at column
        row = cursor.fetchone()
        assert row is not None
        return Food.from_row(row[:-1])


def delete_food(conn: Connection, food_id: int) -> None:
    with conn.cursor() as cursor:
        cursor.execute(
            "DELETE FROM food_journal.recipe "
            "WHERE parent_id = %s OR ingredient_id = %s;",
            (food_id, food_id)
        )
        cursor.execute(
            "DELETE FROM food_journal.food "
            "WHERE food_id = %s;",
            (food_id,)
        )


def get_foods(
    conn: Connection,
    selected: Optional[list[int]] = None
) -> list[Food]:
    q = ("SELECT food_id, name, serves, serving_size, unit, "
         "serving_size_metric, unit_metric, "
         "calories, carbs, protein, is_recipe "
         "FROM food_journal.food")
    with conn.cursor() as cursor:
        if selected is not None:
            q += " WHERE food_id = ANY(%s);"
            cursor.execute(q, (selected,))
        else:
            q += ";"
            cursor.execute(q)
        return [Food.from_row(row) for row in cursor.fetchall()]
    

def get_ingredients(conn: Connection) -> list[Food]:
    with conn.cursor() as cursor:
        cursor.execute(
            "SELECT food_id, name, serves, serving_size, unit, "
            "serving_size_metric, unit_metric, "
            "calories, carbs, protein, is_recipe "
            "FROM food_journal.food "
            "WHERE is_recipe = false;"
        )
        return [Food.from_row(row) for row in cursor.fetchall()]


def get_journal_entries(
    conn: Connection,
    start: datetime.date,
    end: datetime.date,
) -> list[JournalEntry]:
    with conn.cursor() as cursor:
        cursor.execute(
            "SELECT date, name, calories, carbs, protein, meal, time "
            "FROM food_journal.journal_entry "
            "WHERE date BETWEEN %s AND %s;",
            (start, end)
        )
        return [JournalEntry.from_row(row) for row in cursor.fetchall()]

def get_recipe_ingredients(
    conn: Connection,
    food_id: int
) -> list[RecipeIngredient]:
    with conn.cursor() as cursor:
        cursor.execute(
            "SELECT ingredient_id, amount, unit "
            "FROM food_journal.recipe "
            "WHERE parent_id = %s;",
            (food_id,)
        )
        return [
            RecipeIngredient(
                food_id=row[0],
                amount=ureg.Quantity(row[1], row[2])
            )
            for row in cursor.fetchall()
        ]
