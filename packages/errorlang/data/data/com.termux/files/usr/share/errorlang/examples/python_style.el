# python_style.el — the same language, written the Python way
# run: errorlang examples/python_style.el
#
# Every keyword here is an alias: def / return / print / True / False / None /
# elif / break / continue all work, and so do fn / give / show / yes / no /
# nothing / stop / skip. Blocks use braces, statements need no semicolons.

def mean(values) {
    let total = 0
    for value in values {
        total += value
    }
    return total / len(values)
}

def classify(score) {
    if score >= 90 {
        return "distinction"
    } elif score >= 60 {
        return "first class"
    } elif score >= 35 {
        return "pass"
    } else {
        return "fail"
    }
}

def main() {
    let marks = [88, 42, 91, 35, 12, 76]
    print "marks:", marks
    print "mean:", round(mean(marks), 2)

    for mark in sort(marks) {
        print "  " + pad_left(str(mark), 3) + "  " + classify(mark)
    }

    let counts = {}
    for mark in marks {
        let grade = classify(mark)
        if has(counts, grade) {
            counts[grade] += 1
        } else {
            counts[grade] = 1
        }
    }
    print "summary:", counts
    print "best:", max(marks), " worst:", min(marks)

    # a function value, the Python way
    let double = def(x) { return x * 2 }
    print "doubled:", [double(1), double(2), double(3)]

    # break and continue, Python spelling
    let evens = []
    for mark in marks {
        if mark % 2 == 1 { continue }
        push(evens, mark)
    }
    print "evens:", evens
}

main()
