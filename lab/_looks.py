import sys, importlib.util
sys.stdout.reconfigure(encoding="utf-8")
spec=importlib.util.spec_from_file_location("era","lab/_npc_era.py")
era=importlib.util.module_from_spec(spec); spec.loader.exec_module(era)
print("HAIR_BLACK =", getattr(era,"HAIR_BLACK",None))
print("ramp(HAIR_BLACK) =", era.ramp(*era.HAIR_BLACK) if hasattr(era,"ramp") else "?")
for k,d in era.LOOKS.items():
    h=d.get("hair")
    print(k, "prop=",d.get("prop"), "hair=", h)
