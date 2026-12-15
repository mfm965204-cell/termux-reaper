// http.el — talk to the internet from Errorlang
// run:  errorlang examples/http.el
// run:  errorlang examples/http.el https://api.github.com/zen

let url = "https://api.github.com/zen"
if len(os.args()) > 0 {
    url = os.args()[0]
}

show "GET " + url
let started = time.clock()
let reply = http.get(url)
show "status: " + str(reply.status) + "   ok: " + str(reply.ok) +
     "   took: " + str(time.elapsed(started)) + "s"
show "---"
show reply.body
show "---"

if reply.ok == no {
    show "the server refused, but the program kept going: that is data, not a crash"
}

// a JSON endpoint, parsed for you
show ""
let repo = http.get_json("https://api.github.com/repos/python/cpython")
if repo.ok {
    show repo.data.full_name + " has " + str(repo.data.stargazers_count) + " stars"
    show "open issues: " + str(repo.data.open_issues_count)
}

// safe_get never stops the program, even with no network
let offline = http.safe_get("https://this-host-does-not-exist.invalid/")
if offline.ok == no {
    show "safe_get said: " + str(get(offline, "error", "status " + str(offline.status)))
}
