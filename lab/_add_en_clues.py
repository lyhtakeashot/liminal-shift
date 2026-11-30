import sys,io,json
sys.stdout.reconfigure(encoding="utf-8")
p="scripts/l10n_en.gd"
s=open(p,encoding="utf-8").read()
pairs=[
("牌位前供着两碗饭，筷子架在碗沿上。牌位底座侧面刻着一行小字：光绪二十六年立。",
 "Two bowls of rice are set before the tablets, chopsticks laid across the rims. On the side of the base a small line is carved: set up in the twenty-sixth year of Guangxu."),
("书桌上摊着一张地契草稿，墨还没干透。纸角画着一口井，位置和老井对得上。",
 "A draft of a land deed lies open on the desk, the ink not yet dry. In the corner of the sheet a well is sketched, and its position lines up with the old well."),
("灶台上吊着一块腌肉，锅盖扣着。灶膛里的灰是新的，拨开能看见没烧透的木炭。",
 "A piece of cured pork hangs over the stove, the pot lid set on tight. The ash in the firebox is fresh; pushed aside, half-burnt charcoal shows underneath."),
("八仙桌摆在当间，四条长凳缺了一条。桌面有一圈烫疤，像是长期放着一只铁壶。",
 "The square table stands in the middle of the room, one of its four benches missing. A ring is scorched into the top, as if an iron kettle sat there a long time."),
("灶台上摆着两只碗，碗底的饭已经干硬。灶膛是冷的，灰面上落了一层土。",
 "Two bowls stand on the stove, the rice at the bottom gone hard. The firebox is cold, a layer of dust settled over the ash."),
("电视上盖着钩花布，布上压着一张全家福。照片背面用钢笔写着：二〇〇〇，小学奠基。",
 "A crocheted cloth covers the television, a family photo laid on top of it. On the back of the photo, in fountain pen: 2000, primary school groundbreaking."),
("书桌玻璃板下压着成绩单和一张招聘启事。启事被剪掉一半，剩下的那半印着「沈氏物业」。",
 "Under the glass on the desk lie a school report and a job notice. The notice has been cut in half; the half that remains is printed with Shen Property Management."),
("储物柜顶上摞着两只纸箱，胶带封过两层。箱面写着「杂物 别扔」。柜门下沿磨掉了一块漆。",
 "Two cardboard boxes are stacked on top of the cabinet, taped shut twice over. One is marked in marker: odds and ends, do not throw out. The bottom edge of the cabinet door has worn through its paint."),
("中堂条案上供着三块牌位，前头一只香炉，香灰是平的一层，看不出最近点过。最右那块背面贴着一张纸条，圆珠笔写着两个字：别动。",
 "Three tablets stand on the long table in the main hall, an incense burner in front of them; the ash lies flat and even, no sign of a recent lighting. A slip of paper is stuck to the back of the rightmost tablet, two words in ballpoint: leave it."),
("书桌上摊着一卷图纸，压着一只玻璃镇纸。图纸右上角盖着方章：沈氏物业。抽屉拉开一条缝，里头塞着一摞信封，最上面那只的收件人栏是空的。",
 "A site drawing is spread on the desk, held down by a glass paperweight. A square stamp sits in the top right corner: Shen Property Management. The drawer is open a crack, a stack of envelopes wedged inside; the top one has nothing written in the addressee line."),
("靠墙那张床，床板侧面用刀刻过一排字：一九五七，别忘。刻痕里积着灰，比木色深。",
 "On the bed against the wall, a line of words has been cut into the side of the frame with a knife: 1957, do not forget. Dust has settled into the cuts, darker than the wood."),
("五只酒坛沿墙排开，坛口都封着红布。最里面那只的布被揭开过一角，坛里没有酒味，是纸的味道。",
 "Five wine jars stand in a row along the wall, each mouth sealed with red cloth. The cloth on the innermost jar has been lifted at one corner; there is no smell of wine inside, only paper."),
("货架上层的纸箱里是一沓旧账本，封皮印着「丰源」两个字，纸脆得一碰掉渣。下层塞着几卷电线，标签上写着：小学旧线。",
 "In the box on the upper shelf is a stack of old ledgers, the covers printed with two characters: Fengyuan. The paper is so brittle it crumbles at a touch. Below, coils of wire are wedged in, a label reading: old school wiring."),
]
add=[]
for zh,en in pairs:
    add.append('\t%s: %s,' % (json.dumps(zh,ensure_ascii=False), json.dumps(en,ensure_ascii=False)))
body="\n".join(add)+"\n"
i=s.rstrip().rfind("\n}")
assert i>0
s2=s[:i+1]+body.rstrip("\n")+"\n"+s[i+1:]
open(p,"w",encoding="utf-8",newline="").write(s2)
print("inserted", len(pairs), "pairs; new len", len(s2))
