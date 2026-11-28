import io,re
p=r"lab\_v8_gen.py"
t=io.open(p,encoding="utf-8").read()
old_plan=t[t.index("PLAN = {"):t.index("YEARS = [")]
new_plan = '''PLAN = {
    "a": [("zhou", "a1", "周家"), ("zhou", "a2", "周家"), ("zhou", "a3", "周家"),
          ("zheng", "a4", "郑家"), ("market", "a4", "集市")],
    "b": [("lu", "a1", "陆家"), ("lu", "a2", "陆家"), ("lu", "a3", "陆家"),
          ("zhou", "a4", "周家"), ("school", "a5", "小学")],
    "c": [("shen", "a1", "沈家"), ("shen", "a2", "沈家"), ("shen", "a3", "沈家"),
          ("market", "a4", "集市"), ("toyshop", "a5", "玩具铺")],
}
# 15 条记录共用同一 wing = 整个 lot ⇒ 五帧实心格集合完全相同（B1 的字面口径），
# 也不会给 A4→A5 空气墙一致性（phasing_check PAIR_NEAR0_TOL=320）添新差值。
WINGS = [[0, 0, 12, 7]]
'''
t = t.replace(old_plan, new_plan)
t = t.replace('fam, texframe, wings, cname = PLAN[slot][fi]', 'fam, texframe, cname = PLAN[slot][fi]\n        wings = WINGS')
t = t.replace('"wings 由源房屋 wings bbox 按 12/源lot_w × 7/源lot_h 缩放取整（zhou 原生 1:1）。"',
              '"wings 取整个 lot（12x7）⇒ 15 个记录几何完全一致，五帧实心格集合 diff=0。"')
io.open(p,"w",encoding="utf-8",newline="\n").write(t)
print("patched")
