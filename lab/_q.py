import json,io
d=json.load(io.open(r"_ref/houses/houses_data.json",encoding="utf-8"))
print("defs:",len(d))
for h in d:
    print(h["id"], "lot=",h.get("lot"), "wings=",h.get("wings"), "gate=",h.get("gate"), "doors=",h.get("doors"),
          "demolished_n=",len(h.get("demolished",[])), "rooms_n=",len(h.get("rooms",[])), "furn_n=",len(h.get("furniture",[])))
