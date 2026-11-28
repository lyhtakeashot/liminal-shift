import io,sys
sys.stdout.reconfigure(encoding="utf-8")
p="lab/_npc_era.py"; s=io.open(p,encoding="utf-8").read()
s=s.replace("HX_MALE = {6: 12, 7: 12, 8: 11, 9: 10, 10: 9, 11: 9, 12: 8}",
            "HX_MALE = {6: 10, 7: 9, 8: 8, 9: 7, 10: 6, 11: 5, 12: 4}",1)
io.open(p,"w",encoding="utf-8",newline="").write(s)
print("ok")
