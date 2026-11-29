extends RefCounted

## L16 · 双日记的四份原稿（**逐字抄自 `docs/story.md` 附一，一个字都不许改**）。
##
## ⚠️ 本文件由 `lab/_l16_gen_texts.py` 从 `docs/story.md` 自动抽出并回读比对（diff=0）。
##    要改原稿请改 `docs/story.md`（内容线），不要手工改这里 —— 手工改会破坏「一份原稿两本书」。
##
## ⚠️ 缩进行首是**真制表符**（U+0009），不要被编辑器自动缩进掉：那是标记语法里的「缩进」。
##
## 常量对照：
##   FAKE_MILL     附一.1 假本誊清（无涂改标记，A1–A2 玩家翻到的「给官家看的那本」）
##   RAW_MILL      附一.2 真本原稿（带 {{}} 标记，渲染出划线 + 红色改正）
##   ZHOU_LEDGER   附一.3 周有田往来账 · 民国三十五年四笔（A5 铁证）
##   ZHOU_EARLY    附一.3 周有田往来账 · 民国十六年首笔（「陆婶」→「陆先生」的唯一一次笔迹变化）
##   LU_FRAGMENT   附一.4 陆敬之残页（A2 被烧剩的半张）
##
## 另外两条**不是正文**、不参与渲染，只做逐字校验锚点：
##   LU_FRAGMENT_NOTE  附一.4 正文之后的说明句（「到此为止。后面空白。」）
##   ZHOU_NO_NOTE      `docs/story.md:890` 的硬规矩：「这一处不许有任何注解」（陆婶→陆先生）
##   ⇒ 页面只在原稿处显示 ZHOU_LEDGER / ZHOU_EARLY 的正文，两句说明一个字都不进纸面。

const FAKE_MILL := """民国十五年十一月十七，晴。

卯时开闸，放水三刻，溉田十二亩。
收粮 三石。
午，陆氏子过河，在闸下。
夜，陆家来人，言子未归。
付洋 三十，抚。

---

二月。

	卯时开闸。
	未告陆家。

未告陆家。

---

春，陆家不再来了。
"""

const RAW_MILL := """民国十五年十一月十七，晴。

卯时开闸，放水三刻，溉田十二亩。
收粮 {{三石二斗|三石}}。
午，陆氏子过河{{。|在闸下。}}
夜，陆家来人，言子未归。
付洋 {{三十|三|二十|三十}}，抚。
---

二月。

	卯时开闸。
	未告陆家。

未告陆家。
未告陆家。
---

春，陆家{{迁|走了|不再来了}}。
"""

const ZHOU_LEDGER := """民国三十五年
三月十七  陆先生来，取去叁元。
六月十九  陆先生来，取去叁元。
九月廿二  陆先生来，取去伍元。
十二月三  陆先生来，取去伍元。
"""

const ZHOU_EARLY := """民国十六年
九月初八  陆婶来，取去伍元。
"""

const LU_FRAGMENT := """……字迹与村志所载不同，疑非陆万山……

今夜去老井
"""

## —— 以下两条是校验锚点，不上纸 ——
const LU_FRAGMENT_NOTE := "到此为止。后面空白。"
const ZHOU_NO_NOTE := "这一处不许有任何注解。"


## 双本默认内容＝《水簿》一对（假本誊清 / 真本原稿）。
static func mill_pair() -> Dictionary:
	return {"fake": FAKE_MILL, "raw": RAW_MILL, "left_title": "假本 · 誊清", "right_title": "真本 · 原稿"}


## 单页版《水簿》：右页原稿为空 ⇒ `diary_view.gd` 进单页模式，右页只画一页空白
## 并写「原稿缺损」。**一个字的真本内容都不许伪造**（RAW_MILL 是真本正文，
## 那两个年代玩家没资格看到它）。
##
## 依据 `docs/story.md:348-357` §5.6「暗龛：一个位置的四十年」：
##   · A1 1926「磨坊是磨坊，**还没有暗龛**」「真《水簿》**沈万山随身带着**，天天记」
##   · A2 1951「账房新砌出暗龛，**里面空着**」「仍在沈万山身上」
## ⇒ 这两帧磨坊柜上能翻到的只有假本，没有第二本可对照。
## A3 1976「同一个暗龛，沈德昌挖地基时**从里面挖出真本**」⇒ 那帧才是两本对照。
static func mill_fake_only() -> Dictionary:
	return {"fake": FAKE_MILL, "raw": "", "left_title": "假本 · 誊清", "right_title": "原稿缺损"}


