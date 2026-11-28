import io, sys
p = "docs/待解决事项.md"
add = io.open("lab/_append8.py", encoding="utf-8").read()
raw = io.open(p, encoding="utf-8").read()
io.open(p, "w", encoding="utf-8", newline="").write(raw.rstrip("\n") + "\n" + add.rstrip("\n") + "\n")
print("appended", len(add), "chars; total now", len(io.open(p, encoding="utf-8").read()))
