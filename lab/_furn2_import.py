#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""_furn2_import.py — §5 重导入姿势（Godot 4.7 不重扫被改写的 PNG，必须这样逼它）

为什么不能只跑 `godot --import`：
  Godot 判断「要不要重新导入」看的是目录条目/文件列表的变动。原地覆盖同一批
  PNG（文件数没变）时 `--import` 会认为无事可做，`.godot/imported/*.ctex` 保持旧内容
  —— 于是 png 在磁盘上是新的，游戏里跑的还是旧贴图（实机截图一模一样，很容易被骗）。

固定姿势（本机验证有效）：
  1) 往 props2 放一个临时 png → `--import`（目录条目 +1，触发整目录重扫）；
  2) 删掉临时 png（连同 .import）→ 再 `--import`；
  3) 之后实机截图才是新贴图。

输出一律重定向到文件再读（沙箱下捕管子进程 stdout 会 EPERM）。

用法:
  python lab/_furn2_import.py              # 只重导入
  python lab/_furn2_import.py --shoot      # 重导入 + 窗口模式实机截图
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GODOT = r"D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
PROPS = os.path.join(ROOT, "assets", "village", "props2")
TMP_PNG = os.path.join(PROPS, "zzz_reimport_probe_1x1.png")
LOG = os.path.join(ROOT, "lab", "_out_import_pose.txt")


def run(args, log):
    with open(log, "ab") as fh:
        fh.write(("\n=== %s\n" % " ".join(args[1:])).encode("utf-8"))
        fh.flush()
        rc = subprocess.call(args, cwd=ROOT, stdout=fh, stderr=fh)
    return rc


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    from PIL import Image

    if os.path.exists(LOG):
        os.remove(LOG)
    Image.new("RGBA", (32, 64), (0, 0, 0, 0)).save(TMP_PNG)
    rc1 = run([GODOT, "--headless", "--path", ".", "--import"], LOG)
    for p in (TMP_PNG, TMP_PNG + ".import"):
        if os.path.exists(p):
            os.remove(p)
    rc2 = run([GODOT, "--headless", "--path", ".", "--import"], LOG)
    print("IMPORT_POSE rc_pass1=%d rc_pass2=%d log=%s"
          % (rc1, rc2, os.path.relpath(LOG, ROOT)))
    if "--shoot" in sys.argv:
        slog = os.path.join(ROOT, "lab", "_out_furn2shot.txt")
        rc3 = run([GODOT, "--path", ".", "-s", "res://lab/_furn2_shot.gd"], slog)
        print("SHOOT rc=%d log=%s" % (rc3, os.path.relpath(slog, ROOT)))
    return 0


if __name__ == "__main__":
    sys.exit(main())