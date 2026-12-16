# libs.el — uses the three shipped libraries
shamil "mathx"
shamil "money"
shamil "rand"

likho "gcd(48,18):", gcd(48, 18)
likho "factorial(6):", factorial(6)
likho "fib(20):", fib(20)
likho "is_prime(97):", is_prime(97)
likho "gst_of(134550,18):", gst_of(134550, 18)
likho "with_gst(134550,18):", with_gst(134550, 18)

seed(42)
likho "rand:", next_int(100), next_between(1, 6)
