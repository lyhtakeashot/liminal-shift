# -*- coding: utf-8 -*-
"""F2 · 只改 data/frames.json 里三个 hotspot 的 "diary" 值。

为什么要「文本级定点替换」而不是 json.load → json.dump：
  实测本文件的序列化**不是** Python json.dump 的任何 indent 产物 ——
  原文件把短数组写在行内（`"at": [464, 256],`），json.dump(indent=2) 会展开成四行，
  字节数 219183 → 219435，12228 行 → 12249 行。`json.dumps` 的 indent 只作用在容器上、
  没有「短容器行进内联」的档，所以**任何 dump 都复现不了原文件**
  （indent=1/2/4/None 全试过，见 lab/_out_f2_roundtrip.txt）。
  任务书要求「其余字节一个都不许动」⇒ 只能在原文上替换那三个值，然后用结构 diff 证明
  只有 diary 叶子变了（见本脚本的 verify 部分）。

用法：
    python lab/_f2_frames_patch.py            # 只报告，不写盘
    python lab/_f2_frames_patch.py --write    # 真的写盘
"""
import json
import sys
import io

PATH = "data/frames.json"

# 帧 id → 新的 diary 值（剧情依据见 docs/FEEDBACK-fixbatch1-F2.md）
NEW_VALUES = {
    "a1_1926": "mill_fake",
    "a2_1951": "mill_fake",
    # a3_1976 保持 "mill"（两本对照，真本已从暗龛出土）
}

OLD_LINE_TMPL = '          "diary": "mill",'


def load_doc(raw):
    return json.loads(raw.decode("utf-8"))


def diary_leaves(doc):
    """(帧序号, 帧 id, hotspot 序号) -> diary 值"""
    out = {}
    for i, f in enumerate(doc.get("frames", [])):
        for j, h in enumerate(f.get("hotspots", [])):
            if "diary" in h:
                out[(i, str(f.get("id", "?")), j)] = h["diary"]
    return out


def structural_diff(a, b, path="", out=None):
    """只收集叶子差异（值不同 / 一边有一边无）。返回 [(path, a, b), ...]"""
    if out is None:
        out = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a:
                out.append((path + "/" + str(k), "<缺失>", b[k]))
            elif k not in b:
                out.append((path + "/" + str(k), a[k], "<缺失>"))
            else:
                structural_diff(a[k], b[k], path + "/" + str(k), out)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            out.append((path + "/len", len(a), len(b)))
            return out
        for i in range(len(a)):
            structural_diff(a[i], b[i], path + "/%d" % i, out)
    else:
        if a != b:
            out.append((path, a, b))
    return out


def main():
    write = "--write" in sys.argv
    raw = open(PATH, "rb").read()
    doc_old = load_doc(raw)

    # ---- 1. 定位三个 "diary" 行（并确认它们与帧一一对应）----
    lines = raw.decode("utf-8").split("\n")
    hit_rows = [i for i, ln in enumerate(lines) if ln == OLD_LINE_TMPL]
    print("diary 行（0 基）：", hit_rows)

    leaf_map = diary_leaves(doc_old)
    print("改动前 diary 叶子：")
    for k in sorted(leaf_map):
        print("  frame#%d %s hotspot#%d -> %r" % (k[0], k[1], k[2], leaf_map[k]))

    if len(hit_rows) != len(leaf_map) or len(hit_rows) != 3:
        print("FAIL：行数(%d) 与 diary 叶子数(%d) 对不上，停手" % (len(hit_rows), len(leaf_map)))
        return 1

    # 每行归属：diary 行**下一行**必须是该帧 hotspot 的 text（frames.json 里日记热点
    # 的键序是 pos/title/reach/diary/text，text 逐帧不同，正好当指纹用）。
    order = sorted(leaf_map)
    for n, row in enumerate(hit_rows):
        idx, fid, hidx = order[n]
        expect_text = doc_old["frames"][idx]["hotspots"][hidx]["text"]
        expect = '          "text": "%s"' % expect_text
        ok = lines[row + 1] == expect
        print("  行 %d 归属 %s：%s" % (row, fid, "OK" if ok else "MISMATCH"))
        if not ok:
            print("FAIL：行 %d 下一行不是 %s 的 text" % (row, fid))
            print("      实际：%r" % lines[row + 1])
            print("      期望：%r" % expect)
            return 1

    # ---- 2. 逐行替换（只动要改的帧）----
    new_lines = list(lines)
    changed = []
    for n, (idx, fid, hidx) in enumerate(order):
        if fid not in NEW_VALUES:
            continue
        row = hit_rows[n]
        newv = NEW_VALUES[fid]
        new_lines[row] = '          "diary": "%s",' % newv
        changed.append((fid, row, leaf_map[(idx, fid, hidx)], newv))
        print("  改 %s 行 %d：mill -> %s" % (fid, row, newv))

    new_raw = "\n".join(new_lines).encode("utf-8")

    # ---- 3. 校验 A：字节级 diff 只落在被改的行上 ----
    if len(new_raw) != len(raw):
        # 非等长不要紧，但要证明只差这些行
        pass
    old_b = raw.split(b"\n")
    new_b = new_raw.split(b"\n")
    print("\n字节级：原 %d 字节 / %d 行，新 %d 字节 / %d 行"
          % (len(raw), len(old_b), len(new_raw), len(new_b)))
    if len(old_b) != len(new_b):
        print("FAIL：行数变了")
        return 1
    diff_rows = [i for i in range(len(old_b)) if old_b[i] != new_b[i]]
    print("  内容有变化的行：", diff_rows)
    if diff_rows != sorted(r for _, r, _, _ in changed):
        print("FAIL：变化的行与预期不符")
        return 1

    # ---- 4. 校验 B：结构 diff 只有 diary 那几条 ----
    doc_new = load_doc(new_raw)
    diffs = structural_diff(doc_old, doc_new)
    print("\n结构 diff（%d 条）：" % len(diffs))
    for p, a, b in diffs:
        print("  %s：%r -> %r" % (p, a, b))
    bad = [d for d in diffs if not d[0].endswith("/diary")]
    if bad:
        print("FAIL：diary 之外的叶子变了：", bad)
        return 1
    if len(diffs) != len(changed):
        print("FAIL：diff 条数 %d != 改动条数 %d" % (len(diffs), len(changed)))
        return 1

    # ---- 5. 校验 C：新叶子值 = 设定值，且 A3 仍是 mill ----
    leaf_new = diary_leaves(doc_new)
    print("\n改动后 diary 叶子：")
    for k in sorted(leaf_new):
        want = NEW_VALUES.get(k[1], "mill")
        flag = "OK" if leaf_new[k] == want else "FAIL"
        print("  frame#%d %s -> %r（期望 %r）%s" % (k[0], k[1], leaf_new[k], want, flag))
        if leaf_new[k] != want:
            return 1

    if write:
        with open(PATH, "wb") as f:
            f.write(new_raw)
        print("\n已写盘：%s" % PATH)
    else:
        print("\n（dry-run，没写盘；加 --write 才写）")
    print("F2_FRAMES_PATCH_OK")
    return 0


if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.exit(main())