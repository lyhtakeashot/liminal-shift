import sys, os, importlib.util, traceback
sys.stdout.reconfigure(encoding="utf-8")
spec=importlib.util.spec_from_file_location("era", "lab/_npc_era.py")
era=importlib.util.module_from_spec(spec); spec.loader.exec_module(era)
orig=era.put
def spy(im,x,y,c,*a,**k):
    if 1<=x<=4 and 7<=y<=12:
        st=[f"{f.name}:{f.lineno}" for f in traceback.extract_stack()[-4:-1]]
        print(f"put({x},{y})={c} <- {' <- '.join(reversed(st))}")
    return orig(im,x,y,c,*a,**k)
era.put=spy
era.build("w2","a1_1926")
