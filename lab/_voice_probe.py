import sys,os,wave,glob
sys.stdout.reconfigure(encoding="utf-8")
for d in ["assets/village/_classmate","assets/village/_classmate/props","美术资产"]:
    n=sum(len(f) for _,_,f in os.walk(os.path.join(".",d))) if os.path.isdir(d) else -1
    print(f"{d}: {n} files")
print("--- voice files")
fs=sorted(glob.glob("assets/audio/voice/*.wav"))
print("count",len(fs))
w=wave.open(fs[0]); print(fs[0], w.getnchannels(), w.getframerate(), w.getsampwidth(), w.getnframes()/w.getframerate(),"s")
import array
w.rewind(); d=array.array('h'); d.frombytes(w.readframes(w.getnframes()))
sr=w.getframerate()
# 每秒能量 + 前 0.6s 的零交叉率（判"嘟嘟/蜂鸣"）
ch=w.getnchannels(); mono=d[::ch]
print("dur",round(len(mono)/sr,2))
import math
for i in range(0, min(len(mono), sr*int(len(mono)/sr)), sr):
    seg=mono[i:i+sr]
    rms=math.sqrt(sum(float(x)*x for x in seg)/len(seg))/32768
    print(f"  t={i//sr}s rms={rms:.3f}")
