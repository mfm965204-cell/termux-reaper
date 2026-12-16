# mathx — integer helpers, written in Errorlang and compiled into your program.
# shamil "mathx"     then:  likho gcd(48, 18)

export kaam abs(x) {
    agar x < 0 { wapis_do -x }
    wapis_do x
}

export kaam min(a, b) { agar a < b { wapis_do a } wapis_do b }

export kaam max(a, b) { agar a > b { wapis_do a } wapis_do b }

export kaam clamp(x, low, high) {
    agar x < low { wapis_do low }
    agar x > high { wapis_do high }
    wapis_do x
}

export kaam sign(x) {
    agar x < 0 { wapis_do -1 }
    agar x > 0 { wapis_do 1 }
    wapis_do 0
}

export kaam gcd(a, b) {
    jab_tak b > 0 {
        maan_lo t = b
        b = a % b
        a = t
    }
    wapis_do abs(a)
}

export kaam lcm(a, b) {
    agar a == 0 { wapis_do 0 }
    wapis_do abs(a * b) / gcd(a, b)
}

export kaam power(base, exponent) {
    maan_lo result = 1
    maan_lo i = 0
    jab_tak i < exponent {
        result = result * base
        i = i + 1
    }
    wapis_do result
}

export kaam factorial(n) {
    maan_lo result = 1
    maan_lo i = 2
    jab_tak i <= n {
        result = result * i
        i = i + 1
    }
    wapis_do result
}

export kaam fib(n) {
    agar n < 2 { wapis_do n }
    maan_lo a = 0
    maan_lo b = 1
    maan_lo i = 2
    jab_tak i <= n {
        maan_lo next = a + b
        a = b
        b = next
        i = i + 1
    }
    wapis_do b
}

export kaam is_even(n) { wapis_do n % 2 == 0 }

export kaam is_odd(n) { wapis_do n % 2 != 0 }

export kaam is_prime(n) {
    agar n < 2 { wapis_do nahi }
    agar n < 4 { wapis_do haan }
    agar n % 2 == 0 { wapis_do nahi }
    maan_lo d = 3
    jab_tak d * d <= n {
        agar n % d == 0 { wapis_do nahi }
        d = d + 2
    }
    wapis_do haan
}

export kaam digit_sum(n) {
    maan_lo total = 0
    maan_lo value = abs(n)
    jab_tak value > 0 {
        total = total + value % 10
        value = value / 10
    }
    wapis_do total
}

export kaam reverse_int(n) {
    maan_lo sign_value = 1
    maan_lo value = n
    agar value < 0 { sign_value = -1  value = -value }
    maan_lo out = 0
    jab_tak value > 0 {
        out = out * 10 + value % 10
        value = value / 10
    }
    wapis_do out * sign_value
}

export kaam sqrt_int(n) {
    agar n < 2 { wapis_do n }
    maan_lo low = 1
    maan_lo high = n / 2 + 1
    maan_lo best = 1
    jab_tak low <= high {
        maan_lo mid = (low + high) / 2
        agar mid * mid <= n {
            best = mid
            low = mid + 1
        } warna {
            high = mid - 1
        }
    }
    wapis_do best
}

export kaam comb(n, k) {
    agar k < 0 { wapis_do 0 }
    agar k > n { wapis_do 0 }
    maan_lo result = 1
    maan_lo i = 1
    jab_tak i <= k {
        result = result * (n - k + i) / i
        i = i + 1
    }
    wapis_do result
}

export kaam perm(n, k) {
    maan_lo result = 1
    maan_lo i = 0
    jab_tak i < k {
        result = result * (n - i)
        i = i + 1
    }
    wapis_do result
}
