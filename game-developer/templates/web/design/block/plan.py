"""What follows from the block's design: whoever draws, models or places it asks here."""
import json
import math
from pathlib import Path

DESIGN = json.loads((Path(__file__).parent / "block.json").read_text(encoding="utf-8"))


def centre():
    return (0.0, DESIGN["size"][1] / 2, 0.0)


def reach():
    """How far the block gets from its axis while it turns."""
    width, _, length = DESIGN["size"]
    return math.hypot(width, length) / 2
