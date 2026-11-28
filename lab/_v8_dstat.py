import io
L=io.open(r"lab\_v8_diff.txt",encoding="utf-8-sig").read().split("\n")
add=[l for l in L if l.startswith("+") and not l.startswith("+++")]
rem=[l for l in L if l.startswith("-") and not l.startswith("---")]
print("add",len(add),"rem",len(rem))
out=[]
# 只打印不以常规 8 空格缩进开头的插入行（=异常重排）
for l in add:
    body=l[1:]
    if body.strip()=="{" and not body.startswith("        {"):
        out.append("ODD ADD: "+repr(l))
for l in rem:
    body=l[1:]
    if body.strip()=="{" and not body.startswith("        {"):
        out.append("ODD REM: "+repr(l))
out.append("odd count: %d"%len(out))
io.open(r"lab\_v8_dstat_out.txt","w",encoding="utf-8").write("\n".join(out[:60]))
