let parts = []
loop i from 0 to 20000 {
    push(parts, "line " + str(i))
}
show len(parts), len(join(parts, ","))
