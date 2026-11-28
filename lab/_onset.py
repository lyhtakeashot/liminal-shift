import sys, wave, array
sys.stdout.reconfigure(encoding="utf-8")
for n in ("a1_bang_0","a4_site_1","a5_road_2"):
    with wave.open(f"lab/_tts_post/{n}.wav","rb") as w:
        a=array.array("h"); a.frombytes(w.readframes(w.getnframes())); sr=w.getframerate()
    win=int(sr*0.02)
    e=[ (sum(float(v)*v for v in a[i:i+win])/win)**0.5/32768 for i in range(0,min(len(a),win*12),win)]
    print(n, "first240ms:", " ".join(f"{v:.3f}" for v in e))
