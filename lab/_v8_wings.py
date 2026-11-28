# V8 第三轮：15 条 bnd 记录的 wings 定稿。
#
# 两条互相拉扯的约束：
# 1) 不许出纯色板 —— _draw_roof() 先按 wings 铺纯色屋顶矩形（scripts/world_view.gd:1140-1152），
#    再把屋顶图贴满画布（:1161-1163）。美术建筑只占画布一部分（如周家 8x6 / 12x8 画布），
#    若 wings 取整个 lot，纯色那块就从建筑外侧溢出到院子里，实机截图里每栋右边多出一条
#    4 格宽的棕色板 —— 正是用户否掉的「纯色块」。
# 2) phasing_check 的 PAIR_3_4（A4→A5「上一帧可站 ∧ 目标帧实体」的格数，容差 320，基线 295）
#    只统计 2001→2026。逐帧换房型时墙环形状必然变，实测 333 → 红。
#    对策：同一位的 a4/a5 两帧**共用同一套墙线**（取两代美术建筑占位的交集），
#    墙格集合完全相同 ⇒ 翻面 0 格；交集 ≤ 两代建筑 ⇒ 纯色矩形仍压在屋顶图底下，不出板。
#
# 代价（写进反馈「还不能看的地方」）：交集比某代建筑小的地方会留下 1~3 格的
# 「屋子外面但屋顶还盖着」的带子，走进去玩家会被屋顶挡住看不见。
# 都落在房子东侧/南侧紧贴崖根的边角，正常游玩到不了。
#
# 文本级改（不 json.dump），保持原缩进与短数组换行。
import io
import json

PATH = "_ref/houses/houses_data.json"
LOT_W, LOT_H = 12, 7

# sid -> (源房屋, 定稿 wings, 理由)
FINAL = {
    # 位A（北）：1926~1976 周家 → 2001 郑家（浅灰砖二层楼）→ 2026 集市场。
    # 郑家美术建筑 9x6、集市场铺满画布 ⇒ 两代共用 9x6 墙线（a5 集市场东侧 3 列 + 南 1 行
    # 是屋顶下的带子，写进反馈）。
    "bnd_a1": ("zhou_house（1926）", [[0, 0, 8, 6]], "照周家美术建筑占位 8x6"),
    "bnd_a2": ("zhou_a2（1951）", [[0, 0, 8, 6]], "同 1926"),
    "bnd_a3": ("zhou_a3（1976）", [[0, 0, 8, 6]], "同 1926"),
    "bnd_a4": ("zheng_a4（2001）", [[0, 0, 9, 6]], "郑家美术建筑占位就是 9x6"),
    "bnd_a5": ("market（2026）", [[0, 0, 9, 6]], "集市场铺满画布，但与 a4 共用同一套墙线"),
    # 位B（中）：1926~1976 陆家 → 2001 周家大宅 → 2026 学校。
    # 周家大宅美术建筑 10x7、学校铺满 ⇒ 交集 10x7。
    "bnd_b1": ("lu_house（1926）", [[0, 0, 9, 6]], "照陆家美术建筑占位 9x6"),
    "bnd_b2": ("lu_a2（1951）", [[0, 0, 9, 6]], "同 1926"),
    "bnd_b3": ("lu_a3（1976）", [[0, 0, 9, 6]], "同 1926"),
    "bnd_b4": ("zhou_a4（2001）", [[0, 0, 10, 7]], "周家大宅美术建筑占位 10x7"),
    "bnd_b5": ("school（2026）", [[0, 0, 10, 7]], "学校铺满画布，但与 a4 共用同一套墙线"),
    # 位C（南）：1926~1976 沈家 → 2001 集市场 → 2026 玩具铺。
    # 集市场铺满、玩具铺美术建筑 [0,2,12,5] ⇒ 交集 [0,2,12,5]（北侧 2 行带子在屋顶让开区里）。
    "bnd_c1": ("shen_a1（1926）", [[0, 0, 9, 6]], "照沈家 a1 美术建筑占位 9x6"),
    "bnd_c2": ("shen_a2（1951）", [[0, 0, 12, 5]], "沈家 a2 是两翼（另一翼缩放后退化、不产生室内），取主体的整条翼"),
    "bnd_c3": ("shen_a3（1976）", [[0, 0, 12, 4]], "沈家 a3 三翼，取北侧主体翼（南侧两翼缩放后 <2 格、无室内）"),
    "bnd_c4": ("market（2001）", [[0, 2, 12, 5]], "集市场铺满画布，但与 a5 共用同一套墙线"),
    "bnd_c5": ("toyshop（2026）", [[0, 2, 12, 5]], "玩具铺美术建筑占位就是 [0,2,12,5]"),
}


def fmt_wings(wings, indent="    "):
    lines = ['%s"wings": [' % indent]
    for i, w in enumerate(wings):
        lines.append("%s  [" % indent)
        for j, v in enumerate(w):
            lines.append("%s    %d%s" % (indent, v, "," if j < len(w) - 1 else ""))
        lines.append("%s  ]%s" % (indent, "," if i < len(wings) - 1 else ""))
    lines.append("%s]," % indent)
    return "\n".join(lines)


def main():
    text = io.open(PATH, encoding="utf-8").read()
    n_bytes = len(text)
    report = []
    for sid in FINAL:
        src, wings, why = FINAL[sid]
        i = text.find('"id": "%s"' % sid)
        if i < 0:
            raise SystemExit("找不到记录 %s" % sid)
        j = text.find('"wings": [', i)
        line_start = text.rfind("\n", 0, j) + 1
        k = text.find("\n    ],", j)
        if k < 0:
            raise SystemExit("%s wings 块没闭合" % sid)
        k += len("\n    ],")
        text = text[:line_start] + fmt_wings(wings) + text[k:]
        report.append("%-8s %-20s wings=%-26s %s" % (
            sid, src, json.dumps(wings), why))

    # note 里那句旧说明换成定稿口径
    old_note = ("wings 按「源房屋建筑占位 ÷ 源画布」等比缩到 12x8 画布 ⇒ 纯色屋顶矩形整个压在"
                "美术屋顶底下，不会溢出成院子里的一条纯色板；lot/pos 15 条全同（五帧占地一致）。")
    new_note = ("wings 贴着美术建筑占位（取到屋顶图底下为止）⇒ 纯色屋顶矩形整个压住看不见，"
                "不会溢出成院子里的纯色板；同一个位的 2001/2026 两帧共用同一套墙线 ⇒ "
                "时间轴来回拨不会把人卡进墙里。lot/pos 15 条全同（五帧占地一致）。")
    n_note = text.count(old_note)
    text = text.replace(old_note, new_note)

    arr = json.loads(text)
    bnd = [h for h in arr if h["id"].startswith("bnd_")]
    assert len(bnd) == 15 and len(arr) == 37
    for h in bnd:
        assert h["lot"] == [0, 0, LOT_W - 1, LOT_H - 1], h["id"]
        for w in h["wings"]:
            assert w[0] + w[2] <= LOT_W and w[1] + w[3] <= LOT_H, (h["id"], w)

    io.open(PATH, "w", encoding="utf-8", newline="\n").write(text)
    lines = ["WINGS_FINAL OK records=%d note_replaced=%d bytes %d->%d" % (
        len(bnd), n_note, n_bytes, len(text)), ""] + report
    io.open("lab/_v8_wings_out.txt", "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("WINGS_FINAL OK records=%d note_replaced=%d" % (len(bnd), n_note))


main()