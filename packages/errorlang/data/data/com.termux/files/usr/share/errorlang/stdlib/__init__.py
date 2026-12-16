"""Errorlang standard library.

Every module here registers builtins into the interpreter's global scope:

    core  -> plain functions:  len(x), upper(s), input("..."), money(n)
    time  -> time.now(), time.sleep(1), time.today()
    os    -> os.args(), os.env("HOME"), os.run("ls")
    file  -> file.read(p), file.write(p, text), file.exists(p)
    math  -> math.sqrt(2), math.random(), math.pi()
    json  -> json.parse(s), json.stringify(v)
    http  -> http.get(url), http.post(url, body)

Add a new library by writing a module with NAME and build() and listing it in
MODULES below. Nothing else has to change.
"""

from . import core, time_mod, os_mod, file_mod, math_mod, json_mod, http_mod
from . import extra

MODULES = [time_mod, os_mod, file_mod, math_mod, json_mod, http_mod]


# Roman names for the same modules
MODULE_ALIASES = {
    "waqt": "time", "fail": "file", "hisab": "math",
    "naqsha": "json", "web": "http", "nizaam": "os",
}


# Roman names for individual members: waqt.aaj is time.today
MEMBER_ALIASES = {
    "time": {"ab": "now", "aaj": "today", "abhi": "stamp", "sona": "sleep",
             "guzra": "elapsed", "saal": "year", "mahina": "month", "din": "day",
             "ghanta": "hour", "taareekh": "date", "hafta_din": "weekday"},
    "file": {"padho": "read", "likho": "write", "maujood": "exists",
             "hatao": "remove", "banao": "mkdir", "soochi": "listdir",
             "hajm": "size", "padho_json": "read_json", "likho_json": "write_json",
             "lines": "lines", "jodo": "join"},
    "json": {"kholo": "parse", "banao": "stringify"},
    "http": {"lao": "get", "bhejo": "post", "mehfooz_lao": "safe_get",
             "lao_json": "get_json", "utaro": "download"},
    "math": {"jazar": "sqrt", "taaqat": "pow", "gol": "round", "farsh": "floor",
             "chhat": "ceil", "ittefaqi": "random", "pi": "pi", "e": "e"},
}


def install(vm):
    core.install(vm)
    for mod in MODULES:
        members = mod.build()
        _install_module(vm, mod.NAME, members)
    for builder in extra.BUILDERS:
        name, members = builder()
        _install_module(vm, name, members)


def _install_module(vm, name, members):
    enriched = dict(members)
    for roman, english in MEMBER_ALIASES.get(name, {}).items():
        if english in members:
            enriched[roman] = members[english]
    vm.define_module(name, enriched)
    for roman, english in MODULE_ALIASES.items():
        if english == name:
            vm.define_module(roman, enriched)
