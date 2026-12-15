"""time — clock, dates and sleeping."""

import datetime
import time as _time

from errors import NativeError
from values import NativeFn, is_num

NAME = "time"


def _num(v, what):
    if not is_num(v):
        raise NativeError("E202", "%s needs a number of seconds." % what)
    return v


def _fmt(v, what):
    if not isinstance(v, str):
        raise NativeError("E202", "%s needs a date format string." % what)
    return v


def _stamp_to_dt(epoch):
    return datetime.datetime.fromtimestamp(_num(epoch, "time.format()"))


def build():
    def now():
        """Seconds since 1970, as a number."""
        return _time.time()

    def clock():
        """A steadily growing number, for measuring how long something took."""
        return _time.perf_counter()

    def sleep(seconds):
        value = _num(seconds, "time.sleep()")
        if value < 0:
            raise NativeError("E202", "time.sleep() cannot sleep a negative time.")
        _time.sleep(value)
        return None

    def today():
        return datetime.date.today().isoformat()

    def stamp():
        return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def date(fmt="%Y-%m-%d"):
        return datetime.datetime.now().strftime(_fmt(fmt, "time.date()"))

    def clock_str(fmt="%H:%M:%S"):
        return datetime.datetime.now().strftime(_fmt(fmt, "time.time_str()"))

    def format_epoch(epoch, fmt="%Y-%m-%d %H:%M:%S"):
        return _stamp_to_dt(epoch).strftime(_fmt(fmt, "time.format()"))

    def year():
        return datetime.datetime.now().year

    def month():
        return datetime.datetime.now().month

    def day():
        return datetime.datetime.now().day

    def hour():
        return datetime.datetime.now().hour

    def minute():
        return datetime.datetime.now().minute

    def second():
        return datetime.datetime.now().second

    def weekday():
        """1 = Monday ... 7 = Sunday."""
        return datetime.datetime.now().isoweekday()

    def elapsed(start):
        """Seconds since a time.clock() reading, rounded to 3 decimals."""
        return round(_time.perf_counter() - _num(start, "time.elapsed()"), 3)

    members = {
        "now": now, "clock": clock, "sleep": sleep, "today": today,
        "stamp": stamp, "date": date, "time_str": clock_str,
        "format": format_epoch, "year": year, "month": month, "day": day,
        "hour": hour, "minute": minute, "second": second,
        "weekday": weekday, "elapsed": elapsed,
    }
    return {k: NativeFn(k, v, NAME) for k, v in members.items()}
