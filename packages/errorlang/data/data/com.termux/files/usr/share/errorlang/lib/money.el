# money — paise arithmetic with no floating point, so no rounding surprises.
# shamil "money"     then:  likho gst_of(134550, 18)

export kaam rupees_to_paise(rupees) { wapis_do rupees * 100 }

export kaam paise_to_rupees(paise) { wapis_do paise / 100 }

export kaam round_paise(paise) {
    agar paise >= 0 { wapis_do (paise + 50) / 100 * 100 }
    wapis_do (paise - 50) / 100 * 100
}

export kaam percent_of(paise, rate) { wapis_do (paise * rate + 50) / 100 }

export kaam gst_of(paise, rate) { wapis_do percent_of(paise, rate) }

export kaam with_gst(paise, rate) { wapis_do paise + gst_of(paise, rate) }

export kaam discount_of(paise, rate) { wapis_do percent_of(paise, rate) }

export kaam after_discount(paise, rate) { wapis_do paise - discount_of(paise, rate) }

export kaam split_share(paise, people) {
    agar people <= 0 { wapis_do 0 }
    wapis_do paise / people
}
