"""装饰草稿 v1 的「有没有围出死区」量化：逐帧自由格连通域对比（改前 vs 改后）。

口径：格心可站（与 D1 同一个 28px probe），4 邻接。
关心两件事：
  ① 最大连通域有没有变小到「把某片地圈死」；
  ② 连通域个数有没有暴涨（多出来的孤立区域 = 新装饰围出来的封闭口袋）。

改前基线来自 `git show HEAD:data/frames.json`（本脚本自己取，不依赖外部文件）。

用法： python lab/_dress_conn.py
"""
import json
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, "lab")
import _dress_verify as V


def components(free):
    """free: 150×112 bool（True=可站）。返回 (组件数, 最大面积, 面积分布前 8)。"""
    seen = [[False] * V.GW for _ in range(V.GH)]
    sizes = []
    for gy in range(V.GH):
        for gx in range(V.GW):
            if seen[gy][gx] or not free[gy][gx]:
                continue
            stack = [(gx, gy)]
            seen[gy][gx] = True
            n = 0
            while stack:
                cx, cy = stack.pop()
                n += 1
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = cx + dx, cy + dy
                    if 0 <= nx < V.GW and 0 <= ny < V.GH and free[ny][nx] and not seen[ny][nx]:
                        seen[ny][nx] = True
                        stack.append((nx, ny))
            sizes.append(n)
    sizes.sort(reverse=True)
    return len(sizes), (sizes[0] if sizes else 0), sizes[:8]


def report(tag, doc):
    frames = doc["frames"]
    houses = V.load_houses()
    ids = [f["id"] for f in frames]
    print(f"--- {tag} ---")
    for f in frames:
        rects = V.solid_rects_of_frame(f, houses)
        free = V.frame_freemap(rects)
        n, big, top = components(free)
        stand = sum(1 for row in free for v in row if v)
        print("  %-10s standable=%5d components=%3d largest=%5d top=%s" % (f["id"], stand, n, big, top))
    return ids


def main():
    after = json.load(open("data/frames.json", encoding="utf-8"))
    head = subprocess.run(
        ["git", "show", "HEAD:data/frames.json"],
        capture_output=True, check=True).stdout.decode("utf-8")
    before = json.loads(head)
    report("BEFORE (HEAD)", before)
    report("AFTER (working tree)", after)


if __name__ == "__main__":
    main()