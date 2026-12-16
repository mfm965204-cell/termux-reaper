# invoice.el — a billing tool compiled to a native binary
shamil "money"
shamil "mathx"

kaam line_item(qty, rate_paise) {
    wapis_do qty * rate_paise
}

kaam total_of(a, b, c) { wapis_do a + b + c }

maan_lo rice = line_item(2, 38000)
maan_lo oil = line_item(1, 16550)
maan_lo soap = line_item(4, 4500)
maan_lo subtotal = total_of(rice, oil, soap)
maan_lo gst = gst_of(subtotal, 18)

likho "rice :", rice
likho "oil  :", oil
likho "soap :", soap
likho "-----"
likho "subtotal:", subtotal, "paise"
likho "gst 18% :", gst, "paise"
likho "total    :", subtotal + gst, "paise"
likho "rounded  :", round_paise(subtotal + gst), "paise"
