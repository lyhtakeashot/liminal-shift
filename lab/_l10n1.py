import sys
sys.stdout.reconfigure(encoding="utf-8")

def patch(p, pairs, must=True):
    s=open(p,encoding="utf-8").read()
    for a,b in pairs:
        if a not in s:
            print("MISS in",p,":",a[:40]); continue
        s=s.replace(a,b,1)
    open(p,"w",encoding="utf-8",newline="\n").write(s)
    print("patched",p)

# 1) autoload
patch("project.godot",[('Aud="*res://scripts/audio.gd"',
 'Aud="*res://scripts/audio.gd"\nL10n="*res://scripts/l10n.gd"')])

# 2) hud：检视框是全部 hotspot 文案的唯一渲染口
patch("scripts/hud.gd",[
 ('\t\thotspot_title = String(h.get("title", ""))\n\t\thotspot_text = String(h.get("text", ""))',
  '\t\thotspot_title = L10n.t(String(h.get("title", "")))\n\t\thotspot_text = L10n.t(String(h.get("text", "")))'),
])

# 3) hearsay：台词按行翻译（数据层仍是中文）
patch("scripts/hearsay.gd",[
 ('\t_lines = (z["lines"] as Array).duplicate()',
  '\t_lines = []\n\tfor raw in (z["lines"] as Array):\n\t\t_lines.append(L10n.t(String(raw)))'),
])
