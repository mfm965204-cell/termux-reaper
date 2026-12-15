// try_catch.el — errors are values you can catch
// run: errorlang examples/try_catch.el
//      errorlang --fast examples/try_catch.el

// 1. a runtime error stops nothing if you catch it
try {
    print 10 / 0
} catch err {
    print "caught:", err.code, "-", err.message
}

// 2. your own errors, raised on purpose
def withdraw(balance, amount) {
    if amount > balance {
        raise {"message": "not enough money", "code": "BANK01", "short": amount - balance}
    }
    return balance - amount
}

try {
    print "balance now", withdraw(100, 30)
    print "balance now", withdraw(100, 500)
} catch err {
    print "refused:", err.code, "-", err.message
    print "you are short by", err.short
}

// 3. catching a standard library error
try {
    print file.read("this-file-does-not-exist.txt")
} catch err {
    print "file problem:", err.code
}

// 4. an uncaught error still stops the program with the box
//    (uncomment the next line to see it)
// print missing_name

print "program finished normally"