## 按热点的 book id 取这本书该显示什么。返回空字典 ⇒ 这个 id 不认识（调用方别硬开）。
##   "mill"      两本对照（A3 起，真本出土之后）      → mill_pair()
##   "mill_fake" 只有假本（A1/A2，原稿不在磨坊）      → mill_fake_only()
## 数据侧对应 `data/frames.json` 里各帧 hotspots 的 `"diary"` 值。
## 周有田的往来账（A5 校史室那只木箱里翻出来的）。
## 两页都是真页：左＝民国十六年那一页，右＝民国三十五年那一页，相隔十九年。
## 没有"假本/真本"之分，所以标题不用 假本/真本 那套。
static func zhou_pair() -> Dictionary:
	return {"fake": ZHOU_EARLY, "raw": ZHOU_LEDGER,
		"left_title": "民国十六年 · 前页", "right_title": "民国三十五年 · 后页"}


static func zhou_evidence(year: int) -> Dictionary:
	return {
		"key": "《周有田往来账》",
		"name": "《周有田往来账》",
		"source": "学校 · %d" % year,
		"year": year,
		"text": "一本没有封皮的旧账。民国十六年那页只记着一行：「陆婶来，取去伍元」。"
			+ "民国三十五年那页记满四笔：「陆先生来，取去」。"
			+ "同一双手，记了十九年。",
	}


## 按 book id 取对应证物卡（`diary_view.collect_copy` 用）。
static func evidence_for(book_id: String, year: int, single: bool) -> Dictionary:
	match book_id:
		"zhou_ledger":
			return zhou_evidence(year)
		"mill_fake":
			return mill_fake_evidence(year)
		_:
			return mill_fake_evidence(year) if single else mill_evidence(year)


static func book(book_id: String) -> Dictionary:
	match book_id:
		"mill":
			return mill_pair()
		"mill_fake":
			return mill_fake_only()
		"zhou_ledger":
			return zhou_pair()
		_:
			return {}


## 《水簿》作为证物入档时用的卡片（"复刻一份在背包里"）。
##
## key 用「《水簿》」这种不带 "::" 的地标写法：`evidence_store.gd:85-93` 的 normalize_key
## 只把带 "::" 的当家具键（过族表），不带 "::" 的按地标归一 —— 书不是谁家的家具，
## 换年代也是同一本，正好用地标命名空间。
##
## text 是**摘要**，不是全文：证物档案是「清单 + 摘要」，全文只留在本文件的 RAW_MILL 里。
## 将来做举证（对质时把书呈上）时，拿 key 查这张卡、再按 key 取 RAW_MILL 翻全文即可，
## 不存在两份正文对不上的问题。
static func mill_evidence(year: int) -> Dictionary:
	return {
		"key": "《水簿》",
		"name": "《水簿》",
		"source": "磨坊 · %d" % year,
		"year": year,
		"text": "磨坊柜台上的誊清本，字迹整齐得不像日常记账；"
			+ "墙基暗龛里的原稿有四处涂改。两本对照可读。",
	}


## 单页年代（A1/A2）入档的那条观察：只能写玩家真正看见的东西。
## key 与 mill_evidence 相同（同一件物件、不同年代的观察）⇒ 档案里仍是一张「《水簿》」卡，
## 这年追加一条观察（`evidence_store.gd:102-128` 的 RESULT_NEW_OBSERVATION）。
## ⚠️ 摘要里**不许提暗龛里有什么**：`docs/story.md:359`「A2 空龛是一次暗示，不是答案」，
##    这两帧玩家还读不到真本，也不能从摘要里提前知道龛里是空的。
static func mill_fake_evidence(year: int) -> Dictionary:
	return {
		"key": "《水簿》",
		"name": "《水簿》",
		"source": "磨坊 · %d" % year,
		"year": year,
		"text": "磨坊柜台上的誊清本，字迹整齐得不像日常记账。"
			+ "柜上只有这一本，没有别的本子可以对。",
	}
