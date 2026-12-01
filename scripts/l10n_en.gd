extends RefCounted

## 英文本地化表（`L10n.t()` 查这张表；key 一律是**中文原文整串**）。
##
## 约定：
##   · 一行一条，value 是玩家会看到的英文；标点用英文标点，句子后面不留空格。
##   · 人名统一：陆万山 Lu Wanshan / 沈万山 Shen Wanshan / 沈德昌 Shen Dechang /
##     沈建国 Shen Jianguo / 沈明远 Shen Mingyuan / 周有田 Zhou Youtian。
##   · 地名：老井 old well / 坝 dam / 老槐 old locust tree / 粮站 grain station /
##     磨坊 mill / 供销社 coop store / 玩具店 toy shop / 小学 village school。
##   · **没翻的条目不写**——`L10n.t()` 会自动回退中文，不会崩。
##   · 语气：克制的账本口吻。不写形容词堆叠，不写"令人战栗"这类文学腔；
##     该冷的地方冷到底（结局归档表尤其如此）。
const EN := {
	# ==== 标题页 / 设置浮层 / 通用 UI ====
	# 主标题「SHIFT」不翻（它是招牌，中英都一样）；中文名「阈限迁移」翻成 LIMINAL SHIFT。
	"SHIFT · 阈限迁移": "SHIFT",
	"阈限迁移": "LIMINAL SHIFT",
	"开始游戏": "Start Game",
	"设置": "Settings",
	"退出": "Quit",
	"语言": "Language",
	# 语言行：中文态是「语言：简体中文 ▼」，英文态换成「Language: English ▼」。
	# 冒号必须用 ASCII ":"——L2 门禁禁止英文值里出现中文标点（：）。▼ 用 U+25BC，
	# 因为 NotoSansSC 没有 U+25BE（▾ 会画成豆腐块）。
	"语言：简体中文 ▼": "Language: English ▼",
	"简体中文": "Simplified Chinese",
	"English": "English",
	"返回": "Back",
	# HUD 左上角「年份 · 地点」（原来显示的是帧 id，见 scripts/hud.gd 的 ERA_CAPTION）
	"老井 · 坝下": "Old Well - by the dam",
	"老井 · 田边": "Old Well - field edge",
	"田垄 · 粮站": "Field ridge - granary",
	"十字路口": "The crossroads",
	"十字路口 · 小学": "Crossroads - village school",
	"时间轴": "TIMELINE",
	"↑ ↓ 选择 · Enter 确认 · 鼠标点击也可以": "↑ ↓ select · Enter confirm · mouse works too",
	"↑ ↓ 选择 · Enter 确认 · Esc 返回": "↑ ↓ select · Enter confirm · Esc back",
	"五个年份，一条时间轴，一桩埋了百年的案子。": "Five years, one timeline, a case buried for a century.",

	# ==== 走 / 交互 ====
	"〔有人在说话〕按 E 听": "[Someone is talking] Press E to listen",
	"▽ 空格 / 点击": "▽ Space / click",
	"空间轴 · SPACE": "Space axis · SPACE",
	"时间轴 · TIME": "Time axis · TIME",
	"F11 全屏/小窗": "F11 full screen / window",
	"虚化中 · A 往里 / D 往外（W/S 照旧推时间）": "Phasing · A deeper / D outward (W/S still moves time)",
	"虚化中 · A 往里 / D 往外": "Phasing · A deeper / D outward",
	"已经是这一头了": "This is as far as it goes",
	"W/S 推时间    SHIFT 回空间轴    E 检视": "W/S moves time    SHIFT back to the space axis    E inspect",
	"WASD 走    SHIFT 进时间轴    E 检视": "WASD walk    SHIFT to the time axis    E inspect",

	# ==== 书页 ====
	"← → 翻页        E / Esc 合上": "← → page        E / Esc close",
	"假本 · 誊清": "False copy · fair copy",
	"真本 · 原稿": "True copy · original",
	"原稿缺损": "original missing",
	"民国十六年 · 前页": "Sixteenth year · first page",
	"民国三十五年 · 后页": "Thirty-fifth year · later page",

	# ==== 检视点标题（data/frames.json）====
	"老井": "Old well",
	"老槐": "Old locust tree",
	"坝": "Dam",
	"田": "Fields",
	"水簿": "Water ledger",
	"老井 · 石板": "Old well · stone slab",
	"老井 · 三层水泥": "Old well · three layers of concrete",
	"老井 · 沥青补丁": "Old well · asphalt patch",
	"超市工地 · 南大门": "Supermarket site · south gate",
	"校史室 · 旧账册": "School history room · old ledger",

	# ==== 大地图地名（map_view.gd 运行时画：房屋名取 houses_data，地标名取上面的 title）====
	"磨坊": "Mill",
	"粮站": "Grain station",
	"磨坊 → 粮站": "Mill → grain station",
	"超市": "Supermarket",
	"超市工地": "Supermarket site",
	"玩具店": "Toy shop",
	"小学": "Village school",
	"沈家宅": "Shen family house",
	"周家": "Zhou family house",
	"周家老屋": "Old Zhou house",
	"郑家": "Zheng family house",
	"陆家": "Lu family house",
	"陆家（一字形）": "Lu family house (single block)",

	# ==== 家具名（house_shape 的 hotspot 标题；老井的标题是拼出来的）====
	"账桌": "Ledger desk",
	"石磨": "Millstone",
	"旧木箱": "Old wooden box",
	"小桌": "Small table",
	"墙基暗龛": "Niche in the foundation",
	"书桌": "Desk",
	"捐建牌匾": "Donor plaque",
	"木跳板+记码牌": "Plank walk + tally board",
	"弃置石磨": "Discarded millstone",
	"水泥封层": "Concrete seal",
	"蜂窝煤炉": "Briquette stove",
	"堂屋地基痕迹": "Trace of the main-room floor",
	"保险柜": "Safe",
	"文件柜": "File cabinet",
	"上磨盘": "Runner stone",
	"招牌小字": "Small line on the sign",
	"账柜": "Cash cabinet",
	"磨坊 · 院里": "Mill · in the yard",
	"磨坊 → 粮站 · 院里": "Mill → Grain Station · yard",
	"粮站 · 院里": "Grain station · in the yard",

	# ==== 检视点正文（data/frames.json，25 条）====
	"井口是木架，绳子在井沿上磨出一道沟。水面离地不到一尺。":
		"A wooden frame rides the mouth. The rope has worn a groove into the rim. The water lies less than a foot below the ground.",
	"老槐树，今年刚栽下。树干还细，一把攥得过来。根边堆着新土，土是湿的，踩上去发软。":
		"An old locust tree, planted only this year. The trunk is still thin enough to close one hand around. Fresh soil is heaped at the roots; it is wet and gives under a boot.",
	"一道石坝横在河身里。水面在坝前抬高了几寸，从坝顶漫过去。":
		"A stone dam runs across the river. The water backs up a few inches behind it and spills over the crest.",
	"几块零散的小田，地界歪歪扭扭。土是干的。田埂上的草被踩出一条路，通向磨坊。":
		"A few scattered strips of field, the boundaries crooked. The soil is dry. The grass on the ridges is worn into a path that leads to the mill.",
	"账桌北头的柜格里塞着一卷油纸。抽出来是手抄的账簿，封皮上歪着一个「水」字。":
		"A roll of oiled paper is wedged into the pigeonhole at the north end of the ledger desk. Pulled out, it is a hand-copied book; one character sits crooked on the cover: Water.",
	"井口盖了一块石板，四边和地面几乎齐平。石板接缝里的土是新的。":
		"A stone slab covers the mouth, its edges almost flush with the ground. The soil in the seams is new.",
	"老槐树，二十五岁。树干朝西北歪出去一点，是让风口常年吹的。树皮还光，脚底下的土被根顶起一圈，踩着结实。":
		"The old locust tree, twenty-five years old. The trunk leans a little to the northwest, from years of wind off the gap. The bark is still smooth; the roots have lifted a ring of soil at the foot, firm under a boot.",
	"田已经归并成整块。田埂是直的，一头挨着另一头。土还是干的。":
		"The fields have been merged into one block. The ridges run straight, end to end. The soil is still dry.",
	"账桌北头的柜格里换成了硬壳账簿。翻开一页，字迹比记忆里那份细。":
		"The pigeonhole at the north end of the ledger desk now holds a hardbound book. Opened, the hand is finer than the one remembered.",
	"三层水泥。最上一层和地面几乎一样平，边上留了一道没抹完的缝。":
		"Three layers of concrete. The top one is almost level with the ground, with a seam left unfinished at the edge.",
	"老槐树，四十九岁。树冠撑开，能遮住半个路口。树干朝西北歪得更明显，几条大根从土里鼓出来，被人来回踩得发亮。":
		"The old locust tree, forty-nine years old. The crown has opened wide enough to shade half the crossing. The lean to the northwest is plainer now; several thick roots stand out of the soil, worn shiny by feet.",
	"账桌北头那个格子还压着一卷油纸。纸边脆了，一碰掉渣。":
		"The same pigeonhole still holds a roll of oiled paper. The edges have gone brittle; they crumble at a touch.",
	"一小圈沥青补丁，落在车道正中，往东隔一道墙就是超市的工地，位置比路面高出一点点。补丁边上留着新土，颜色和二十多年前填井时倒上去的水泥一样灰。踩上去能听见底下是空的。":
		"A small circle of asphalt patch, set in the middle of the lane; a wall to the east separates it from the supermarket site. It stands a little proud of the road. New soil shows at its edge, the same grey as the concrete poured in more than twenty years ago to fill the well. Step on it and it sounds hollow underneath.",
	"老槐树，七十五岁。树干朝西北歪着，比从前更狠。有人拿麻绳把鼓出来的根缠了几道，缠到一半散了，绳子还挂在根上。":
		"The old locust tree, seventy-five years old. The trunk leans northwest, harder than before. Someone wound hemp rope a few turns around the roots that stand out; it came loose halfway, and the rope still hangs there.",
	"一道石坝横在河道里。水从坝顶翻过去，落进下游，坝脚泡出一圈白。":
		"A stone dam runs across the channel. The water tips over the crest and drops downstream; the foot of the dam is scoured white.",
	"田还归并在一块，只是今年没人下。田埂比二十五年前矮了一截，路边立了块木牌，字是新的。":
		"The fields are still one block, but nobody has worked them this year. The ridges sit lower than they did twenty-five years ago, and a wooden board stands by the road, its paint fresh.",
	"工地大门，两根钢管撑着块铁皮。里面挖到一半停了，桩位一圈一圈绕着走，谁也没说绕开的是什么。":
		"The site gate: two steel pipes holding up a sheet of iron. Inside, the digging stopped halfway. The pile marks walk in rings, one inside another, and nobody says what the rings go around.",
	"一块圆形的沥青补丁，铺在车道正中，颜色比旁边的路面深一层。补过不止一回，接缝一圈套一圈。卡车压过去的时候，补丁的边会轻轻往下陷一下。":
		"A round asphalt patch in the middle of the lane, a shade darker than the road around it. It has been patched more than once; the seams ring one another. When a truck crosses it, the edge settles slightly.",
	"老槐树，一百岁。环岛修起来的时候，把它圈在了正当中，树冠正好顶满内圈。树干朝西北拧着长，树皮裂成一道一道，根在岛心的土里抓得很死。":
		"The old locust tree, a hundred years old. When they built the roundabout they closed it in the centre, and the crown fills the inner circle exactly. The trunk twists as it grows to the northwest; the bark is split in long strips; the roots hold hard in the island's soil.",
	"田还在，只是没人种了。田埂被推平了一半，靠路那头堆着几垛建材。土还是干的。":
		"The fields are still there; nobody farms them. Half the ridges have been levelled, and stacks of building material stand where they meet the road. The soil is still dry.",
	"校史室门口摆着一只掉漆木箱，里头压着一本旧账。纸边一碰就碎。":
		"A wooden box with its paint flaking stands at the door of the school history room. An old ledger is pressed flat inside. The paper edges break at a touch.",

	# ==== 家具线索（house_shape.gd 的 CLUE_TEXTS，32 条）====
	"一本硬壳账簿摊在柜台上。纸很好，字极整齐。最后一页写着：收粮 三石。":
		"A hardbound ledger lies open on the counter. Good paper, very neat hand. The last page reads: grain taken in, three dan.",
	"石磨靠着大厅西墙。上磨盘边缘凿着一圈字，笔画被谷粒磨得发亮，看不真切。":
		"The millstones stand against the west wall of the main room. A ring of characters is cut around the edge of the runner stone; the grain has polished the strokes past reading.",
	"院子最南边压着一块木板，木板上又盖了一层土。踩上去是空的。":
		"A plank is laid over the southern end of the yard, with a layer of soil on top of it. Step on it and it sounds hollow.",
	"一只旧木箱。箱角包着铜皮，盖子没上锁，留着常开常合的手印。":
		"An old wooden box. Brass strips wrap the corners; the lid is unlocked and carries the prints of hands that opened and closed it often.",
	"一张小桌贴着北墙。桌上一只粗碗，水还是满的。抽屉留着一道缝，里面像是纸角。":
		"A small table against the north wall. A coarse bowl on it, still full of water. The drawer stands ajar; what shows inside looks like the corner of paper.",
	"东数第三块砖，灰缝是新的。按了一下，砖往里陷了半分。":
		"The third brick from the east; the mortar around it is new. Pressed, it sinks half a finger's width.",
	"同一本账簿，续了二十五年。字还是那么整齐。二月那页多出一行：未告陆家。三月那页夹着半张对折的纸，只剩上半截：……疑非陆万山……今夜去老井……":
		"The same ledger, continued for twenty-five years. The hand is still as neat. The February page has one line added: not told to the Lu family. The March page holds half a folded sheet, only the top half left: ...the hand is not Lu Wanshan's... went to the old well tonight...",
	# 2026-11-29 暗龛条件渲染线：账桌文案末尾各加了一句「西墙那块砖……」的指路。
	# key 必须是**加句后的完整中文**——l10n_t() 是整串精确查表（l10n.gd:75-78），
	# 拿加句前的旧串当 key，L1 会因查不到而回退中文。旧 key 保留不动（不删原文）。
	"同一本账簿，续了二十五年。字还是那么整齐。二月那页多出一行：未告陆家。三月那页夹着半张对折的纸，只剩上半截：……疑非陆万山……今夜去老井……西墙那块砖比别处新一截，敲上去是空的。":
		"The same ledger, continued for twenty-five years. The hand is still as neat. The February page has one line added: not told to the Lu family. The March page holds half a folded sheet, only the top half left: ...the hand is not Lu Wanshan's... went to the old well tonight... The brick in the west wall is a shade newer than the rest; knocked, it sounds hollow.",
	"石磨靠大厅西墙。上磨盘刻着一行字：沈氏丰源。底下一行小字，被谷粒磨得看不太清。":
		"The millstones stand against the west wall of the main room. The runner stone carries one line cut into it: Shen Family, Fengyuan. A smaller line below has been worn by grain past reading.",
	"院子最南边那块地面比别处低半寸，插着一根界桩。桩上的字新刻的。桩边往下探半尺是空的，喊一声，回声不像一个井。":
		"The ground at the southern end of the yard sits half an inch lower than the rest, and a boundary stake is driven into it. The characters cut on the stake are new. Probe half a foot down beside it and there is nothing; shout, and the echo does not sound like one well.",
	"书桌上摊着一本账，墨迹还是湿的。桌角压着一把算盘，有一颗子拨了一半。":
		"A ledger lies open on the desk, the ink still wet. An abacus weighs down the corner; one bead is pushed halfway.",
	"小桌贴北墙，抽屉半开，露出一角纸，边都卷了。":
		"The small table is against the north wall, its drawer half out. A corner of paper shows, the edges curled.",
	"牌匾四个字：捐资兴学。落款是沈明远。牌子背面有一行被擦掉的铅笔字，压痕还在——由建国经手。":
		"Four characters on the plaque: funds given to build a school. Signed Shen Mingyuan. On the back one line of pencil has been rubbed out; the impression is still there - handled by Jianguo.",
	"墙基里凿出一个方龛，空的。龛底往下陷了半寸，是一圈油布压出来的印子。":
		"A square niche is cut into the foundation wall, empty. Its floor has sunk half an inch, pressed down by a ring of oilcloth.",
	"同一本账簿还摊在桌上。纸发脆了，边角卷起来。最后几页空着，一个字也没有。":
		"The same ledger still lies open on the desk. The paper has gone brittle, the corners curled. The last pages are blank, not one character on them.",
	"同一本账簿还摊在桌上。纸发脆了，边角卷起来。最后几页空着，一个字也没有。西墙那块砖比别处新一截，敲上去是空的。":
		"The same ledger still lies open on the desk. The paper has gone brittle, the corners curled. The last pages are blank, not one character on them. The brick in the west wall is a shade newer than the rest; knocked, it sounds hollow.",
	"上磨盘卸下来靠在晒谷场角落，边缘凿着一圈字：沈氏丰源·一九五七。底下一行小字磨平了。":
		"The runner stone has been taken down and leans in a corner of the drying floor. A ring of characters is cut around its edge: Shen Family, Fengyuan, 1957. The smaller line beneath has been worn flat.",
	"晒谷场正中那片地面比周围低一点，铺着水泥。边上一道没抹完的缝，能看见底下的石板角。":
		"The ground at the centre of the drying floor sits a little lower than around it, and is paved in concrete. One seam at the edge was never finished; the corner of a stone slab shows beneath it.",
	"水泥是三层。最上一层颜色新，底下两层缝里嵌着碎石灰。缝隙走向朝着场子西南。村东头别人家刚浇的地基，只有一层。":
		"The concrete is three layers. The top one is fresh in colour; crushed lime is packed in the seams of the two below. The seams run to the southwest corner of the floor. The foundation another household poured at the east end of the village is one layer only.",
	"验粮台下垫着木跳板，板面踩出一层包浆。跳板上钉一块记码牌，红漆工号划到最后一格就停了——那一格只写了两个字：方、石。此后再没添过。":
		"A plank walk is laid under the grain-inspection platform, its surface worn to a dark sheen. A tally board is nailed to it; the red-painted work numbers run to the last square and stop. That square carries two names only: Fang, Shi. Nothing has been added since.",
	"灶间角落摆着蜂窝煤炉，炉膛里还有半块没烧透的煤。煤饼上印着「县煤建」三个字。":
		"A briquette stove stands in the corner of the kitchen; half a briquette is still unburnt in the firebox. Three characters are pressed into each briquette: County Coal.",
	"荒草里有一圈比周围硬的地，踩上去是夯过的。四边成直角，中间空着。":
		"In the weeds there is a patch of ground harder than the rest, pounded firm under a boot. Its four sides meet at right angles; the middle is empty.",
	"一张账桌，桌角磨圆了。桌下抽屉被抽走了一只，只剩右边的。":
		"A ledger desk, its corners worn round. One drawer has been taken out from underneath; only the right-hand one is left.",
	"灶间的蜂窝煤炉还在，炉身熏得发黑。旁边立着一只液化气罐，接口上的塑料封条还没拆。":
		"The briquette stove is still in the kitchen, its body black with smoke. A gas cylinder stands beside it, the plastic seal still unbroken on the valve.",
	"账桌上摊着一份地质勘察报告，纸还是新的。结论那一栏是钢笔字：地下有暗河，不宜大开挖。桩位一栏的坐标被铅笔改过两回，擦得纸面起了毛。":
		"A geological survey lies open on the ledger desk, the paper still new. The conclusion column is in pen: underground river; no deep excavation. The coordinates in the pile column have been changed twice in pencil, rubbed until the paper furred.",
	"铁皮保险柜，长边贴着东墙，柜门的漆掉了两块。柜脚底下压着半张撕剩的复写纸，蓝印子还在。":
		"A steel safe, its long side against the east wall, two patches of paint gone from the door. Half a torn sheet of carbon paper is trapped under one foot; the blue impression is still there.",
	"文件柜的玻璃门里塞着牛皮纸档案袋。最上面一袋是「土地登记表（第二联）」，前手栏印着：原业主 周氏，光绪二十六年立契。底下压着的地质勘察报告，「地下有暗河」那句被人用圆珠笔圈了两道。":
		"Brown paper files are wedged behind the glass door of the cabinet. The top one is the land registration form, second copy; the previous-owner column is printed: former owner, Zhou family, deed made in the twenty-sixth year of Guangxu. Under it lies the geological survey, with the line about the underground river ringed twice in ballpoint.",
	"文件柜搬进了超市的办公室，柜门上的玻璃换过一块新的，划痕是新的。柜里只剩一个牛皮纸档案袋，袋口用棉线绕着扎过，绕线的地方已经发黑。袋子上写着：土地登记表（第二联）。纸边发黄卷起来，前手栏还是那一行：原业主 周氏，光绪二十六年立契。柜底压着那份地质勘察报告，圆珠笔圈过两道的地方已经褪成很淡的蓝。":
		"The cabinet has moved into the supermarket office; one pane of its glass has been replaced, the scratches on it new. Only one brown paper file is left inside, its flap tied shut with cotton thread, the thread black where it wraps. On the file: land registration form, second copy. The paper has yellowed and curled; the previous-owner column still reads former owner, Zhou family, deed made in the twenty-sixth year of Guangxu. The geological survey is pressed flat at the bottom of the cabinet, and the two ballpoint rings have faded to a pale blue.",
	"工地铁皮围挡里头，上磨盘斜靠在砖堆上，磨眼堵着一团干水泥。盘沿凿的一圈字看得清：沈氏丰源·一九五七，字口里嵌着石灰。":
		"Inside the site hoarding the runner stone leans against a stack of bricks, its eye plugged with set concrete. The ring of characters on its edge is legible: Shen Family, Fengyuan, 1957, lime packed into the cuts.",
	"上磨盘搬进了超市门厅，平放在一座砖砌的水泥台上，台上压着一块透明板，四角用螺丝拧着。磨眼里的干水泥被掏干净了，掏过的那一圈比别处浅。盘沿凿的那行字擦得发亮，看得清清楚楚：沈氏丰源·一九五七。":
		"The runner stone has been moved into the supermarket lobby and laid flat on a brick plinth, a sheet of clear plastic screwed down over it at the four corners. The set concrete has been cleaned out of its eye, and the stone around it sits shallower than the rest. The line cut into its edge has been polished bright and reads plainly: Shen Family, Fengyuan, 1957.",
	"卧室西南角蹲着一只半人高的保险柜，黑漆起皮。钥匙插在锁孔里，没转。柜顶压着一沓裁齐的纸，纸边齐得像拿尺比着裁的。":
		"A waist-high safe sits in the southwest corner of the bedroom, its black paint lifting. The key is in the lock, unturned. A stack of trimmed paper is weighted on top, the edges as square as if cut against a rule.",
	"账桌是老的，桌沿给手臂磨出一条凹。抽屉拉开，里头是空的；抽屉底板却比侧板厚出一指。":
		"The desk is an old one, a hollow worn into its edge by arms. The drawer pulls out empty; its bottom board is a finger thicker than its sides.",
	"招牌的漆重做过，底下一行小字没重做，笔画里全是灰。凑近看是：本店由沈氏物业出租。":
		"The sign has been repainted; one small line beneath it was not, and dust sits in every stroke. Close up it reads: premises let by Shen Property.",
	"账柜漆成深绿，柜门上钉着一块褪色的价目表，边角翘了起来。柜台下的抽屉推到一半就卡住，露着一道缝。":
		"The cash cabinet is painted dark green, a faded price list nailed to its door, the corners curled up. The drawer under the counter jams halfway out, leaving a gap.",

	# ==== 《水簿》假本 · 誊清（diary_texts.FAKE_MILL，逐行）====
	"民国十五年十一月十七，晴。": "Fifteenth year of the Republic, eleventh month, seventeenth day. Clear.",
	"卯时开闸，放水三刻，溉田十二亩。": "Gate opened at the mao hour, water let for three quarters of an hour, twelve mu watered.",
	"收粮 三石。": "Grain taken in: three dan.",
	"午，陆氏子过河，在闸下。": "At noon a son of the Lu family crossed the river, below the sluice.",
	"夜，陆家来人，言子未归。": "At night the Lu family came; said the son had not returned.",
	"付洋 三十，抚。": "Paid thirty silver dollars, in consolation.",
	"二月。": "Second month.",
	"\t卯时开闸。": "\tGate opened at the mao hour.",
	"\t未告陆家。": "\tNot told to the Lu family.",
	"未告陆家。": "Not told to the Lu family.",
	"春，陆家不再来了。": "In spring the Lu family stopped coming.",

	# ==== 《水簿》真本 · 原稿（diary_texts.RAW_MILL，逐行；{{}} 标记原样保留）====
	"收粮 {{三石二斗|三石}}。": "Grain taken in: {{three dan two dou|three dan}}.",
	"午，陆氏子过河{{。|在闸下。}}": "At noon a son of the Lu family crossed the river{{.|, below the sluice.}}",
	"付洋 {{三十|三|二十|三十}}，抚。": "Paid {{thirty|three|twenty|thirty}} silver dollars, in consolation.",
	"春，陆家{{迁|走了|不再来了}}。": "In spring the Lu family {{moved away|left|stopped coming}}.",
	"---": "---",

	# ==== 周有田往来账（diary_texts.ZHOU_LEDGER / ZHOU_EARLY）====
	"民国三十五年": "Thirty-fifth year of the Republic",
	"三月十七  陆先生来，取去叁元。": "Third month, seventeenth day   Mr Lu came, took three yuan.",
	"六月十九  陆先生来，取去叁元。": "Sixth month, nineteenth day   Mr Lu came, took three yuan.",
	"九月廿二  陆先生来，取去伍元。": "Ninth month, twenty-second day   Mr Lu came, took five yuan.",
	"十二月三  陆先生来，取去伍元。": "Twelfth month, third day   Mr Lu came, took five yuan.",
	"民国十六年": "Sixteenth year of the Republic",
	"九月初八  陆婶来，取去伍元。": "Ninth month, eighth day   Aunt Lu came, took five yuan.",

	# ==== 陆敬之残页（diary_texts.LU_FRAGMENT）====
	"……字迹与村志所载不同，疑非陆万山……": "...the hand differs from what the village chronicle records; likely not Lu Wanshan...",
	"今夜去老井": "Tonight, to the old well",

	# ==== 结案归档表：选项值（ending_store.gd，同时也是状态值 ⇒ 只在渲染处翻）====
	"激情": "heat of the moment",
	"蓄谋": "premeditated",
	"放任": "reckless disregard",
	"无": "none",
	"直接故意": "direct intent",
	"间接故意": "indirect intent",
	"过失": "negligence",
	"杀人灭口": "silencing a witness",
	"债务纠纷": "debt dispute",
	"补丁下": "under the patch",
	"井下": "in the well",
	"地基下": "under the foundation",
	"无法确定": "undetermined",
	"一": "one",
	"二": "two",
	"三": "three",
	"已归档": "closed",
	"存疑": "in doubt",

	# ==== 结案归档表：人名 / 地名 / 事件 ====
	"陆文": "Lu Wen",
	"陆敬之": "Lu Jingzhi",
	"方某": "Fang",
	"沈明远": "Shen Mingyuan",
	"陈阿福": "Chen Afu",
	"陈志强": "Chen Zhiqiang",
	"陈卫东": "Chen Weidong",
	"陈小军": "Chen Xiaojun",
	"陈浩": "Chen Hao",
	"██村 东街": "██ Village, East Street",
	"连续非自然死亡": "consecutive unnatural deaths",
	"北车道圆形补丁下": "under the round patch in the north lane",

	# ==== 结案归档表：记述模板（ending_report.build 内部插值后即为成品）====
	"第%s起无起意。": "Case %s: no intent formed.",
	"第%s起无死者。": "Case %s: no death.",
	"自民国十五年至公元二〇〇一年，本地点历五代，五人涉事。":
		"From the fifteenth year of the Republic to 2001 this site passed through five generations; five people were involved.",
	"最早一具：%s。": "Earliest body: %s.",
	"埋尸位置：%s。": "Body buried: %s.",
	"埋葬人数：%s。未寻获：一（陆文，民国十五年，下游）。":
		"Bodies buried: %s. Not recovered: one (Lu Wen, fifteenth year of the Republic, downstream).",
	"五代之中：起意者%s，动手者%s，算计而未动手者%s，不知情者%s。":
		"Across five generations: formed the intent, %s; did it, %s; planned and did not act, %s; did not know, %s.",
	"一九五一年一起，性质：%s。": "One case in 1951, nature: %s.",
	"一九五一年一起，性质：杀人灭口。": "One case in 1951, nature: silencing a witness.",
	"死者陆敬之，男，二十四岁。": "The dead: Lu Jingzhi, male, twenty-four.",
	"本地点自民国十六年起向陆家支付款项三十七笔，至四十年止。":
		"From the sixteenth year of the Republic this site paid the Lu family thirty-seven times, ending in the fortieth year.",
	"没有人被平反。因为没有人是无辜的。": "No one was rehabilitated. Because no one was innocent.",
	"埋葬人数：%s。": "Bodies buried: %s.",
	"未填": "not entered",
	"本案已归档。\n世界刑侦陈列馆 · 第七十二万三千零一卷":
		"This case is closed.\nWorld Criminal Investigation Museum · Volume 723001",
	"本案存疑。\n第七十二万三千零一卷 · 暂列待考":
		"The case remains in doubt.\nVolume 723001 · held open for review",

	# ==== 结案归档表：界面文字（ending_form.gd / ending_outro.gd）====
	"结案归档表 · 第七十二万三千零一卷": "Case Closure Record · Volume 723001",
	"归档员 %s": "Archivist %s",
	"已填 %d/%d": "filled %d/%d",
	"年份": "Year",
	"动机形态": "Motive",
	"故意形态": "Intent",
	"1951 案性质": "Nature of the 1951 case",
	"最早一具": "Earliest body",
	"埋尸位置": "Burial",
	"埋葬人数": "Buried bodies",
	"卷宗 %s": "File %s",
	"地点 %s": "Place %s",
	"事件 %s": "Event %s",
	"记完之后，二选一": "When it is written, choose one",
	"记述（按你填的念）": "Narrative (read from your entries)",
	"世界已暂停 · 随时可关，填一半也留得住 · F 或 Esc 关表":
		"The world is paused · close any time, half-filled keeps · F or Esc closes the form",
	"↑↓ 选格 · ←→ 改值（循环）· Tab 换格 · Enter 落定出口":
		"↑↓ cell · ←→ value (cycles) · Tab next cell · Enter sets the exit",
	"—— 按任意键 ——": "—— press any key ——",

	# ==== 旁听台词（6 处 × 4 句，逐句对齐 data/frames.json 的 hearsay）====
	"甲：沈家赔了三十块洋钿。": "A: The Shens paid thirty silver dollars.",
	"乙：三十块？不少了。": "B: Thirty? That's not nothing.",
	"甲：仁至义尽。陆家也认了。": "A: They did right by them. The Lus accepted.",
	"乙：认了就好。这年头，肯赔钱的主儿不多。": "B: Good that they took it. Not many pay up these days.",
	"甲：民国十五年那场大水，你还记得？": "A: You remember the great flood, the fifteenth year of the Republic?",
	"乙：记得。冲走了陆家一个后生。": "B: I do. Took a young man from the Lu family.",
	"甲：听说就是那么没的。": "A: That's how he went, they say.",
	"乙：可不就是。水嘛，说来就来。": "B: That's how. Water doesn't knock. It just comes.",
	"甲：西头两户为地界打起来了。": "A: Two families at the west end went at each other over the boundary.",
	"乙：动锄头了？判了几年？": "B: Hoes? Did they do time for it?",
	"甲：动了。三号下午，姓王的先抡的。": "A: They did. Afternoon of the third. Wang swung first.",
	"乙：判了三年，当场就判了。人证物证都在。": "B: Three years, sentenced on the spot. Witnesses and all the evidence.",
	"甲：老辈子的事，谁还记得。": "A: Who still remembers those days?",
	"乙：我阿爸提过一句，说陆家……": "B: My father said something once, about the Lu family...",
	"甲：提什么提。地里的活还没干完。": "A: Said what about them. The field isn't finished.",
	"乙：也是。": "B: Yeah, fair enough.",
	"甲：这地基底下好像有东西。": "A: Seems there's something under this foundation.",
	"乙：什么东西？": "B: What kind of something?",
	"甲：老人都这么说。挖的时候别往西边深了。": "A: That's what the old people say. Don't dig deep on the west side.",
	"乙：那就别挖了呗。": "B: Then just don't dig.",
	"甲：这路口老塌。": "A: This junction keeps caving in.",
	"乙：年年补，年年塌。": "B: Patched every year, caved every year.",
	"甲：邪门。": "A: Cursed.",
	"乙：邪门。": "B: Bad luck.",
	"证物档案 · 证据清单": "Archive · Evidence",
	"已收集 %d 件 · %d 条观察": "%d items · %d observations",
	"尚未收集任何证物。": "No evidence collected yet.",
	"靠近场景里的物件按 E 检视，证物会自动入档。": "Walk up to an object and press E to inspect it. Evidence files itself.",
	"已记录 %d 次观察": "%d observation(s) on record",
	"磨坊 · %d": "Mill · %d",
	"学校 · %d": "School · %d",
	"《水簿》": "The Water Ledger",
	"《周有田往来账》": "Zhou Youtian's Accounts",
	"年份不详": "Year unknown",
	"世界已暂停 · 按 I 或 Esc 关闭档案": "World paused · press I or Esc to close the archive",
	"新证物：%s": "New evidence: %s",
	"新观察：%s": "New observation: %s",
	"↑↓ 滚动": "↑↓ scroll",
	"↑↓ 选择    Enter 详情    I/ESC 关闭": "↑↓ select    Enter details    I/Esc close",
	"↑↓ 滚动    Enter/ESC 回列表    I 关闭": "↑↓ scroll    Enter/Esc back    I close",
	"牌位前供着两碗饭，筷子架在碗沿上。牌位底座侧面刻着一行小字：光绪二十六年立。": "Two bowls of rice are set before the tablets, chopsticks laid across the rims. On the side of the base a small line is carved: set up in the twenty-sixth year of Guangxu.",
	"书桌上摊着一张地契草稿，墨还没干透。纸角画着一口井，位置和老井对得上。": "A draft of a land deed lies open on the desk, the ink not yet dry. In the corner of the sheet a well is sketched, and its position lines up with the old well.",
	"灶台上吊着一块腌肉，锅盖扣着。灶膛里的灰是新的，拨开能看见没烧透的木炭。": "A piece of cured pork hangs over the stove, the pot lid set on tight. The ash in the firebox is fresh; pushed aside, half-burnt charcoal shows underneath.",
	"八仙桌摆在当间，四条长凳缺了一条。桌面有一圈烫疤，像是长期放着一只铁壶。": "The square table stands in the middle of the room, one of its four benches missing. A ring is scorched into the top, as if an iron kettle sat there a long time.",
	"灶台上摆着两只碗，碗底的饭已经干硬。灶膛是冷的，灰面上落了一层土。": "Two bowls stand on the stove, the rice at the bottom gone hard. The firebox is cold, a layer of dust settled over the ash.",
	"电视上盖着钩花布，布上压着一张全家福。照片背面用钢笔写着：二〇〇〇，小学奠基。": "A crocheted cloth covers the television, a family photo laid on top of it. On the back of the photo, in fountain pen: 2000, primary school groundbreaking.",
	"书桌玻璃板下压着成绩单和一张招聘启事。启事被剪掉一半，剩下的那半印着「沈氏物业」。": "Under the glass on the desk lie a school report and a job notice. The notice has been cut in half; the half that remains is printed with Shen Property Management.",
	"储物柜顶上摞着两只纸箱，胶带封过两层。箱面写着「杂物 别扔」。柜门下沿磨掉了一块漆。": "Two cardboard boxes are stacked on top of the cabinet, taped shut twice over. One is marked in marker: odds and ends, do not throw out. The bottom edge of the cabinet door has worn through its paint.",
	"中堂条案上供着三块牌位，前头一只香炉，香灰是平的一层，看不出最近点过。最右那块背面贴着一张纸条，圆珠笔写着两个字：别动。": "Three tablets stand on the long table in the main hall, an incense burner in front of them; the ash lies flat and even, no sign of a recent lighting. A slip of paper is stuck to the back of the rightmost tablet, two words in ballpoint: leave it.",
	"书桌上摊着一卷图纸，压着一只玻璃镇纸。图纸右上角盖着方章：沈氏物业。抽屉拉开一条缝，里头塞着一摞信封，最上面那只的收件人栏是空的。": "A site drawing is spread on the desk, held down by a glass paperweight. A square stamp sits in the top right corner: Shen Property Management. The drawer is open a crack, a stack of envelopes wedged inside; the top one has nothing written in the addressee line.",
	"靠墙那张床，床板侧面用刀刻过一排字：一九五七，别忘。刻痕里积着灰，比木色深。": "On the bed against the wall, a line of words has been cut into the side of the frame with a knife: 1957, do not forget. Dust has settled into the cuts, darker than the wood.",
	"五只酒坛沿墙排开，坛口都封着红布。最里面那只的布被揭开过一角，坛里没有酒味，是纸的味道。": "Five wine jars stand in a row along the wall, each mouth sealed with red cloth. The cloth on the innermost jar has been lifted at one corner; there is no smell of wine inside, only paper.",
	"货架上层的纸箱里是一沓旧账本，封皮印着「丰源」两个字，纸脆得一碰掉渣。下层塞着几卷电线，标签上写着：小学旧线。": "In the box on the upper shelf is a stack of old ledgers, the covers printed with two characters: Fengyuan. The paper is so brittle it crumbles at a touch. Below, coils of wire are wedged in, a label reading: old school wiring.",
	"祖宗牌位": "Ancestral tablets",
	"灶台": "Stove",
	"八仙桌": "Square table",
	"彩电柜": "TV cabinet",
	"储物柜": "Storage cabinet",
	"牌位": "Tablets",
	"双人床": "Double bed",
	"酒坛": "Wine jars",
	"货架": "Shelves",
	"公告板": "Notice board",
	"公告板玻璃罩着三张纸。最上面那张是拆迁公告，落款「沈氏物业」，日期是下个月。下头那张被撕掉一半，只剩「补偿」两个字。": "Three notices sit under the glass of the board. The top one is a demolition notice signed Shen Property Management, dated next month. The one below it has been torn in half; all that is left of it are two words: compensation.",
	"旧挂钟": "Old wall clock",
	"挂钟停在三点零五分，秒针还在原处抖。钟面玻璃有一道裂纹，裂痕里积着灰。": "The wall clock has stopped at five past three, its second hand still trembling where it stands. A crack runs across the glass, dust gathered in it.",
	"荣誉榜": "Honour roll",
	"玻璃柜里贴着历年三好学生名单。最早那张纸已经发黄，字是毛笔写的；最新那张只贴了一半，剩下半张空着。": "Lists of honour students from past years are pasted inside the glass case. The oldest sheet has yellowed, its names written in brush; the newest one is only half pasted up, the rest of it blank.",
	"课程表": "Timetable",
	"课程表用图钉按在墙上，边角卷起来。周一到周五排得满，周末两格空着，铅笔写着两个字：「补课」。": "The timetable is pinned to the wall, its corners curling. Monday to Friday are filled in; the two weekend slots are empty, with two words pencilled beside them: extra lessons.",
	"到此为止。后面空白。": "That is all. The rest is blank.",
	"这一处不许有任何注解。": "Nothing is to be written on this page.",
	"假本/真本": "Copy / Original",
	"一本没有封皮的旧账。民国十六年那页只记着一行：「陆婶来，取去伍元」。": "A coverless old account book. The page for the sixteenth year of the Republic carries a single line: Aunt Lu came, took away five yuan.",
	"民国三十五年那页记满四笔：「陆先生来，取去」。": "The page for the thirty-fifth year of the Republic is filled with four entries: Mr. Lu came, took it away.",
	"同一双手，记了十九年。": "The same hand, kept for nineteen years.",
	"复刻一份在背包里": "A copy is kept in your bag.",
	"磨坊柜台上的誊清本，字迹整齐得不像日常记账；": "The fair copy on the mill counter, written so neatly it does not look like day-to-day bookkeeping;",
	"墙基暗龛里的原稿有四处涂改。两本对照可读。": "The original from the wall niche has four corrections. Read the two together.",
	"磨坊柜台上的誊清本，字迹整齐得不像日常记账。": "The fair copy on the mill counter, written so neatly it does not look like day-to-day bookkeeping.",
	"柜上只有这一本，没有别的本子可以对。": "Only this one sits on the counter; there is no other copy to compare it with.",

	# ==== 游戏内暂停 / 设置菜单（Esc，2026-12-01）====
	# 语言行沿用标题页那条 key（"语言：简体中文 ▼" → "Language: English ▼"），不重复登记。
	"暂停": "Paused",
	"继续游戏": "Resume",
	"返回标题": "Back to Title",
	"退出游戏": "Quit Game",
	"↑ ↓ 选择 · Enter 确认 · Esc 继续游戏": "↑ ↓ select · Enter confirm · Esc resume",
}