import io,sys
sys.stdout.reconfigure(encoding="utf-8")
p="scripts/hearsay.gd"
s=io.open(p,encoding="utf-8").read()
if "func _t(zh: String)" not in s:
    anchor="func _start(z: Dictionary) -> void:"
    helper = (
        "# 语言切换：autoload `L10n` 在 `-s` 单测里注册晚于编译，直接写全局名会\n"
        "# `Compile Error: Identifier not found: L10n`（与 `Aud` 同一个坑）。\n"
        "# 所以运行时按节点名找，找不到就回中文原文——绝不返回空串。\n"
        "func _t(zh: String) -> String:\n"
        "\tvar l10n := get_node_or_null(\"/root/L10n\")\n"
        "\tif l10n == null and is_inside_tree():\n"
        "\t\tl10n = get_tree().root.get_node_or_null(\"L10n\")\n"
        "\tif l10n == null:\n"
        "\t\treturn zh\n"
        "\treturn String(l10n.call(\"t\", zh))\n"
        "\n\n")
    s=s.replace(anchor, helper+anchor,1)
    io.open(p,"w",encoding="utf-8",newline="\n").write(s)
    print("helper inserted")
else:
    print("helper exists")
