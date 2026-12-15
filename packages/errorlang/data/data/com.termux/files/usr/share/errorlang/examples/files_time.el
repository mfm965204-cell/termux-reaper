// files_time.el — save a note, read it back, time it
// run:  errorlang examples/files_time.el

let folder = file.join(os.home(), "errorlang-notes")
file.mkdir(folder)
let path = file.join(folder, "diary.txt")

show "folder: " + folder
show "exists: " + str(file.exists(path))

let started = time.clock()

// append three lines
file.write(path, "")
loop i from 1 to 4 {
    file.append(path, time.stamp() + "  note number " + str(i) + "\n")
    time.sleep(0.05)
}

// read them back
let lines = file.lines(path)
show "the file has " + str(len(lines)) + " lines"
for line in lines {
    show "  " + line
}

show "size: " + str(file.size(path)) + " bytes"
show "took: " + str(time.elapsed(started)) + "s"

// a tiny map saved as JSON
let settings = {"theme": "dark", "font": 14, "recent": lines}
file.write_json(file.join(folder, "settings.json"), settings)
let back = file.read_json(file.join(folder, "settings.json"))
show "settings round trip: theme=" + back.theme + " font=" + str(back.font)

// walk a folder
show "files here:"
for name in file.listdir(folder) {
    show "  " + name + "  (" + str(file.size(file.join(folder, name))) + " bytes)"
}

// clean up
file.remove(file.join(folder, "settings.json"))
show "cleaned up"
