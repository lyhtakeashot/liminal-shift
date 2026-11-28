import json,sys
sys.path.insert(0,"lab")
import _dress_verify as V
import _dress_v1 as D
doc=V.load_frames(); houses=V.load_houses(); frames=doc["frames"]
free,road,water,lot,field,solid=D.build_masks(frames,houses)
for name,shapes in (("山",D.mountain_shapes()),("围栏",D.fence_shapes())):
    cells=D.footprint_cells(shapes,houses)
    print(name,"shapes",len(shapes),"solid_cells",len(cells),
          "on_field",sum(1 for c in cells if c in field),
          "on_road",sum(1 for c in cells if c in road),
          "on_lot",sum(1 for c in cells if c in lot))
empt=[s for s in frames[0]["shapes"] if s["type"]=="house" and s.get("id","").startswith("empty_")]
print("empty_house_solid_cells",len(D.footprint_cells(empt,houses)))
print("per_house",[(s["id"],s["pos"]) for s in empt])
