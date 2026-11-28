"""读取 TTF 的 name 表关键字段（无 fonttools，纯 struct）。

用法：python lab/_font_name_probe.py <ttf> [name.txt]
输出写 UTF-8 文件（Windows 控制台 GBK 会撞 UnicodeEncodeError）。
"""
import struct
import sys


def read_name_table(path):
    with open(path, "rb") as fh:
        data = fh.read()
    if data[:4] not in (b"\x00\x01\x00\x00", b"OTTO", b"true"):
        raise SystemExit("not a TTF/OTF: %r" % data[:4])
    num_tables = struct.unpack(">H", data[4:6])[0]
    tables = {}
    for i in range(num_tables):
        # sfnt 表目录记录是 16 字节：tag(4) + checksum(4) + offset(4) + length(4)
        off = 12 + 16 * i
        tag = data[off:off + 4].decode("latin-1")
        t_off, t_len = struct.unpack(">II", data[off + 8:off + 16])
        tables[tag] = (t_off, t_len)
    if "name" not in tables:
        raise SystemExit("no name table")
    t_off, _t_len = tables["name"]
    count, string_off = struct.unpack(">HH", data[t_off + 2:t_off + 6])
    records = {}
    for i in range(count):
        rec = t_off + 6 + 12 * i
        platform, encoding, language, name_id, length, offset = struct.unpack(
            ">HHHHHH", data[rec:rec + 12]
        )
        raw = data[t_off + string_off + offset: t_off + string_off + offset + length]
        if platform == 3 or (platform == 0):
            text = raw.decode("utf-16-be", errors="replace")
        else:
            text = raw.decode("latin-1", errors="replace")
        # 只保留 Windows en-US 优先，避免同一 id 被多语言覆盖
        if name_id not in records or (platform == 3 and language == 0x409):
            records[name_id] = (platform, encoding, language, text)
    return tables, records


def main():
    path = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else None
    tables, records = read_name_table(path)
    labels = {
        0: "copyright",
        1: "family",
        2: "subfamily",
        4: "full_name",
        5: "version",
        6: "postscript",
        7: "trademark",
        8: "manufacturer",
        9: "designer",
        11: "vendor_url",
        13: "license",
        14: "license_url",
        16: "typographic_family",
        17: "typographic_subfamily",
    }
    lines = ["== tables ==", ", ".join(sorted(tables))]
    lines.append("")
    lines.append("== name records ==")
    for name_id in sorted(records):
        platform, encoding, language, text = records[name_id]
        label = labels.get(name_id, "")
        text = text.replace("\r\n", "\n")
        lines.append("[%d %s] (platform=%d lang=0x%04X)" % (name_id, label, platform, language))
        lines.append(text)
        lines.append("")
    body = "\n".join(lines)
    if out:
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(body)
        print("WROTE %s (%d bytes)" % (out, len(body.encode("utf-8"))))
    else:
        print(body)


if __name__ == "__main__":
    main()