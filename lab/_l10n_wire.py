# -*- coding: utf-8 -*-
import io, re

def lex(text):
    out, i, n = [], 0, len(text)
    while i < n:
        c = text[i]
        if c == '#':
            j = text.find('\n', i)
            i = n if j < 0 else j
        elif c == '"':
            if text[i:i+3] == '"""':
                j = text.find('"""', i + 3)
                out.append((text[i+3:j], i)); i = j + 3
            else:
                i += 1; buf = []
                while i < n and text[i] != '"':
                    if text[i] == '\\':
                        e = text[i+1]
                        buf.append({'n':'\n','t':'\t','"':'"','\\':'\\'}.get(e, e)); i += 2
                    else:
                        buf.append(text[i]); i += 1
                out.append((''.join(buf), i)); i += 1
        else:
            i += 1
    return out

en_src = io.open("scripts/l10n_en.gd", encoding="utf-8").read()
toks = lex(en_src)
keys = set()
for val, pos in toks:
    if en_src[pos+1:pos+2] == ':':   # 紧跟冒号 ⇒ 这是 key
        keys.add(val)

files = ["scripts/hud.gd", "scripts/diary_view.gd", "scripts/ending_report.gd",
         "scripts/ending_form.gd", "scripts/ending_outro.gd", "scripts/title_screen.gd"]
pat = re.compile(r'(?:l10n_t|l10n_block|_tr)\(\s*"')
bad, cnt = [], 0
for f in files:
    src = io.open(f, encoding="utf-8").read()
    for m in pat.finditer(src):
        cnt += 1
        ls = src.rfind('\n', 0, m.start()) + 1
        le = src.find('\n', m.end())
        lits = lex(src[ls:le])
        if not lits:
            continue
        val = lits[0][0]
        if val and val not in keys:
            bad.append((f, src.count('\n', 0, m.start()) + 1, val))

out = []
out.append("keys in table    : %d" % len(keys))
out.append("l10n_t call sites: %d" % cnt)
out.append("MISSING KEYS     : %d" % len(bad))
for f, ln, v in bad:
    out.append("  %s:%d  %s" % (f, ln, v))
out.append("VERDICT %s" % ("PASS" if not bad else "FAIL"))
io.open("lab/_l10n_wire.txt", "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
print("done bad=%d" % len(bad))
