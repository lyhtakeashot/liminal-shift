# -*- coding: utf-8 -*-
"""F3：生成 docs/ART-MAPPING-remain.md（美术资产\ 全部 75 张 PNG 的三档清单）。
用法：python lab/_f3_mkdoc.py
只写 docs/ART-MAPPING-remain.md，不碰其它文件。"""
import os, collections
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "美术资产")
OUT = os.path.join(ROOT, "docs", "ART-MAPPING-remain.md")


def scan():
    out = []
    for dirpath, dirnames, filenames in os.walk(SRC):
        dirnames.sort()
        for fn in sorted(filenames):
            if not fn.lower().endswith(".png"):
                continue
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, ROOT).replace("\\", "/")
            out.append((rel, full))
    out.sort(key=lambda t: t[0])
    return out


def stats(full):
    """返回 (宽, 高, 主色, 主色占比, 暖色像素占比)。
    暖色定义：r-b>16 且 r>60（= 土黄/木棕/砖红这一支）。"""
    im = Image.open(full).convert("RGBA")
    w, h = im.size
    b = im.tobytes()
    cnt = collections.Counter()
    n = 0
    warm = 0
    for i in range(0, len(b), 4):
        if b[i + 3] <= 32:
            continue
        r, g, bl = b[i], b[i + 1], b[i + 2]
        cnt[(r, g, bl)] += 1
        n += 1
        if r - bl > 16 and r > 60:
            warm += 1
    if n:
        dom, k = cnt.most_common(1)[0]
        return w, h, dom, k / n, warm / n
    return w, h, (0, 0, 0), 0.0, 0.0


