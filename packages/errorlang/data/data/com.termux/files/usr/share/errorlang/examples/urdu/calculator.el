# calculator.el — a real calculator, compiled to a native binary.
#
#   errorlang build calculator.el -o calc && ./calc
#   (or just: errorlang calculator.el)
#
# Reads numbers from the keyboard, keeps a history, handles bad input and
# division by zero. No Python, no interpreter: this is machine code.

kaam menu_dikhao() {
    likho ""
    likho "===== errorlang calculator ====="
    likho "  1  jama       (+)      2  nikaalo   (-)"
    likho "  3  zarb       (*)      4  taqseem   (/)"
    likho "  5  baaqi      (%)      6  power     (^)"
    likho "  7  history             8  saaf karo"
    likho "  9  band karo"
    likho ""
}

kaam number_lo(sawal : string) : number {
    likho sawal
    wapis_do padho()
}

kaam power_do(base, exponent) {
    maan_lo result = 1
    maan_lo i = 0
    jab_tak i < exponent {
        result = result * base
        i ma 1 add karo
    }
    wapis_do result
}

maan_lo history = []
maan_lo chalta_hai = 1

likho "errorlang calculator — 9 dabao band karne ke liye"

jab_tak chalta_hai == 1 {
    menu_dikhao()
    likho "apna chunav likho (1-9):"
    maan_lo chunav = padho()

    agar chunav == 9 {
        chalta_hai = 0
    } warna_agar chunav == 7 {
        agar len(history) == 0 {
            likho "  abhi kuch nahi"
        } warna {
            likho "history:"
            maan_lo n = 0
            har line in history {
                n ma 1 add karo
                likho "  " + str(n) + ". " + line
            }
        }
    } warna_agar chunav == 8 {
        history = []
        likho "history saaf ho gayi"
    } warna_agar chunav == 1 ya chunav == 2 ya chunav == 3 ya chunav == 4 ya chunav == 5 ya chunav == 6 {
        maan_lo a = number_lo("pehla number likho:")
        maan_lo b = number_lo("dusra number likho:")
        maan_lo jawab = 0
        maan_lo nishan = "?"
        maan_lo theek = 1

        agar chunav == 1 { jawab = a + b  nishan = "+" }
        agar chunav == 2 { jawab = a - b  nishan = "-" }
        agar chunav == 3 { jawab = a * b  nishan = "*" }
        agar chunav == 4 {
            nishan = "/"
            agar b == 0 {
                likho "  0 se taqseem nahi hoti"
                theek = 0
            } warna {
                jawab = a / b
            }
        }
        agar chunav == 5 {
            nishan = "%"
            agar b == 0 {
                likho "  0 se baaqi nahi nikalti"
                theek = 0
            } warna {
                jawab = a % b
            }
        }
        agar chunav == 6 {
            nishan = "^"
            agar b < 0 {
                likho "  negative power abhi nahi"
                theek = 0
            } warna {
                jawab = power_do(a, b)
            }
        }

        agar theek == 1 {
            likho "  jawab: " + str(a) + " " + nishan + " " + str(b) + " = " + str(jawab)
            push(history, str(a) + " " + nishan + " " + str(b) + " = " + str(jawab))
        }
    } warna {
        likho "  1 se 9 ke darmiyan chuno"
    }
}

likho "band. aap ne " + str(len(history)) + " hisaab kiye."
