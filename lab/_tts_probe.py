import sys,wave,array,math
sys.stdout.reconfigure(encoding="utf-8")
w=wave.open("lab/_tts_test.wav")
print("ch",w.getnchannels(),"sr",w.getframerate(),"w",w.getsampwidth(),"dur",round(w.getnframes()/w.getframerate(),2))
d=array.array('h'); d.frombytes(w.readframes(w.getnframes())); sr=w.getframerate(); ch=w.getnchannels()
mono=d[::ch]
print("peak",max(abs(x) for x in mono)/32768)
# 20ms 帧能量，找开头/结尾的异常（水印常是开头短促"嘟"）
hop=int(sr*0.02)
env=[]
for i in range(0,len(mono)-hop,hop):
    seg=mono[i:i+hop]; env.append(math.sqrt(sum(float(x)*x for x in seg)/hop)/32768)
print("first 25 frames:", " ".join("%.3f"%e for e in env[:25]))
print("last 15 frames:", " ".join("%.3f"%e for e in env[-15:]))
nz=[i for i,e in enumerate(env) if e>0.01]
print("first voiced frame",nz[0] if nz else None,"at",round((nz[0]*hop)/sr,2),"s" if nz else "")
