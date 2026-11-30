import io,sys
src=r"lab\_out_map_view_check.txt"
lines=io.open(src,encoding="utf-8",errors="replace").read().splitlines()
keep=[l for l in lines if l.startswith(("PASS","FAIL","MAP_VIEW_CHECK","SCRIPT ERROR"))]
io.open(r"lab\_out_mv_excerpt.txt","w",encoding="utf-8").write("\n".join(keep))
print(len(keep))
