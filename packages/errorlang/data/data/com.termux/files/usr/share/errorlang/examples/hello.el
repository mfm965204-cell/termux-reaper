// hello.el — a tour of the language in one file
// run:  errorlang examples/hello.el

let name = "world"
show "hello, " + name

// --- numbers and strings -----------------------------------------------
let x = 5
show "x = " + str(x), "x * 2 = " + str(x * 2), "x / 2 = " + str(x / 2)

// --- functions ---------------------------------------------------------
fn add(a, b) {
    give a + b
}

fn fact(n) {
    if n <= 1 { give 1 }
    give n * fact(n - 1)
}

show "add(5, 10) = " + str(add(x, 10))
show "5! = " + str(fact(5))

// --- lists -------------------------------------------------------------
let fruits = ["mango", "banana", "guava"]
push(fruits, "apple")
show "fruits:", fruits
show "first:", fruits[0], " last:", fruits[-1], " count:", len(fruits)
for fruit in sort(fruits) {
    show "  - " + fruit
}

// --- maps --------------------------------------------------------------
let person = {"name": "Asha", "city": "Pune", "age": 28}
person.age = person.age + 1
show person.name + " is " + str(person.age) + " and lives in " + person.city
show "fields:", keys(person)

// --- loops -------------------------------------------------------------
loop i from 0 to 4 {
    if i == 2 { skip }
    show "loop i = " + str(i)
}

let n = 0
while n < 3 {
    show "while n = " + str(n)
    n = n + 1
}

// --- builtins ----------------------------------------------------------
show "money:", money(1234567.5)
show "upper:", upper("errorlang")
show "split:", split("a,b,c", ",")
show "type:", type(fruits), type(12), type("s"), type(yes)

// --- libraries ---------------------------------------------------------
show "today:", time.today()
show "host platform:", os.platform(), "termux:", os.is_termux()
show "sqrt(144) =", math.sqrt(144)
show "random 1-6 =", math.random_int(1, 6)

// --- errors point at the exact spot ------------------------------------
// remove the // below and run again to see the error box
// show missing_variable
