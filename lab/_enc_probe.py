"""编码体检：找出被 PowerShell 重定向 / ANSI 转换毁掉的文件。

判据（任一命中即 BAD）：
  1. 不是合法 UTF-8（Godot 会整文件不加载，最难查）
  2. 出现连续 3 个及以上的 '?'（中文被替换成问号的典型形状）
  3. 文件里 '?' 占比超过 1%（正常代码里问号极少）

用法：
  python lab/_enc_probe.py              # 扫 scripts/ _mdtest/ lab/ 下所有 .gd
  python lab/_enc_probe.py a.gd b.gd    # 只查指定文件
退出码：有 BAD 则 1。
"""
import io
import os
import sys

ROOTS = ["scripts", "_mdtest", "lab"]
SKIP_DIRS = {"_clonecheck", ".godot", "build"}


def check(path: str):
    try:
        raw = open(path, "rb").read()
    except OSError as e:
        return f"READ_FAIL {e}", None

    problems = []
    try:
        raw.decode("utf-8")
    except UnicodeDecodeError as e:
        problems.append(f"NOT_UTF8@{e.start}")

    q_total = raw.count(b"\x3f")
    run = best = 0
    for b in raw:
        if b == 0x3F:
            run += 1
            best = max(best, run)
        else:
            run = 0
    if best >= 3:
        problems.append(f"Q_RUN_{best}")
    if len(raw) and q_total / len(raw) > 0.01:
        problems.append(f"Q_RATIO_{q_total / len(raw):.3%}")

    stat = f"{len(raw):7d}B 0x3f={q_total:4d} maxrun={best}"
    return (("BAD:" + ",".join(problems)) if problems else "OK"), stat


def main(argv):
    files = []
    for a in argv:
        if os.path.isfile(a):
            files.append(a)
    if not files:
        for root in ROOTS:
            for dirpath, dirnames, names in os.walk(root):
                dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
                for n in names:
                    if n.endswith(".gd"):
                        files.append(os.path.join(dirpath, n))

    bad = 0
    for f in sorted(files):
        verdict, stat = check(f)
        if verdict is None:
            print(f"{f:52s} {verdict}")
            bad += 1
            continue
        if verdict != "OK":
            print(f"{f:52s} {stat}  {verdict}")
            bad += 1
    print(f"ENC_PROBE files={len(files)} bad={bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))