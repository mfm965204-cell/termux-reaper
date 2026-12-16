# fib.el — build with: errorlang build examples/urdu/fib.el
kaam fib(n) {
    agar n < 2 { wapis_do n }
    wapis_do fib(n - 1) + fib(n - 2)
}

ginti i se 0 tak 10 { likho i, fib(i) }
