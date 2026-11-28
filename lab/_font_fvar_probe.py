"""读取 TTF 的 fvar 轴信息（默认字重等），纯 struct，无 fonttools。

用法：python lab/_font_fvar_probe.py <ttf> [out.txt]
"""
import struct
import sys


def main():
    path = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else None
    data = open(path, "rb").read()
    num_tables = struct.unpack(">H", data[4:6])[0]
    tables = {}
    for i in range(num_tables):
        off = 12 + 16 * i
        tag = data[off:off + 4].decode("latin-1")
        t_off, t_len = struct.unpack(">II", data[off + 8:off + 16])
        tables[tag] = (t_off, t_len)
    lines = []
    if "fvar" not in tables:
        lines.append("NO_FVAR (static font)")
    else:
        base = tables["fvar"][0]
        (major, minor, axes_off, reserved, axis_count, axis_size,
         inst_count, inst_size) = struct.unpack(">HHHHHHHH", data[base:base + 16])
        lines.append("fvar version=%d.%d axisCount=%d instanceCount=%d"
                     % (major, minor, axis_count, inst_count))
        axes = []
        for i in range(axis_count):
            p = base + axes_off + i * axis_size
            tag = data[p:p + 4].decode("latin-1")
            mn, df, mx, flags, name_id = struct.unpack(">iiiHH", data[p + 4:p + 20])
            axes.append((tag, mn / 65536.0, df / 65536.0, mx / 65536.0, name_id))
            lines.append("axis %s min=%.1f default=%.1f max=%.1f" % (tag, mn / 65536.0, df / 65536.0, mx / 65536.0))
        lines.append("")
        lines.append("instances:")
        for i in range(inst_count):
            p = base + axes_off + axis_count * axis_size + i * inst_size
            subfamily_name_id, flags = struct.unpack(">HH", data[p:p + 4])
            coords = []
            for a in range(axis_count):
                v = struct.unpack(">i", data[p + 4 + 4 * a:p + 8 + 4 * a])[0] / 65536.0
                coords.append("%s=%.1f" % (axes[a][0], v))
            lines.append("  nameID=%d coords=%s" % (subfamily_name_id, " ".join(coords)))
    body = "\n".join(lines)
    if out:
        open(out, "w", encoding="utf-8").write(body)
        print("WROTE", out)
    else:
        print(body)


if __name__ == "__main__":
    main()