# -*- coding: utf-8 -*-
import io
keys = ["起意者", "动手者", "算计而未动手者", "不知情者",
        "没有人被平反。因为没有人是无辜的。",
        "埋葬人数：%s。未寻获：一（陆文，民国十五年，下游）。",
        "假本 · 誊清", "真本 · 原稿", "校史室 · 旧账册", "老井 · 沥青补丁",
        "封皮上歪着一个「水」字", "第%s起无起意。", "已填 %d/%d"]
src = io.open("scripts/l10n_en.gd", encoding="utf-8").read()
out = io.open("lab/_q.txt", "w", encoding="utf-8", newline="\n")
import json
for k in keys:
    lit = json.dumps(k, ensure_ascii=False)
    i = src.find(lit + ":")
    if i < 0:
        out.write("MISS %s\n" % k); continue
    j = src.find("\n", i)
    out.write(src[i:j].strip() + "\n")
out.close()
print("ok")