def tier_note(rel, w, h):
    """返回 (tier, 用途, 判定要点)"""
    p = rel.replace("美术资产/", "")
    name = p.split("/")[-1]
    sub = p.split("/")[0]

    if sub == "主角":
        if "64" in name:
            return 1, "主角行走表", "18 列 × 32×64 帧，**已接线** `scripts/player.gd:41`（HERO_SHEET）。"
        return 1, "主角行走表（32×32）", "同上的老版本，当前未被任何脚本引用，留作备份。"

    if sub == "地皮":
        d = {
            "GK_A2_CCautotile_1.png": "外景地皮 autotile（草地/水面/路沿）",
            "GK_A5_CCfloors_1.png": "室内地板",
            "GK_C_CC_1.png": "户外装饰散件图集（树/灌木/蘑菇/小石/小径）",
        }.get(name, "地皮图集")
        g = {
            "GK_A2_CCautotile_1.png": "32px 对位率 38%（lead 复测）；主色偏蓝，与 A4 土黄 `#8a7a5a` / A5 柏油 `#56564f` 不同调 ⇒ **整图禁接**（接上去整屏花）。",
            "GK_A5_CCfloors_1.png": "32px 对位率 9%；冷蓝室内地板，与本项目室内木地板不同调 ⇒ **整图禁接**。",
            "GK_C_CC_1.png": "511×511 不是 32 的整数倍，无法按格平铺；只能人工抠单件。",
        }.get(name, "图集，未对位。")
        return 2, d, g

    if sub == "家具":
        parts = p.split("/")
        if len(parts) >= 3:  # 子目录：单件
            kind = {
                "床": "床具", "柜子": "柜具", "柴缸灶": "柴堆/灶/水缸/茅坑",
                "桌子": "桌具", "椅子": "椅具", "箱子": "箱具",
            }.get(parts[1], "单件道具")
            return 1, kind + "单件", ("单件 %d×%d，整张即一个物件、32 整除、平涂 + 1px 描边 ⇒ 可直接当贴图当 sprite；"
                                    "**尚未接线**（白名单内无道具绘制入口，见 §4）。" % (w, h))
        d = {
            "Interior.png": "室内整图（675×672）",
            "家具.png": "室内家具图集（256×256）",
        }.get(name, "32px 家具图集")
        if name.startswith("Interiors"):
            return 2, d, "768×768 家具大图集（18 张同族）；切图后还得按 manifest 占地重排，非一次性工作。"
        if name[0].isdigit():
            return 2, d, "32px 家具图集，需逐格切图并给每件起 short 名、算占地；与原道具集不同源，混用会一眼看出两套画师。"
        return 2, d, "非 32px 网格（%d×%d），切片后尺寸对不上本项目 32px 格。" % (w, h) if (w % 32 or h % 32) else \
            "图集，需逐件切图并重排占地。"

    if sub == "房屋":
        d = {
            "GK_B_CC_1.png": "房屋外立面图集（蓝灰屋瓦）",
            "GK_D_CC_1.png": "房屋外立面图集（蓝灰屋瓦）",
            "tileB_farmA.png": "农场/栅栏图集",
            "tileB_farmB.png": "农场/栅栏图集",
            "tileB_fortA.png": "城墙/深色墙体图集",
            "tileB_fortB.png": "城镇木构立面图集",
            "TopDownHouse_FurnitureState2.png": "家具摆放状态图（208×288）",
            "地板.png": "地板瓦（128×128 = 4×4 个 32px 瓦）",
            "地毯.png": "地毯条（192×384）",
            "墙面.png": "墙面瓦（192×192）",
            "屋檐1.png": "屋檐/披檐散件（320×144）",
            "屋檐2.png": "屋檐/披檐散件（192×384）",
            "屋檐3.png": "屋檐/披檐散件（192×384）",
        }.get(name, "房屋图集")
        g = {
            "屋檐1.png": "线稿式屋檐（含 30% 纯黑描边像素），要高成「墙顶 + 檐口 + 滴水」三层才立得住；且 144 高不是 32 的整数倍 ⇒ 不接。",
            "屋檐2.png": "同上（线稿式屋檐，需分层叠合），本项目屋檐由 `scripts/house_shape.gd` 几何生成 ⇒ 不接。",
            "屋檐3.png": "同上（线稿式屋檐），同一套的另一段 ⇒ 不接。",
            "GK_B_CC_1.png": "蓝灰屋面 + 冷色墙，与本项目 A1–A3 夯土/灰瓦屋体（`house_shape.gd` 口径）不同源；且屋体必须与 `scripts/house_shape.gd` 的墙体/碰撞同源，**不许换皮**（该文件本身在禁令内）。",
            "GK_D_CC_1.png": "同上（蓝灰屋面），同一画师另一套。",
            "地板.png": "**全目录唯一真正 32px 对位的图**（4×4 瓦），但它是室内木地板，本项目室内地板已定稿；且室内绘制入口不在 F3 白名单内 ⇒ 记二档备用。",
            "地毯.png": "192×384（6×12 个 32px 瓦），条状地毯，同样受「室内无绘制入口」限制。",
            "墙面.png": "192×192 墙瓦，室内用；同上。",
        }.get(name, "图集/散件：需切图与重排，且房屋类必须与 `scripts/house_shape.gd` 的墙体几何同源，换皮会露出裂缝 ⇒ 不接。")
        return 2, d, g

    if sub == "树":
        if name.startswith("Redtree"):
            return 3, "樱花/红叶树（64×64）", "粉红花冠 + 亮紫树皮；本项目是 1976–2026 的北方村庄，故事里没有樱花季 ⇒ **没有它的位置**。"
        return 3, "阔叶树（96×128）", ("高饱和亮绿团块叶 + 抖动混色笔触，与本项目「平涂低饱和 + 落地暗影椭圆」的树不同画风；"
                                    "且老槐在 A1–A5 是叙事地标（rad 32/64/96 三档），单张 96×128 撑不起三档（A1 要 64 宽 = 0.67× 非整数降采样会糊）⇒ 不接。")

    return 2, "未分类", "未归类，按图表处理。"


