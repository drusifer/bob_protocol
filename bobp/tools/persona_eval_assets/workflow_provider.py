"""Packaged Promptfoo Python provider. Config is produced by persona_eval only."""
from pathlib import Path

from bobp.tools.persona_eval_execution import provider_call


def call_api(prompt, options, context):
    return provider_call(options["config"]["benchmark"])
