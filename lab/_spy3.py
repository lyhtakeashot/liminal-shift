import sys, importlib.util, traceback
sys.stdout.reconfigure(encoding="utf-8")
spec=importlib.util.spec_from_file_location("era","lab/_npc_era.py")
era=importlib.util.module_from_spec(spec); spec.loader.exec_module(era)
orig=era.put
def spy(im,x,y,c,*a,**k):
    if x<=3 and 2<=y<=9:
        st=[f"{f.name}:{f.lineno}" for f in traceback.extract_stack()[-5:-1]]
        print(f"({x},{y}) #%02x%02x%02x"%c[:3]," <- ".join(reversed(st)))
    return orig(im,x,y,c,*a,**k)
era.put=spy
era.build("w1","a1_1926")
