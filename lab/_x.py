import sys, importlib.util
sys.stdout.reconfigure(encoding="utf-8")
spec=importlib.util.spec_from_file_location("era","lab/_npc_era.py")
era=importlib.util.module_from_spec(spec); spec.loader.exec_module(era)
names=[n for n in dir(era) if n.isupper()]
print("globals:",[n for n in names if "SPEC" in n or "CFG" in n or "P" == n[-1]])
