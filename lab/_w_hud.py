# -*- coding: utf-8 -*-
import io
p = "scripts/hud.gd"
s = io.open(p, encoding="utf-8").read()
subs = [
 ('\t\thotspot_title = L10n.t(String(h.get("title", "")))\n\t\thotspot_text = L10n.t(String(h.get("text", "")))\n',
  '\t\thotspot_title = L10nS.l10n_t(String(h.get("title", "")))\n\t\thotspot_text = L10nS.l10n_t(String(h.get("text", "")))\n'),
 ('\tvar axis_name := "空间轴 · SPACE" if not time_mode else "时间轴 · TIME"\n',
  '\tvar axis_name := L10nS.l10n_t("空间轴 · SPACE") if not time_mode else L10nS.l10n_t("时间轴 · TIME")\n'),
 ('\tvar hint := "F11 全屏/小窗"\n',
  '\tvar hint := L10nS.l10n_t("F11 全屏/小窗")\n'),
 ('\t\ttxt = "虚化中 · A 往里 / D 往外（W/S 照旧推时间）" if time_mode else "虚化中 · A 往里 / D 往外"\n',
  '\t\ttxt = L10nS.l10n_t("虚化中 · A 往里 / D 往外（W/S 照旧推时间）") if time_mode else L10nS.l10n_t("虚化中 · A 往里 / D 往外")\n'),
 ('\t\ttxt = "已经是这一头了"\n', '\t\ttxt = L10nS.l10n_t("已经是这一头了")\n'),
 ('\t\ttxt = "W/S 推时间    SHIFT 回空间轴    E 检视"\n',
  '\t\ttxt = L10nS.l10n_t("W/S 推时间    SHIFT 回空间轴    E 检视")\n'),
 ('\t\ttxt = "WASD 走    SHIFT 进时间轴    E 检视"\n',
  '\t\ttxt = L10nS.l10n_t("WASD 走    SHIFT 进时间轴    E 检视")\n'),
]
for a, b in subs:
    assert s.count(a) == 1, (s.count(a), a[:40])
    s = s.replace(a, b)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("hud.gd ok")
