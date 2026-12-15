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

MODULES = [time_mod, os_mod, file_mod, math_mod, json_mod, http_mod]


def install(interp):
    core.install(interp)
    for mod in MODULES:
        interp.define_module(mod.NAME, mod.build())
