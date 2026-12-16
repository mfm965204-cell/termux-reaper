# rand — a small deterministic generator (linear congruential).
# shamil "rand"     then:  seed(42)  likho next_int(100)

maan_lo __rand_state = 12345

export kaam seed(value) { __rand_state = value }

export kaam next_int(limit) {
    __rand_state = (__rand_state * 1103515245 + 12345) % 2147483648
    agar limit <= 0 { wapis_do 0 }
    wapis_do __rand_state % limit
}

export kaam next_between(low, high) {
    agar high <= low { wapis_do low }
    wapis_do low + next_int(high - low + 1)
}
