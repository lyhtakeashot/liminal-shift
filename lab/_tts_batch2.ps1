# 用 qwen-media.mjs (bailian_tts) 重生成 28 条旁听配音
# 音色：MCP 的 bailian_tts 只认中文音色名（schema 里列了 10 个），
# 英文名（longxiaochun 等）一律 400 Invalid voice。
#   农妇双人：温柔女声 / 电商直播女
#   男人双人：沉稳男声 / 老年男声
#   2026 路口：老年女声 / 老年男声
$ErrorActionPreference = 'Continue'
$n = 'C:\Users\lyh\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\node\bin\node.exe'
$s = 'D:\Documents\deepseek-harness\default-workspace\qwen-media.mjs'
$out = 'lab\_tts_raw2'
New-Item -ItemType Directory -Force -Path $out | Out-Null

$lines = @(
  ,@('a1_bang', 0, '温柔女声', '沈家赔了三十块洋钿。')
  ,@('a1_bang', 1, '电商直播女', '三十块？不少了。')
  ,@('a1_bang', 2, '温柔女声', '仁至义尽。陆家也认了。')
  ,@('a1_bang', 3, '电商直播女', '认了就好。这年头，肯赔钱的主儿不多。')
  ,@('a2_well', 0, '温柔女声', '民国十五年那场大水，你还记得？')
  ,@('a2_well', 1, '电商直播女', '记得。冲走了陆家一个后生。')
  ,@('a2_well', 2, '温柔女声', '听说就是那么没的。')
  ,@('a2_well', 3, '电商直播女', '可不就是。水嘛，说来就来。')
  ,@('a2_field', 0, '沉稳男声', '西头两户为地界打起来了。')
  ,@('a2_field', 1, '老年男声', '动锄头了？判了几年？')
  ,@('a2_field', 2, '沉稳男声', '动了。三号下午，姓王的先抡的。')
  ,@('a2_field', 3, '老年男声', '判了三年，当场就判了。人证物证都在。')
  ,@('a3_field', 0, '温柔女声', '老辈子的事，谁还记得。')
  ,@('a3_field', 1, '电商直播女', '我阿爸提过一句，说陆家……')
  ,@('a3_field', 2, '温柔女声', '提什么提。地里的活还没干完。')
  ,@('a3_field', 3, '电商直播女', '也是。')
  ,@('a4_site', 0, '沉稳男声', '这地基底下好像有东西。')
  ,@('a4_site', 1, '老年男声', '什么东西？')
  ,@('a4_site', 2, '沉稳男声', '老人都这么说。挖的时候别往西边深了。')
  ,@('a4_site', 3, '老年男声', '那就别挖了呗。')
  ,@('a4_field', 0, '沉稳男声', '邻村为水渠打人那事，你还记得？')
  ,@('a4_field', 1, '老年男声', '记得。七号那天，李家老二动的手。')
  ,@('a4_field', 2, '沉稳男声', '判了七年。')
  ,@('a4_field', 3, '老年男声', '对，七年。全村都知道。')
  ,@('a5_road', 0, '老年女声', '这路口老塌。')
  ,@('a5_road', 1, '老年男声', '年年补，年年塌。')
  ,@('a5_road', 2, '老年女声', '邪门。')
  ,@('a5_road', 3, '老年男声', '邪门。')
)

$ok = 0; $fail = @()
foreach ($row in $lines) {
  $scene = $row[0]; $i = $row[1]; $voice = $row[2]; $text = $row[3]
  $f = Join-Path $out ("{0}_{1}.wav" -f $scene, $i)
  if (Test-Path $f) { $ok++; continue }
  $res = & $n $s tts $text --voice $voice --out $f 2>&1
  if (Test-Path $f) { $ok++; "OK   $scene`_$i [$voice]"; }
  else { $fail += "$scene`_$i :: $res"; "FAIL $scene`_$i :: $res" }
}
"TTS_BATCH ok=$ok fail=$($fail.Count)"
$fail | Out-File -Encoding utf8 lab\_tts_fail.txt