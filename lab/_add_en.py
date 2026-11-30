import io,re,sys
sys.stdout.reconfigure(encoding="utf-8")
p="scripts/l10n_en.gd"
s=io.open(p,encoding="utf-8").read()
have=set(re.findall(r'^\s*"((?:[^"\\]|\\.)*)"\s*:', s, re.M))
want={
 "证物档案 · 证据清单":"Archive · Evidence",
 "已收集 %d 件 · %d 条观察":"%d items · %d observations",
 "尚未收集任何证物。":"No evidence collected yet.",
 "靠近场景里的物件按 E 检视，证物会自动入档。":"Walk up to an object and press E to inspect it. Evidence files itself.",
 "已记录 %d 次观察":"%d observation(s) on record",
 "磨坊 · %d":"Mill · %d",
 "学校 · %d":"School · %d",
 "《水簿》":"《The Water Ledger》",
 "《周有田往来账》":"《Zhou Youtian's Accounts》",
 "年份不详":"Year unknown",
 "世界已暂停 · 按 I 或 Esc 关闭档案":"World paused · press I or Esc to close the archive",
 "新证物：%s":"New evidence: %s",
 "新观察：%s":"New observation: %s",
 "↑↓ 滚动":"↑↓ scroll",
 "↑↓ 选择    Enter 详情    I/ESC 关闭":"↑↓ select    Enter details    I/Esc close",
 "↑↓ 滚动    Enter/ESC 回列表    I 关闭":"↑↓ scroll    Enter/Esc back    I close",
}
miss=[k for k in want if k not in have]
print("已有:",len(want)-len(miss),"  缺:",len(miss))
if miss:
    lines="\n".join('\t"%s": "%s",'%(k,want[k].replace('"','\\"')) for k in miss)
    # 插到最后一个 "}" 之前
    idx=s.rstrip().rfind("}")
    s=s[:idx]+lines+"\n"+s[idx:]
    io.open(p,"w",encoding="utf-8",newline="\n").write(s)
    print("appended",len(miss))
