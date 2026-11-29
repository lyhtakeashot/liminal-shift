extends Node

## 极简本地化（2026-11-29 加，为参赛英文版）。
##
## 设计取舍：**中文原文本身就是 key**，英文表在 `scripts/l10n_en.gd`。
##   · 不引入 Godot 的 .translation / tr() 体系：那要先给每条文案起 key，
##     而本项目的文案散在 `data/frames.json`、GDScript 常量、`_ref/**` 三处，
##     改造成本远高于收益（只剩两天）。
##   · 缺词条时**回退中文**，绝不返回空串——宁可露出中文，也不能出现空白框。
##   · 只在**渲染前的咽喉处**翻译（`hud.gd` 的检视框、`hearsay.gd` 的台词、
##     `diary_view.gd` 的书页、标题/结局界面），数据层保持单一中文源。
##
## 换语言只在**标题页**发生，进游戏后不热切（Main 场景一次性建好），
## 这是刻意的：热切要重建整棵 UI，收益为零、风险不小。

const EN_TABLE := preload("res://scripts/l10n_en.gd")
const SETTINGS_PATH := "user://settings.cfg"

const LANG_ZH := "zh"
const LANG_EN := "en"

## 语言状态放 **static**：`godot -s script.gd` 跑单测时脚本编译发生在 main loop
## 建立之前，autoload 的全局名（`L10n`）还没注册，直接写 `L10n.t()` 会编译失败；
## 所以对外提供 static 入口 `l10n_t()/l10n_block()/l10n_*()`，语言值也只有一份。
static var s_lang: String = LANG_ZH

var lang: String:
	get:
		return s_lang
	set(value):
		s_lang = LANG_EN if value == LANG_EN else LANG_ZH


func _ready() -> void:
	load_settings()


func is_en() -> bool:
	return l10n_is_en()


## 单条文案。多行文本用 `t_block()`（按行查表，行内标记原样保留）。
func t(zh: String) -> String:
	return l10n_t(zh)


## 段落级：按 "\n" 拆行逐行查表再拼回去。
## 《水簿》那种 `{{原字|改去|另写}}` 的标记是**行内**的，所以整行就是一条 key。
func t_block(zh: String) -> String:
	return l10n_block(zh)


func set_lang(v: String) -> void:
	l10n_set_lang(v)


func toggle() -> void:
	l10n_toggle()


func load_settings() -> void:
	l10n_load()


func save_settings() -> void:
	l10n_save()


# --- static 入口：不依赖 autoload 节点，`-s` 单测与游戏里行为一致 ---------------

static func l10n_is_en() -> bool:
	return s_lang == LANG_EN


static func l10n_t(zh: String) -> String:
	if s_lang != LANG_EN or zh == "":
		return zh
	return String(EN_TABLE.EN.get(zh, zh))


static func l10n_block(zh: String) -> String:
	if s_lang != LANG_EN or zh == "":
		return zh
	var out := PackedStringArray()
	for line in zh.split("\n"):
		out.append(l10n_t(String(line)))
	return "\n".join(out)


static func l10n_set_lang(v: String) -> void:
	var next := LANG_EN if v == LANG_EN else LANG_ZH
	if next == s_lang:
		return
	s_lang = next
	l10n_save()


static func l10n_toggle() -> void:
	l10n_set_lang(LANG_ZH if s_lang == LANG_EN else LANG_EN)


static func l10n_load() -> void:
	var cf := ConfigFile.new()
	if cf.load(SETTINGS_PATH) == OK:
		var v := String(cf.get_value("ui", "lang", LANG_ZH))
		s_lang = LANG_EN if v == LANG_EN else LANG_ZH


static func l10n_save() -> void:
	var cf := ConfigFile.new()
	cf.set_value("ui", "lang", s_lang)
	cf.save(SETTINGS_PATH)