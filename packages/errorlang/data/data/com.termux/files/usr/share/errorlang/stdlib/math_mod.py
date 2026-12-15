"""math — the functions that do not fit in core."""

import math as _math
import random as _random

from errors import NativeError
from values import NativeFn, is_num

NAME = "math"


def _n(v, what):
    if not is_num(v):
        raise NativeError("E302", "%s needs a number." % what)
    return v


def build():
    def sqrt(v):
        value = _n(v, "math.sqrt()")
        if value < 0:
            raise NativeError("E302", "math.sqrt() of a negative number has no answer.",
                              "square roots only work on 0 or more")
        return _math.sqrt(value)

    def power(a, b):
        return _n(a, "math.pow()") ** _n(b, "math.pow()")

    def sin(v):
        return _math.sin(_n(v, "math.sin()"))

    def cos(v):
        return _math.cos(_n(v, "math.cos()"))

    def tan(v):
        return _math.tan(_n(v, "math.tan()"))

    def log(v, base=None):
        value = _n(v, "math.log()")
        if value <= 0:
            raise NativeError("E302", "math.log() needs a number above 0.")
        return _math.log(value) if base is None else _math.log(value, _n(base, "math.log()"))

    def log10(v):
        value = _n(v, "math.log10()")
        if value <= 0:
            raise NativeError("E302", "math.log10() needs a number above 0.")
        return _math.log10(value)

    def exp(v):
        return _math.exp(_n(v, "math.exp()"))

    def pi():
        return _math.pi

    def e():
        return _math.e

    def random():
        """A number from 0 up to (not including) 1."""
        return _random.random()

    def random_int(low, high):
        a, b = int(_n(low, "math.random_int()")), int(_n(high, "math.random_int()"))
        if a > b:
            a, b = b, a
        return _random.randint(a, b)

    def pick(values):
        if not isinstance(values, list) or not values:
            raise NativeError("E302", "math.pick() needs a list with at least one item.")
        return _random.choice(values)

    def clamp(v, low, high):
        return max(_n(low, "math.clamp()"), min(_n(high, "math.clamp()"), _n(v, "math.clamp()")))

    def round_to(v, step):
        step_value = _n(step, "math.round_to()")
        if step_value == 0:
            raise NativeError("E302", "math.round_to() needs a step above 0.")
        return round(_n(v, "math.round_to()") / step_value) * step_value

    def floor(v):
        return _math.floor(_n(v, "math.floor()"))

    def ceil(v):
        return _math.ceil(_n(v, "math.ceil()"))

    def round_num(v, digits=0):
        return round(_n(v, "math.round()"), int(digits))

    members = {
        "floor": floor, "ceil": ceil, "round": round_num,
        "sqrt": sqrt, "pow": power, "sin": sin, "cos": cos, "tan": tan,
        "log": log, "log10": log10, "exp": exp, "pi": pi, "e": e,
        "random": random, "random_int": random_int, "pick": pick,
        "clamp": clamp, "round_to": round_to,
    }
    return {k: NativeFn(k, v, NAME) for k, v in members.items()}
