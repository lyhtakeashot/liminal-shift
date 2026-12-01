import io
p = "docs/剩余工作流程表.md"
s = io.open(p, encoding="utf-8").read()
s = s.replace("）。## §10 2026-12-01", "）。\n\n## §10 2026-12-01")
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("fixed")
