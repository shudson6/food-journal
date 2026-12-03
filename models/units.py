from decimal import Decimal
from enum import StrEnum
from pathlib import Path
from typing import Annotated, Optional

import pint
from pydantic import PlainValidator, PlainSerializer, WithJsonSchema

class UnitSystem(StrEnum):
    STD = "standard"
    METRIC = "metric"

class UnitType(StrEnum):
    MASS = "mass"
    VOLUME = "volume"
    COUNT = "count"

class Unit(StrEnum):
    label: str
    system: UnitSystem
    type: UnitType

    def __new__(cls,
        value: str,
        label: Optional[str] = None,
        system: UnitSystem = UnitSystem.STD,
        type: UnitType = UnitType.COUNT
    ):
        obj = str.__new__(cls, value)
        obj._value_ = value
        obj.label = label or value
        obj.system = system
        obj.type = type
        return obj

    # mass / weight
    G = "gram", "g", UnitSystem.METRIC, UnitType.MASS
    KG = "kilogram", "kg", UnitSystem.METRIC, UnitType.MASS
    OZ = "ounce", "oz", UnitSystem.STD, UnitType.MASS
    LB = "pound", "lb", UnitSystem.STD, UnitType.MASS

    # volume
    ML = "milliliter", "mL", UnitSystem.METRIC, UnitType.VOLUME
    LITER = "liter", "L", UnitSystem.METRIC, UnitType.VOLUME
    FL_OZ = "fluid_ounce", "floz", UnitSystem.STD, UnitType.VOLUME
    CUP = "cup", "c", UnitSystem.STD, UnitType.VOLUME
    TBSP = "tablespoon", "tbsp", UnitSystem.STD, UnitType.VOLUME
    TSP = "teaspoon", "tsp", UnitSystem.STD, UnitType.VOLUME
    PINT = "pint", "pt", UnitSystem.STD, UnitType.VOLUME

    # counts
    BAG = "bag"
    BOTTLE = "bottle"
    CAN = "can"
    LINK = "link"
    PACKAGE = "package"
    PANCAKE = "pancake"
    PIECE = "piece"
    PIZZA = "pizza"
    PLATE = "plate"
    POUCH = "pouch"
    SANDWICH = "sandwich"
    SERVING = "serving"
    SLICE = "slice"
    STICK = "stick"
    TORTILLA = "tortilla"
    WAFFLE = "waffle"

    @classmethod
    def _missing_(cls, value: object) -> "Unit":
        if isinstance(value, pint.Unit):
            for member in cls:
                if member.value == value:
                    return member
        raise ValueError(f"Unsupported unit: {value}")

ureg = pint.UnitRegistry(
    None,
                            # claude says typing bug in pint
    non_int_type=Decimal,   # pyright: ignore[reportArgumentType]
)
ureg.load_definitions(Path(__file__).parent / "units.txt")
for unit in Unit:
    if unit.type == UnitType.COUNT:
        ureg.define(f"{unit} = [{unit}]")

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