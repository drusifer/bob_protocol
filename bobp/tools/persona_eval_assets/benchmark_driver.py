"""Sandbox-only observation, hardened against conventional monkeypatching.

Captured primitives are not an interpreter security boundary against arbitrary
reflection. Bubblewrap protects the host; parent expectations decide correctness.
"""
import builtins
import importlib.util
import json
import os
import sys
from json.encoder import encode_basestring_ascii


def observation_tools():
    """Capture exact-type observation and C string encoding before candidate load."""
    original_type, original_len, original_repr = type, len, repr
    list_type, tuple_type, int_type = list, tuple, int
    str_type, float_type, bool_type = str, float, bool
    value_error, quote = ValueError, encode_basestring_ascii

    def encode(value, typed=True):
        remaining = 10000

        def visit(item, depth):
            nonlocal remaining
            remaining -= 1
            if remaining < 0 or depth > 32:
                raise value_error("observation size/depth exceeded")
            kind = original_type(item)
            if kind is list_type or kind is tuple_type:
                contents = '[' + ','.join(visit(child, depth + 1) for child in item) + ']'
                if typed:
                    return '["' + ('list' if kind is list_type else 'tuple') + '",' + contents + ']'
                return contents
            if kind is int_type:
                payload, label = original_repr(item), 'int'
            elif kind is bool_type:
                payload, label = ('true' if item else 'false'), 'bool'
            elif kind is float_type:
                payload, label = original_repr(item), 'float'
            elif kind is str_type:
                payload, label = quote(item), 'str'
            elif item is None:
                payload, label = 'null', 'none'
            else:
                raise value_error("unsupported observation type")
            return '["' + label + '",' + payload + ']' if typed else payload

        return visit(value, 0)

    def valid_output(value):
        if original_type(value) is not list_type:
            return False
        for pair in value:
            if original_type(pair) is not list_type or original_len(pair) != 2:
                return False
            for endpoint in pair:
                if original_type(endpoint) is not int_type:
                    return False
        return True

    return encode, valid_output


def main():
    request = json.loads(sys.stdin.read(16384))
    completion_nonce = request.pop("nonce")
    descriptor = request.pop("input")
    if request or type(completion_nonce) is not str or len(completion_nonce) != 64:
        raise ValueError("invalid driver envelope")
    del request
    # stdin has been fully consumed before import. The nonce is retained only
    # in this local, not argv, environment, the input descriptor or source.
    kind = descriptor.get("kind")
    if kind == "outer_tuple":
        value = ((1, 2),)
    elif kind == "inner_tuple":
        value = [(1, 2)]
    elif kind == "outer_generator":
        value = (x for x in [[1, 2]])
    elif kind is None and set(descriptor) == {"value"}:
        value = descriptor["value"]
    else:
        raise ValueError("unsupported input descriptor")
    encode, valid_output = observation_tools()
    original_type, original_list, original_any = type, list, any
    exception_type, write, quote = BaseException, os.write, encode_basestring_ascii
    # Capture dictionaries before candidate load, without post-load module lookup.
    watched = [(module.__dict__, tuple(module.__dict__.items())) for module in (builtins, json)]
    before = encode([[1, 2]] if kind == "outer_generator" else value)
    spec = importlib.util.spec_from_file_location("candidate", "/candidate.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    error, output = None, None
    try:
        output = module.merge_intervals(value)
    except exception_type as exc:
        error = original_type(exc).__name__
    tampered = original_any(namespace.get(key) is not original
                            for namespace, entries in watched for key, original in entries)
    unchanged = not tampered and encode(original_list(value) if kind == "outer_generator" else value) == before
    output_valid = not tampered and valid_output(output)
    # No candidate-replaceable json.dumps, print, repr, type or all lookup.
    payload = ('{"nonce":' + quote(completion_nonce) + ',"output":' + (encode(output, typed=False) if output_valid else 'null') +
               ',"valid_type":' + ('true' if output_valid else 'false') +
               ',"error":' + (quote(error) if error is not None else 'null') +
               ',"unchanged":' + ('true' if unchanged else 'false') + '}\n')
    write(1, payload.encode('utf-8'))


if __name__ == "__main__":
    main()
