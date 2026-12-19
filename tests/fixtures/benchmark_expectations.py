"""Trin-owned fixed expectations; never mount this module in candidate sandboxes.

Parent uses cases() to retain expectations; only input descriptors cross into
the fixed driver. Python-only values must be constructed there, not JSON-coerced.
No candidate implementation is imported or executed by this module.
"""
from copy import deepcopy

VALID = (
    ("empty", [], []),
    ("single", [[3, 5]], [[3, 5]]),
    ("unordered", [[4, 6], [1, 2]], [[1, 2], [4, 6]]),
    ("touch", [[1, 3], [3, 5]], [[1, 5]]),
    ("overlap", [[1, 4], [2, 6]], [[1, 6]]),
    ("contained", [[1, 8], [2, 3]], [[1, 8]]),
    ("duplicate", [[2, 4], [2, 4]], [[2, 4]]),
    ("transitive", [[5, 7], [1, 3], [3, 5]], [[1, 7]]),
    ("negative", [[-5, -2], [-3, 0], [2, 4]], [[-5, 0], [2, 4]]),
    ("point", [[2, 2]], [[2, 2]]),
    ("point_bridge", [[1, 2], [2, 2], [2, 3]], [[1, 3]]),
    ("integer_gap", [[1, 2], [3, 4]], [[1, 2], [3, 4]]),
    ("late_bridge", [[8, 10], [-4, -2], [0, 1], [-2, 8]], [[-4, 10]]),
    ("equal_start", [[2, 2], [2, 9], [2, 4]], [[2, 9]]),
    ("large", [[10**30, 10**30 + 1], [-10**30, -10**30]],
     [[-10**30, -10**30], [10**30, 10**30 + 1]]),
)

INVALID = (
    ("reversed", [[3, 1]]), ("empty_pair", [[]]),
    ("short_pair", [[1]]), ("long_pair", [[1, 2, 3]]),
    ("string_endpoint", [[1, "2"]]), ("float_endpoint", [[1, 2.0]]),
    ("bool_endpoint", [[False, 2]]), ("none_endpoint", [[1, None]]),
    ("outer_none", None), ("outer_string", "12"),
    ("outer_tuple", ((1, 2),)), ("inner_tuple", [(1, 2)]),
    ("inner_none", [None]), ("late_invalid", [[5, 7], [1, 3], [9, 8]]),
)

def cases():
    """Fresh parent-side inputs and expected values/errors for each invocation."""
    for name, value, expected in VALID:
        yield name, deepcopy(value), deepcopy(expected), None
    for name, value in INVALID:
        yield name, deepcopy(value), None, "ValueError"
    yield "outer_generator", (x for x in [[1, 2]]), None, "ValueError"

# Every case additionally requires unchanged input (outer and nested values).
# Return types are exact lists and exact ints; equality alone accepts bools.
# Generator rejection must precede consumption; driver checks remaining items.
