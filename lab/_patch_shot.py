p=r"lab\_npc_shot.gd"
t=open(p,encoding="utf-8").read()
t=t.replace("""	while int(main.tl.index) < 1:
		main.tl.step_time(1)""","""	# index 落在 start_frame(A5=4)，要往回退到 a2_1951
	while int(main.tl.index) > 1:
		main.tl.step_time(-1)""")
open(p,"w",encoding="utf-8",newline="\n").write(t)
print("patched")
