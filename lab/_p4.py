import sys, re
sys.stdout.reconfigure(encoding="utf-8")
p="lab/_voice_post.py"; s=open(p,encoding="utf-8").read()
# 1) 换成第二轮（真音色）的原始文件
s=s.replace('src_dir = "lab/_tts_raw"','src_dir = "lab/_tts_raw2" if os.path.isdir("lab/_tts_raw2") else "lab/_tts_raw"')
# 2) 音高全部归 1.0：现在靠 MCP 的 voice 参数分音色，不再变调
s=re.sub(r'PITCH = \{.*?\n\}\n', 'PITCH = {}\n', s, flags=re.S)
s=s.replace('PITCH[(scene, i)]','PITCH.get((scene, i), 1.0)')
open(p,"w",encoding="utf-8",newline="").write(s)
print("patched", "PITCH = {}" in s, 'src_dir' in s)