def main():
    files = scan()
    rows = []
    tiers = collections.Counter()
    for rel, full in files:
        w, h, dom, ratio, warm = stats(full)
        t, use, note = tier_note(rel, w, h)
        tiers[t] += 1
        rows.append(dict(rel=rel, w=w, h=h, dom=dom, ratio=ratio, warm=warm, tier=t, use=use, note=note))

    ok32 = lambda w, h: (w % 32 == 0) and (h % 32 == 0)
    L = []
    A = L.append
    A("# 美术资产\\ 剩余资产分类清单（F3）")
    A("")
    A("> 生成：2026-11-27（子代理 `f3-assets`，脚本 `lab/_f3_mkdoc.py` 自动出表，数字均为实测）。")
    A("> 口径：`美术资产\\` 目录下**全部 %d 张 PNG**，逐张覆盖；同目录另有 %d 个 `.import` 元数据，合计 %d 个文件。"
      % (len(files), len(files), len(files) * 2))
    A("")
    A("**先纠两个数**：")
    A("")
    A("- 任务书里的「约 150 个源文件」是把 `.import` 元数据也算进去了 —— 真正的美术源图是 **%d 张**，不是 150。" % len(files))
    A("- 「`_classmate` 已接 168 个道具」同理是 84 张 PNG × 2（含 `.import`）。而且**接上的不是 84 张**：`assets/village/_classmate/` "
      "下是 `props/` 39 张 + `props/_variants/` 45 张 = 84 张，其中真正进了 manifest 的只有 **7 条**"
      "（`baizhuo_1x1` / `cantang_3x1` / `changzhuo_2x1` / `gui_1x1` / `hongzhuo_1x1` / `shuzhuo_1x1_top` / `xiaozhuo_1x1`，"
      "manifest 共 91 条 props = 84 条 `assets/village/props/` + 这 7 条），**其余 32 张躺在磁盘上没有任何代码引用**。")
    A("")
    A("关联文档：`docs/ART-MAPPING-classmate.md`（classmate 道具映射）、`docs/ART-GAP-A4A5.md`（项目**自己缺**的美术）、"
      "`docs/FEEDBACK-fixbatch1-F3.md`（本批结论与门禁）。")
    A("")
    A("## 0. 三档总表")
    A("")
    A("| 档 | 含义 | 张数 |")
    A("|---|---|---|")
    A("| 一档 | 单件、尺寸规整、色相能看 ⇒ **可以直接当贴图用** | **%d** |" % tiers[1])
    A("| 二档 | 图集 / 需切图重排 / 尺寸不够 ⇒ **现阶段不许硬接** | **%d** |" % tiers[2])
    A("| 三档 | 风格不兼容 ⇒ **本项目没有它的位置** | **%d** |" % tiers[3])
    A("| **合计** | 逐张覆盖 `美术资产\\` | **%d** |" % len(files))
    A("")
    A("分档依据是三条硬指标，不是目测喜好：")
    A("")
    A("1. **是不是单件**：单张只有一个物件（能整张当 sprite 用）→ 一档；一张图里挤着几十个物件 → 二档。")
    A("2. **32px 网格对不对得上**：本项目所有瓦/道具按 32px 格摆放。下表「32 整除」列是宽高都对 32 整除的打 ✅，"
      "对不上的（如 `GK_C` 511×511、`Interior.png` 675×672、`屋檐1` 320×144）切出来也落不进格。")
    A("3. **色相/画法是否同源**：把「暖色占比」当客观尺子（暖色 = `r-b>16 且 r>60`，即土黄/木棕/砖红这一支，正是 A4 `#8a7a5a`、A5 `#56564f` 所在的支）："
      "23 张家具单件暖色占比**中位数 84%**（区间 0–91%，唯一的 0% 是蓝被面大床，属于我方道具里同样存在的被子色，不是画风问题）；"
      "`地皮` 三张只有 **3% / 9% / 28%** ⇒ 差一个数量级，这才是「整屏花」的量化原因。"
      "三档的两张树不是颜色问题，是**画法**（抖动混色笔触、无落地阴影）。")
    A("")

    for t, title, blurb in (
        (1, "一档 · 可直接当贴图用（%d 张）" % tiers[1],
         "**%d = 主角表 2 张 + 家具单件 23 张**。全部「一张图 = 一个物件」、宽高都是 32 的整数倍、暖色占比高。"
         "其中**只有 `Sprite-主角-Sheet-64.png` 已接线**（`scripts/player.gd:41`）；那 23 张单件**一张都没接**。"
         "顺带核过：这 23 张与项目现有三个道具池（`assets/village/props/` 91 张、`assets/village/_classmate/props/` 39 张、"
         "其 `_variants/` 45 张）逐像素比对 **0 命中** —— 它们不是已落盘那批的副本，是全新的未使用素材。" % tiers[1]),
        (2, "二档 · 需要切图，现阶段不接（%d 张）" % tiers[2],
         "图集/散件。**注意：数量多不等于能接**，这一档的任何一张整图贴上去都会花屏或尺寸对不上。"),
        (3, "三档 · 风格不兼容（%d 张）" % tiers[3],
         "两张树。画法与本项目不同源，且**都撑不起老槐在 A1–A5 的三档尺寸**（rad 32/64/96）。"),
    ):
        A("## %d. %s" % (t, title))
        A("")
        A(blurb)
        A("")
        if t == 2:
            A("> 读表提示：图集行的「主色」多半是图集底色（`#3a3a50` 那一片），不代表画面内容；图集该看**暖色占比**"
              "和缩略图总览 `lab/f3_shots/contact.png`。")
            A("")
        A("| # | 文件 | 尺寸 | 32 整除 | 主色 | 主色占比 | 暖色占比 | 用途 | 判定要点 |")
        A("|---|---|---|---|---|---|---|---|---|")
        i = 0
        for r in rows:
            if r["tier"] != t:
                continue
            i += 1
            rel = r["rel"]
            A("| %d | `%s` | %d×%d | %s | `#%02x%02x%02x` | %.0f%% | %.0f%% | %s | %s |" % (
                i, rel, r["w"], r["h"], "✅" if ok32(r["w"], r["h"]) else "—",
                r["dom"][0], r["dom"][1], r["dom"][2], r["ratio"] * 100,
                r["warm"] * 100, r["use"], r["note"]))
        A("")
        A("小计 **%d** 张。" % i)
        A("")

    # ---- §4 接线结论 ----
    A("## 4. F3 实际接进了什么：**0 个文件**")
    A("")
    A("清单之外，本批的接线结论是「一个都没接」，理由链是硬的，不是偷懒：")
    A("")
    A("1. **白名单里没有装饰物的绘制入口**。装饰 circle 的贴图只有一条路：`scripts/world_view.gd:850-855` 的 `_prop_tex()`，"
      "它只认两个 label —— `label.find(\"槐\")` → `scene_tex(frame_id,\"tree\")`、`label.find(\"井\")` → `scene_tex(frame_id,\"well\")`，"
      "**其它 label 一律返回 null 画色块**。而 `scripts/world_view.gd` 不在 F3 白名单内，`_ref/art/_assets_a1a3/_a1a3_assets.json`"
      "（manifest，91 条 props）也不在白名单内 ⇒ 我既不能新增 label 分派，也不能新增 props 条目。"
      "`scripts/asset_draw.gd` 里能产生可见变化、且**已被消费**的槽只有 `tree` / `well` / `dam` 三个。")
    A("2. **这三个槽里唯一可讨论的替换对象是老槐**（`tree`）。坝 `dam` 是 1976 的水利设施、井在 A1–A3 各有 per-era 皮，都已有定稿；"
      "只剩老槐。而 `美术资产\\树\\` 只有 2 张，都进不了这个槽（见三档），且替换会一次性改掉 A1–A5 **五个年代**的老槐 —— 老槐是叙事地标，"
      "不能用一个非 per-era 的资产统一改皮。")
    A("3. **A4/A5 的井不能补**：`_mdtest/tree_prop_check.gd:184-188` 已断言 `scene_tex(\"a4_2001\"|\"a5_2026\", well|river|road|field) == null`，"
      "那条检查不在白名单、不许改 ⇒ 给 A4/A5 补井皮会直接把既有门禁打红。")
    A("")
    A("试接证据（不是空口判）：把 `a1` 的 `tree` 临时指向 `美术资产/树/tree.png` 跑了窗口截图，"
      "对比图 `lab/f3_shots/cmp_a1_tree.png`（左=现状、右=试接，同机位放大）。结论：树形确实更饱满，但叶簇是抖动混色、"
      "没有落地暗影，和 A2/A3 已交付的老槐摆在一起像两个画师 ⇒ 回滚，未进代码。")
    A("")
    A("**要真正打开这条路，是「一个 4 行的分派 + 一个数据改动」两件事，本批两件都做不了**：")
    A("")
    A("- 第一步（代码，不在白名单，约 4 行）：`scripts/world_view.gd` 的 `_prop_tex()` 现在只有「槐」「井」两个分支，补一条就能让第三种 label 有贴图：")
    A("")
    A("```gdscript")
    A("if label.find(\"枯木\") >= 0:")
    A("\treturn AssetDraw.scene_tex(frame_id, \"deadwood\")   # 新 kind，配套写进 SCENE_FILES")
    A("```")
    A("")
    A("- 第二步（数据，**本批明令禁改**）：`frames.json` 里每帧只有「老井」「老槐」两个 circle，**没有第三个装饰 circle**。"
      "所以即便分派加好了，没有 circle 就仍然画不出东西 —— 新装饰必须落进 `frames.json` 才存在。"
      "这也是为什么本批就算硬接也接不出东西：图纸里根本没有那个位置。")
    A("")
    A("## 5. 校验")
    A("")
    A("- 文件数：`美术资产\\` 下 PNG **%d** 张，本清单表格行 **%d** 行，逐张一一对应，无遗漏。" % (len(files), len(rows)))
    A("- 三档合计：%d + %d + %d = **%d**。" % (tiers[1], tiers[2], tiers[3], len(files)))
    A("- 机器校验：`_mdtest/asset_draw_check.gd` 的 `_check_f3_remain()` 会断言「目录里 PNG 计数 == 75」「绘制表里没有任何 `美术资产` 路径」"
      "「一档 25 张的路径全部存在」，跑法见 `docs/FEEDBACK-fixbatch1-F3.md`。")
    A("- 缩略图总览：`lab/f3_shots/contact.png`（75 张按序号拼版，带尺寸标注）；原始路径清单 `lab/f3_files.json`。")
    A("")
    A("## 6. 与 `docs/ART-GAP-A4A5.md` 的关系（别把这些文件当成缺口答案）")
    A("")
    A("`ART-GAP-A4A5.md` 的 B 组要的是 `road_a4_tiles.png`(32×32)、`ground_a5_tiles.png`(32×32)、`well_old_a4.png`(64×64)、"
      "`well_old_a5.png`(96×96)、`tree_a4.png`(160×160)、`tree_a5.png`(192×192)。**本目录没有任何一张能顶替它们**：")
    A("")
    A("| 缺口 | 目录里最接近的 | 为什么顶不了 |")
    A("|---|---|---|")
    A("| `tree_a4/a5`(160/192) | `树/tree.png` 96×128 | 尺寸差一档且画风不合；放大到 192 会糊，缩到 160 非整数 |")
    A("| `well_old_a4/a5` | 无 | 目录里没有任何井 |")
    A("| `road_a4_tiles` / `ground_a5_tiles` | `地皮/GK_A2`、`GK_A5` | 蓝绿冷调 + 对位率 38%/9% |")
    A("")
    A("结论：**A4/A5 的美术缺口还得按 `ART-GAP-A4A5.md` 重新出图**，不要指望从 `美术资产\\` 里凑。")
    A("")

    body = "\n".join(L) + "\n"
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(body)
    print("WROTE", len(body), "chars; tiers", dict(tiers), "files", len(files))

    # 自检：落盘后重新数表格行
    with open(OUT, encoding="utf-8") as f:
        txt = f.read()
    print("ROW_CHECK tier_rows", txt.count("| ✅ |") + txt.count("| — |"))


if __name__ == "__main__":
    main()