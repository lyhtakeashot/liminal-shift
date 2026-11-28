"""A1 BRIDGE: add one "scene" key to each of the 7 hearsay zones in data/frames.json.

Byte-level, line-based insertion (no re-serialisation): the only textual change
must be 7 added lines. Self-checks (abort on any failure):
  1. the 7 `"who"` lines found in document order match the expected list
  2. their owning frames match the expected frames
  3. the result parses as JSON
  4. new tree with every "scene" key stripped == old tree (dict-order-preserving dumps)
  5. exactly 7 lines added, 0 changed, 0 removed
Usage: python lab/_a1_frames_scene.py [--write]
"""
import json
import sys

PATH = "data/frames.json"

# 任务书 §2.3 的表，按 frames.json 里的出现顺序
PLAN = [
    ("a1_1926", "坝上", "a1_bang"),
    ("a2_1951", "老井边", "a2_well"),
    ("a2_1951", "田边", "a2_field"),
    ("a3_1976", "田边", "a3_field"),
    ("a4_2001", "超市工地外", "a4_site"),
    ("a4_2001", "田边", "a4_field"),
    ("a5_2026", "路口", "a5_road"),
]

with open(PATH, "r", encoding="utf-8", newline="") as f:
    old_text = f.read()
assert "\r" not in old_text, "frames.json must stay LF"

lines = old_text.split("\n")

# 1) 现有的 hearsay 是否已经是 7 条、且"scene"一个都没有
doc = json.loads(old_text)
zones = []
for fr in doc["frames"]:
    for z in fr.get("hearsay", []):
        zones.append((fr["id"], z["who"], z))
assert len(zones) == 7, "expect 7 hearsay zones, got %d" % len(zones)
assert all("scene" not in z for _, _, z in zones), "a scene key already exists"
got = [(fid, who) for fid, who, _ in zones]
want = [(fid, who) for fid, who, _ in PLAN]
assert got == want, "zone order/who mismatch:\n got=%s\nwant=%s" % (got, want)

# 2) 找到每条 zone 的 "who" 行（顺序必须和 PLAN 对上），在它前面插 "scene"
out = []
who_i = 0
cur_frame = ""
inserted = 0
for ln in lines:
    stripped = ln.strip()
    if ln.startswith('      "id": "') and ln.endswith('",'):
        cur_frame = stripped[len('"id": "'):-2]
    if stripped.startswith('"who": "') and who_i < len(PLAN):
        fid, who, scene = PLAN[who_i]
        if cur_frame != fid or stripped != '"who": "%s",' % who:
            sys.exit("ABORT at zone %d: frame=%r line=%r (want %r / %r)"
                     % (who_i, cur_frame, stripped, fid, who))
        out.append('          "scene": "%s",' % scene)
        inserted += 1
        who_i += 1
    out.append(ln)
assert who_i == 7, "only %d zones rewritten" % who_i
assert inserted == 7

new_text = "\n".join(out)

# 3) JSON 合法
new_doc = json.loads(new_text)

# 4) 除了 7 个 scene 键以外，树完全一致（保留键序的 dumps 对比）
stripped = json.loads(new_text)
for fr in stripped["frames"]:
    for z in fr.get("hearsay", []):
        z.pop("scene", None)
assert json.dumps(stripped, ensure_ascii=False) == json.dumps(doc, ensure_ascii=False), \
    "tree differs beyond the scene keys"

# 5) 文本层面：只多了 7 行
old_lines = old_text.split("\n")
assert len(new_text.split("\n")) == len(old_lines) + 7
diff_add = [l for l in new_text.split("\n") if l not in old_lines]
assert len(diff_add) == 7 and all(l.strip().startswith('"scene":') for l in diff_add), diff_add
# 去掉 7 个 scene 行后必须逐字节等于原文
assert "\n".join(l for l in new_text.split("\n") if not l.startswith('          "scene":')) == old_text

print("OK zones=7 inserted=7 bytes=%d -> %d (delta=%d)"
      % (len(old_text.encode("utf-8")), len(new_text.encode("utf-8")),
         len(new_text.encode("utf-8")) - len(old_text.encode("utf-8"))))
for fid, who, scene in PLAN:
    print("  %-9s %-6s -> %s" % (fid, who, scene))

if "--write" in sys.argv:
    with open(PATH, "w", encoding="utf-8", newline="") as f:
        f.write(new_text)
    print("WROTE", PATH)
else:
    print("DRY RUN (pass --write to apply)")