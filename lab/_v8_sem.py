import json, io
old=json.load(io.open(r"lab\_v8_bak_frames.json",encoding="utf-8"))
new=json.load(io.open(r"data\frames.json",encoding="utf-8"))
out=[]; ok=True
assert old["world"]==new["world"] and old["start_frame"]==new["start_frame"] and old["start_pos"]==new["start_pos"]
assert len(old["frames"])==len(new["frames"])
for fo,fn in zip(old["frames"],new["frames"]):
    meta_o={k:v for k,v in fo.items() if k not in ("shapes","hotspots")}
    meta_n={k:v for k,v in fn.items() if k not in ("shapes","hotspots")}
    if meta_o!=meta_n:
        ok=False; out.append("META DIFF %s: %s"%(fo["id"],[k for k in set(meta_o)|set(meta_n) if meta_o.get(k)!=meta_n.get(k)]))
    so=[s for s in fo["shapes"] if s.get("label") not in ("院墙","院门")]
    sn=[s for s in fn["shapes"] if not str(s.get("id","")).startswith("bnd_")]
    if so!=sn: ok=False; out.append("SHAPES DIFF "+fo["id"])
    ho=[h for h in fo["hotspots"] if not str(h.get("title","")).startswith("院门 · 东街")]
    if ho!=fn["hotspots"]: ok=False; out.append("HOTSPOTS DIFF "+fo["id"])
    ids=[s.get("id") for s in fn["shapes"]]
    b=[i for i,s in enumerate(fn["shapes"]) if str(s.get("id","")).startswith("bnd_")]
    real=[i for i,s in enumerate(fn["shapes"]) if s.get("type")=="house" and not str(s.get("id","")).startswith("bnd_")]
    out.append("%s: bnd 插入位置 %s，真房子位置 %s"%(fn["id"],b,real))
out.append("SEMANTIC OK" if ok else "SEMANTIC FAIL")
io.open(r"lab\_v8_sem.txt","w",encoding="utf-8").write("\n".join(out))
