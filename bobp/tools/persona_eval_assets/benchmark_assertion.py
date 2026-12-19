"""Promptfoo assertion binds trusted vars, never output-supplied paths."""
from bobp.tools.persona_eval_execution import assert_result


def get_assert(output, context):
    return assert_result(output, context["vars"]["benchmark"])
