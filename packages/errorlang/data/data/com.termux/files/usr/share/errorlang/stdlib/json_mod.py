"""json — turn text into maps/lists and back again."""

import json as _json

from errors import NativeError
from values import NativeFn, to_text

NAME = "json"


def build():
    def parse(text):
        if not isinstance(text, str):
            raise NativeError("E202", "json.parse() needs the JSON text as a string.")
        try:
            return _json.loads(text)
        except ValueError as e:
            raise NativeError("E304", "This is not valid JSON: %s" % e,
                              "check the quotes, commas and brackets")

    def stringify(value, pretty=False):
        try:
            return _json.dumps(value, indent=2 if pretty else None,
                               ensure_ascii=False)
        except (TypeError, ValueError) as e:
            raise NativeError("E304", "This value cannot be written as JSON: %s" % e)

    def keys_of(value):
        return list(value.keys()) if isinstance(value, dict) else []

    members = {"parse": parse, "stringify": stringify, "keys": keys_of}
    return {k: NativeFn(k, v, NAME) for k, v in members.items()}
