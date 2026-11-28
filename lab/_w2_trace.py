import sys, importlib.util
sys.stdout.reconfigure(encoding="utf-8")
spec=importlib.util.spec_from_file_location("era", r"lab/_npc_era.py")
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
def greys(im):
    p=im.load(); n=0
    for y in range(0,26):
        for x in range(0,22):
            c=p[x,y]
            if c[3]==0: continue
            r,g,b=c[:3]
            if max(r,g,b)-min(r,g,b)<=14 and 60<=r<=230: n+=1
    return n
print("base greys", greys(m.build("w2","a1_1926")))
orig_rb=m.readback
m.readback=lambda im,*a,**k: im
print("no-readback greys", greys(m.build("w2","a1_1926")))
m.readback=orig_rb
orig_fd=getattr(m,"flatten_darks",None)
if orig_fd:
    m.flatten_darks=lambda im,*a,**k: im
    print("no-flatten greys", greys(m.build("w2","a1_1926")))
    m.flatten_darks=orig_fd
