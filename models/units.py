from decimal import Decimal
from enum import StrEnum
from pathlib import Path
from typing import Annotated, Optional

import pint
from pydantic import PlainValidator, PlainSerializer, WithJsonSchema

class UnitSystem(StrEnum):
    STD = "standard"
    METRIC = "metric"

class Unit(StrEnum):
    label: str
    system: UnitSystem

    def __new__(cls,
        value: str,
        label: Optional[str] = None,
        system: UnitSystem = UnitSystem.STD
    ):
        obj = str.__new__(cls, value)
        obj._value_ = value
        obj.label = label or value
        obj.system = system
        return obj

    # mass / weight
    G = "gram", "g", UnitSystem.METRIC
    KG = "kilogram", "kg", UnitSystem.METRIC
    OZ = "ounce", "oz", UnitSystem.STD
    LB = "pound", "lb", UnitSystem.STD

    # volume
    ML = "milliliter", "mL", UnitSystem.METRIC
    LITER = "liter", "L", UnitSystem.METRIC
    FL_OZ = "fluid_ounce", "floz", UnitSystem.STD
    CUP = "cup", "c", UnitSystem.STD
    TBSP = "tablespoon", "tbsp", UnitSystem.STD
    TSP = "teaspoon", "tsp", UnitSystem.STD
    PINT = "pint", "pt", UnitSystem.STD

    # counts
    BAG = "bag"
    LINK = "link"
    PACKAGE = "package"
    PIECE = "piece"
    PIZZA = "pizza"
    POUCH = "pouch"
    SANDWICH = "sandwich"
    SERVING = "serving"
    SLICE = "slice"
    STICK = "stick"

    @classmethod
    def _missing_(cls, value: object) -> "Unit":
        if isinstance(value, pint.Unit):
            for member in cls:
                if member.value == value:
                    return member
            # if that didn't work, try the label
            # using a separate loop in case of collision
            for member in cls:
                if member.label == value:
                    return member
        raise ValueError(f"Unsupported unit: {value}")

ureg = pint.UnitRegistry(
    None,
                            # claude says typing bug in pint
    non_int_type=Decimal,   # pyright: ignore[reportArgumentType]
)
ureg.load_definitions(Path(__file__).parent / "units.txt")

def to_quantity(v):
    if isinstance(v, ureg.Quantity):
        try:
            Unit(v.units)
            return v
        except ValueError:
            raise ValueError(f"Unsupported unit: {v.units}")
    amount, unit = v['amount'], v['unit']
    return ureg.Quantity(Decimal(str(amount)), Unit(unit))

# Use this for pyndantic model fields
# Use ureg.Quantity to creaete quantities, so it uses our registry, unit
# definitions, and the Decimal setting.
# Use pint.Quantity for isinstance checks
QuantityField = Annotated[
    pint.Quantity,
    PlainValidator(to_quantity),
    PlainSerializer(lambda v: {
        "amount": str(v.magnitude),
        "unit": Unit(v.units).value,
    }),
    WithJsonSchema({
        "type": "object",
        "properties": {
            "amount": {"type": "string"},
            "unit": {"enum": [unit.value for unit in Unit]}
        },
        "required": ["amount", "unit"]
    }),
]