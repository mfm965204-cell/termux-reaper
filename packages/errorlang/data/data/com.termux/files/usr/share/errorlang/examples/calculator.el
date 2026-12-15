// calculator.el — a calculator that stays open
// run:  errorlang examples/calculator.el

fn ask_number(prompt) {
    let value = num_or(trim(input(prompt)), nothing)
    if value == nothing { show "  that is not a number, try again" }
    give value
}

fn show_result(label, value) {
    if value == nothing { give nothing }
    show "  " + label + " = " + str(value)
}

show "errorlang calculator"
let history = []
let running = yes

while running {
    show ""
    show "  1 add    2 subtract   3 multiply   4 divide"
    show "  5 percent of         6 power      7 square root"
    show "  8 history             9 quit"
    let choice = trim(input("choose> "))

    if choice == "9" {
        running = no
    } else if choice == "8" {
        if len(history) == 0 { show "  nothing yet" }
        for line in history { show "  " + line }
    } else if choice == "7" {
        let a = ask_number("number> ")
        if a != nothing {
            if a < 0 {
                show "  square root of a negative number has no answer"
            } else {
                let answer = math.sqrt(a)
                show_result("sqrt(" + str(a) + ")", answer)
                push(history, "sqrt(" + str(a) + ") = " + str(answer))
            }
        }
    } else if choice == "1" or choice == "2" or choice == "3" or choice == "4" {
        let a = ask_number("first number> ")
        let b = ask_number("second number> ")
        if a != nothing and b != nothing {
            let answer = nothing
            let sign = "?"
            if choice == "1" { answer = a + b  sign = "+" }
            if choice == "2" { answer = a - b  sign = "-" }
            if choice == "3" { answer = a * b  sign = "x" }
            if choice == "4" {
                sign = "/"
                if b == 0 {
                    show "  cannot divide by zero"
                } else {
                    answer = a / b
                }
            }
            show_result(str(a) + " " + sign + " " + str(b), answer)
            if answer != nothing {
                push(history, str(a) + " " + sign + " " + str(b) + " = " + str(answer))
            }
        }
    } else if choice == "5" {
        let part = ask_number("percent> ")
        let whole = ask_number("of> ")
        if part != nothing and whole != nothing {
            let answer = whole * part / 100
            show_result(str(part) + "% of " + str(whole), answer)
            push(history, str(part) + "% of " + str(whole) + " = " + str(answer))
        }
    } else if choice == "6" {
        let base = ask_number("base> ")
        let power = ask_number("power> ")
        if base != nothing and power != nothing {
            let answer = math.pow(base, power)
            show_result(str(base) + "^" + str(power), answer)
            push(history, str(base) + "^" + str(power) + " = " + str(answer))
        }
    } else {
        show "  pick 1 to 9"
    }
}

show "bye"
