"""http — make requests and read the answer.

A non-2xx status is data, not a crash: you get {ok: no, status: 404, body: ...}.
Only a network failure (no DNS, no route, bad TLS) raises an error, and
http.safe_get() turns even that into a map so a script can carry on.
"""

import json as _json
import urllib.error
import urllib.request

from errors import NativeError
from values import NativeFn, to_text, type_name

NAME = "http"
USER_AGENT = "Errorlang/0.2 (+https://github.com/)"


def _url(v):
    if not isinstance(v, str) or not v:
        raise NativeError("E302", "http needs a URL string.")
    if "://" not in v:
        v = "https://" + v
    return v


def _headers(value):
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise NativeError("E302", "Headers must be a map like {\"Accept\": \"text/plain\"}.")
    return {to_text(k): to_text(v) for k, v in value.items()}


def _body(value):
    if value is None:
        return None
    if isinstance(value, str):
        return value.encode("utf-8")
    if isinstance(value, (dict, list)):
        return _json.dumps(value).encode("utf-8")
    raise NativeError("E302", "The body must be a string or a map, not a %s."
                      % type_name(value))


def _send(method, url, body=None, headers=None, timeout=15):
    target = _url(url)
    head = {"User-Agent": USER_AGENT}
    head.update(_headers(headers))
    data = _body(body)
    if data is not None and "Content-Type" not in head:
        head["Content-Type"] = "application/json"
    request = urllib.request.Request(target, data=data, headers=head,
                                     method=method.upper())
    try:
        with urllib.request.urlopen(request, timeout=float(timeout)) as response:
            raw = response.read()
            return {
                "ok": 200 <= response.status < 300,
                "status": response.status,
                "body": raw.decode("utf-8", "replace"),
                "headers": {k.lower(): v for k, v in response.headers.items()},
                "url": response.geturl(),
            }
    except urllib.error.HTTPError as e:
        raw = e.read() if hasattr(e, "read") else b""
        return {
            "ok": False,
            "status": e.code,
            "body": raw.decode("utf-8", "replace"),
            "headers": {k.lower(): v for k, v in (e.headers or {}).items()},
            "url": target,
        }
    except urllib.error.URLError as e:
        raise NativeError("E402", "Could not reach %s: %s" % (target, e.reason),
                          "check the URL and your internet connection")
    except Exception as e:
        raise NativeError("E302", "The request to %s failed: %s" % (target, e))


def build():
    def get(url, headers=None, timeout=15):
        return _send("GET", url, None, headers, timeout)

    def post(url, body=None, headers=None, timeout=15):
        return _send("POST", url, body, headers, timeout)

    def put(url, body=None, headers=None, timeout=15):
        return _send("PUT", url, body, headers, timeout)

    def delete(url, headers=None, timeout=15):
        return _send("DELETE", url, None, headers, timeout)

    def request(method, url, body=None, headers=None, timeout=15):
        return _send(to_text(method), url, body, headers, timeout)

    def safe_get(url, headers=None, timeout=15):
        """Like get(), but a network failure comes back as {ok: no, error: ...}."""
        try:
            return _send("GET", url, None, headers, timeout)
        except NativeError as e:
            return {"ok": False, "status": 0, "body": "",
                    "headers": {}, "error": e.message, "url": to_text(url)}

    def get_json(url, headers=None, timeout=15):
        result = get(url, headers, timeout)
        if not result["ok"]:
            return result
        try:
            result["data"] = _json.loads(result["body"])
        except ValueError as e:
            raise NativeError("E404", "The reply from %s is not JSON: %s"
                              % (url, e))
        return result

    def download(url, path, timeout=60):
        target = _url(url)
        try:
            with urllib.request.urlopen(
                    urllib.request.Request(target, headers={"User-Agent": USER_AGENT}),
                    timeout=float(timeout)) as response:
                data = response.read()
        except urllib.error.HTTPError as e:
            raise NativeError("E302", "%s answered with status %s." % (target, e.code))
        except Exception as e:
            raise NativeError("E302", "Could not download %s: %s" % (target, e))
        from stdlib.file_mod import _path
        destination = _path(path, "http.download()")
        with open(destination, "wb") as fh:
            fh.write(data)
        return {"ok": True, "path": destination, "size": len(data)}

    members = {
        "get": get, "post": post, "put": put, "delete": delete,
        "request": request, "safe_get": safe_get, "get_json": get_json,
        "download": download,
    }
    return {k: NativeFn(k, v, NAME) for k, v in members.items()}
