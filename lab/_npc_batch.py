"""批量用 qwen-media 的 edit 模式生成六张 NPC 大图（参考帧 = 主角侧身帧）。

    python lab/_npc_batch.py w2 m1 m2 w3 m3

产物：assets/npc_raw/<id>_edit.png（各 1 张）
说明：子进程 stdout 重定向到文件再读，避免沙箱拦管道。
"""

import base64
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")

NODE = r"C:\Users\lyh\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\node\bin\node.exe"
JS = r"D:\Documents\deepseek-harness\default-workspace\qwen-media.mjs"
REF = r"assets/npc_raw/_ref/hero_side_512.png"

LOCK = (
    "保持参考图里角色的 chibi 三头身比例（头约占全身三分之一、短粗四肢）、"
    "像素画的扁平色块渲染、每块材质最多三阶明暗、1px 深色描边、纯白背景不变，"
    "只更换角色设计。侧身站立、面朝画面右侧、双手交叠在身前，全身完整入画。"
)

WHO = {
    "w2": "一位 1950 年代中国北方农村的年轻媳妇：黑发在脑后挽成髻，靛紫色粗布夹袄，"
          "深靛蓝粗布长裤，灰布鞋，腰间系深色布带。",
    "m1": "一位 1950 年代中国北方农村的中年农场主：头戴发黄的麦秆草帽，土黄色粗布对襟短褂，"
          "袖子挽到小臂，深褐宽腿裤，裤脚卷起，脚穿黑布鞋，脸上留短须。",
    "m2": "一位 1950 年代中国北方农村的青年农民：深棕色短发，藏青色粗布短褂，"
          "深灰宽腿裤卷到脚踝，赤脚穿旧布鞋，身形结实。",
    "w3": "一位当代中国北方农村的老太太（七十多岁）：白发在脑后挽成低髻，深灰色针织开衫，"
          "里面一件暗红色棉布衬衫，深色长裤，黑布鞋，微微佝偻。",
    "m3": "一位当代中国北方农村的老汉（七十多岁）：花白短发，墨绿色夹克外套，"
          "里面一件灰白汗衫，深蓝长裤，旧胶鞋，手里揣在兜里。",
}


def run_one(rid):
    src = REF if rid != "w1" else REF
    b64 = "data:image/png;base64," + base64.b64encode(open(src, "rb").read()).decode()
    out = r"assets\npc_raw\%s_edit.png" % rid
    log = r"lab\_out_%s.txt" % rid
    cmd = [NODE, JS, "edit", b64, LOCK + WHO[rid], "--out", out]
    with open(log, "w", encoding="utf-8") as fh:
        rc = subprocess.run(cmd, stdout=fh, stderr=subprocess.STDOUT).returncode
    txt = open(log, encoding="utf-8", errors="replace").read().strip()
    ok = os.path.exists(out) and os.path.getsize(out) > 20000
    print("%s rc=%d ok=%s size=%s" % (rid, rc, ok, os.path.getsize(out) if os.path.exists(out) else "-"))
    if not ok:
        print("   ", txt[-400:].replace("\n", " | "))
    return ok


if __name__ == "__main__":
    ids = sys.argv[1:] or ["w2", "m1", "m2", "w3", "m3"]
    bad = [r for r in ids if not run_one(r)]
    print("DONE fail=%d %s" % (len(bad), bad))