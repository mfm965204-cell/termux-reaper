// billing.el — build a shop invoice with discount and GST
// run:  errorlang examples/billing.el

let shop = "Sharma General Store"
let gst_rate = 18          // percent
let discount_rate = 10     // percent, only above 1000

let items = [
    {"name": "Rice 5kg",     "qty": 2, "price": 380},
    {"name": "Sunflower oil", "qty": 1, "price": 165.5},
    {"name": "Soap",          "qty": 4, "price": 45},
    {"name": "Tea powder",    "qty": 1, "price": 240}
]

// --- totals -------------------------------------------------------------
let subtotal = 0
let units = 0
for item in items {
    item.total = item.qty * item.price
    subtotal = subtotal + item.total
    units = units + item.qty
}

let discount = 0
if subtotal > 1000 {
    discount = subtotal * discount_rate / 100
}
let taxable = subtotal - discount
let gst = taxable * gst_rate / 100
let grand = taxable + gst

// --- the printed bill ---------------------------------------------------
fn line() {
    give repeat("-", 44)
}

let text = ""
text = text + pad_right(shop, 30) + pad_left("INVOICE", 14) + "\n"
text = text + pad_right("date: " + time.today(), 30) + pad_left("", 14) + "\n"
text = text + line() + "\n"
text = text + pad_right("item", 20) + pad_left("qty", 5) + pad_left("rate", 9) + pad_left("amount", 10) + "\n"
text = text + line() + "\n"

for item in items {
    text = text + pad_right(item.name, 20) +
           pad_left(str(item.qty), 5) +
           pad_left(num_fmt(item.price, 2), 9) +
           pad_left(num_fmt(item.total, 2), 10) + "\n"
}

text = text + line() + "\n"
text = text + pad_right("items: " + str(units), 44) + "\n"
text = text + pad_right("subtotal", 34) + pad_left(num_fmt(subtotal, 2), 10) + "\n"
if discount > 0 {
    text = text + pad_right("discount " + str(discount_rate) + "%", 34) +
           pad_left("-" + num_fmt(discount, 2), 10) + "\n"
}
text = text + pad_right("GST " + str(gst_rate) + "%", 34) + pad_left(num_fmt(gst, 2), 10) + "\n"
text = text + line() + "\n"
text = text + pad_right("TOTAL", 34) + pad_left(money(grand), 10) + "\n"
text = text + line() + "\n"
text = text + "thank you, come again\n"

show text

// --- save it ------------------------------------------------------------
let folder = file.join(os.home(), "errorlang-bills")
file.mkdir(folder)
let path = file.join(folder, "bill-" + time.date("%Y%m%d-%H%M%S") + ".txt")
file.write(path, text)
show "saved: " + path
show "grand total: " + money(grand) + "  (you saved " + money(discount) + ")"
