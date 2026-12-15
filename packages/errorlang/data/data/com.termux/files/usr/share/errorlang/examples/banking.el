// banking.el — a small bank that remembers its customers
// run:  errorlang examples/banking.el
// data: ~/.errorlang/bank.json

let data_path = file.join(os.home(), ".errorlang", "bank.json")

// --- storage ------------------------------------------------------------
fn load() {
    if not file.exists(data_path) {
        give {"accounts": {}, "log": []}
    }
    let data = file.read_json(data_path)
    if not has(data, "accounts") { data.accounts = {} }
    if not has(data, "log") { data.log = [] }
    give data
}

fn save(db) {
    file.mkdir(file.dirname(data_path))
    file.write_json(data_path, db)
}

fn record(db, text) {
    push(db.log, time.stamp() + "  " + text)
}

fn next_id(db) {
    give "A" + pad_left(str(len(keys(db.accounts)) + 1), 4, "0")
}

// --- operations ---------------------------------------------------------
fn open_account(db) {
    let name = trim(input("  customer name> "))
    if name == "" {
        show "  a name is needed"
        give nothing
    }
    let id = next_id(db)
    db.accounts[id] = {"name": name, "balance": 0, "opened": time.stamp()}
    record(db, "opened " + id + " " + name)
    save(db)
    show "  opened " + id + " for " + name
    give id
}

fn find(db, id) {
    if not has(db.accounts, id) {
        show "  no account called " + id
        give nothing
    }
    give db.accounts[id]
}

fn deposit(db, id, amount) {
    let account = find(db, id)
    if account == nothing { give no }
    if amount <= 0 {
        show "  the amount must be above zero"
        give no
    }
    account.balance = account.balance + amount
    record(db, "deposit  " + id + " " + str(amount))
    save(db)
    show "  " + id + " now holds " + money(account.balance)
    give yes
}

fn withdraw(db, id, amount) {
    let account = find(db, id)
    if account == nothing { give no }
    if amount <= 0 {
        show "  the amount must be above zero"
        give no
    }
    if account.balance < amount {
        show "  not enough money: balance is " + money(account.balance)
        give no
    }
    account.balance = account.balance - amount
    record(db, "withdraw " + id + " " + str(amount))
    save(db)
    show "  " + id + " now holds " + money(account.balance)
    give yes
}

fn transfer(db, from_id, to_id, amount) {
    if not has(db.accounts, to_id) {
        show "  there is no account " + to_id
        give no
    }
    if withdraw(db, from_id, amount) == no { give no }
    let target = db.accounts[to_id]
    target.balance = target.balance + amount
    record(db, "transfer " + from_id + " -> " + to_id + " " + str(amount))
    save(db)
    show "  sent " + money(amount) + " to " + target.name
    give yes
}

fn show_accounts(db) {
    if len(keys(db.accounts)) == 0 {
        show "  no accounts yet"
        give nothing
    }
    show "  " + pad_right("id", 6) + pad_right("name", 18) + pad_left("balance", 14)
    for id in sort(keys(db.accounts)) {
        let account = db.accounts[id]
        show "  " + pad_right(id, 6) + pad_right(account.name, 18) +
             pad_left(money(account.balance), 14)
    }
}

fn read_amount() {
    let amount = num_or(trim(input("  amount> ")), nothing)
    if amount == nothing {
        show "  that is not a number"
        give 0
    }
    give amount
}

// --- menu ---------------------------------------------------------------
let db = load()
let running = yes

while running {
    show ""
    show "=== errorlang bank ==="
    show "  1 open account   2 deposit   3 withdraw"
    show "  4 transfer        5 balance   6 list accounts"
    show "  7 last activity   8 quit"
    let choice = trim(input("choice> "))

    if choice == "1" {
        open_account(db)
    } else if choice == "2" {
        let id = trim(input("  account id> "))
        deposit(db, id, read_amount())
    } else if choice == "3" {
        let id = trim(input("  account id> "))
        withdraw(db, id, read_amount())
    } else if choice == "4" {
        let from_id = trim(input("  from account> "))
        let to_id = trim(input("  to account> "))
        transfer(db, from_id, to_id, read_amount())
    } else if choice == "5" {
        let account = find(db, trim(input("  account id> ")))
        if account != nothing {
            show "  " + account.name + " holds " + money(account.balance)
        }
    } else if choice == "6" {
        show_accounts(db)
    } else if choice == "7" {
        let recent = slice(db.log, max([len(db.log) - 5, 0]))
        if len(recent) == 0 { show "  nothing logged yet" }
        for line in recent { show "  " + line }
    } else if choice == "8" {
        running = no
    } else {
        show "  pick 1 to 8"
    }
}

show "data saved in " + data_path
