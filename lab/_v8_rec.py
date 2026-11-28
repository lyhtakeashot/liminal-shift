import json,os
R=r"D:\Desktop\VibeCoding\godot_project\github_game_off_shift\shift"
d=json.load(open(os.path.join(R,"_ref","houses","houses_data.json"),encoding="utf-8"))
for h in d:
    if h["id"] in ("lu_house","lu_a2","lu_a3","zhou_house","zhou_a2","zhou_a3","zhou_a4","zheng_a4","shen_a1","shen_a2","shen_a3","shen_a4","shen_a5"):
        print(h["id"], "| name=",h.get("name"), "| lot=",h.get("lot"), "| wings=",h.get("wings"), "| doors=",h.get("doors"), "| gate=",h.get("gate"), "| partitions=",len(h.get("partitions",[])),"| rooms=",len(h.get("rooms",[])),"| furn=",len(h.get("furniture",[])),"| clue=",h.get("clue"))
