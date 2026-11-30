from decimal import Decimal
from enum import StrEnum
from typing import Annotated

import pint
from pydantic import PlainValidator, PlainSerializer, WithJsonSchema

class Unit(StrEnum):
    # mass / weight
    G = "g"
    OZ = "oz"
    LB = "lb"

    # volume
    FL_OZ = "floz"
    CUP = "cup"
    TBSP = "tbsp"
    TSP = "tsp"
    ML = "mL"

    # counts
    LINK = "sausage_link"
    SERVING = "serving"
    SLICE = "slice"

    @classmethod
    def _missing_(cls, value: object) -> "Unit":
        if isinstance(value, pint.Unit):
            for member in cls:
                if member.value == value:
                    return member
        raise ValueError(f"Unsupported unit: {value}")

ureg = pint.UnitRegistry(
                            # claude says typing bug in pint
    non_int_type=Decimal,   # pyright: ignore[reportArgumentType]
)

ureg.define("slice = [slice]")
ureg.define("sausage_link = [sausage_link]")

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