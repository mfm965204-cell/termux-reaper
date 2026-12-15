// written in the shared syntax so both interpreters can run it
fn fib(n) {
    if n < 2 { give n }
    give fib(n - 1) + fib(n - 2)
}
show fib(22)
