---
name: verselume
description: 制作或返修抖音竖屏歌词短片，保留完整 verse，支持人物和镜头跟随排字、跨曲动效复查、人物跟随裁切与名词写实发光贴图、MV 混剪和歌手人像封面。支持非现场录音、批量选段、人声卡点、按歌曲设计字体和转场、少量 emoji 或发光动效、原声提响、逐帧检查。适用于有人物实拍的说唱短片、按参考片重剪、LRC 或人工逐词时间轴。
---

# VerseLume · 逐词流光

先听目标片段，分清用户指定的是哪一版录音、要做哪一段，以及哪个视频只供风格参考。分享链接的文案可能同时提到多首歌。优先使用指定录音或 MV 的音轨，避免擅自替换版本。

## 逐曲设计

重剪、跟人跟镜或同批多首时先读[逐镜排字与跨曲复查](references/shot-motion.md)。先看每首的镜头、歌词和演唱力度，为每首写下触发动作、依附对象、重复段落的变化和收尾。参考片只提供经验，避免沿用它的画面结构。先从干净底片重做。主句避让眼口，背后大字随实景，前景短句随人。换机位即使不换歌词也要重算位置。

交付前用 `python scripts/studio/scene_audit.py project/*-scene.json` 检查自定义合成导出的记录。对照多首的开场、主段、重复副歌和结尾，复看隐形物件、单一落点和相似动作序列。此工具不代替成片抽查或设备试听。

## 晶光版

- 重剪先读 [逐曲复核与物件调度](references/scene-review.md)。交付唱段要从重音开始并完整唱完。短测试片单独标注，不应充当成片。
- 每支至少 10 种不同的视觉素材，按具体物件、实拍插入镜头或意象去重。歌手是主角。物件随重音短暂出现并退场。字幕不用投影，也不放半透明渐变、暗带和底框。检查调色器和字幕层，亮场改用深字，暗场用浅字，必要时加窄描边。
- 用 `python scripts/studio/cue_audit.py 路径/*.json` 检查写实贴图的去重数量、时长与落点。此检查需配合肉眼看成片。3.6 秒的演示用 `--minimum 3`。
- 用 [人物时间轴](references/portrait.json) 的 `clean: true` 关闭整幅压暗、文字投影。镜头和封面用 `fill: 1`。重音行用 `fx: lustre`，用竖线拆开引句和关键词。以该行起始帧加 `hit` 对齐发光字和实物。保留字内反光和物件轮廓光，亮场可用深色墨水。

## 完整唱段、歌词核对和词义动效

制作或返修说唱片段时，先读[唱段、出镜与歌词校对](references/verses.md)。用人物出镜依据选封面，按句子和换人点选择时长，逐句复听方言与中英混唱。关键词可用 scripts/studio/wordmarks.py 的符号和灰白消散字。字幕排版不能悄悄改词。

选段前读[完整唱段复核](references/review.md)。从整首录音确定主歌或副歌的首字、最后一个尾音和必须听到的句子，独立填写 selection。歌名作为副歌重心时，首轮开头必须唱出，片头标题不计数。交片前运行 `scripts/studio/review.py`，复听 in.wav 和 out.wav，查看每支的画面索引与封面。逐项处理报错，另行核对实际唱词、歌手身份和口型。

## 优先使用歌手实拍

要做歌手短片、人物封面，或希望多首歌各有风格，先读[人物实拍剪辑](references/portrait.md)，使用 scripts/studio/portrait.py 和[时间轴示例](references/portrait.json)。默认用非现场版本，核对歌名、录音版本和唱段。封面与第一帧都看得到歌手。优先用表情、动作和景别完成转场，字幕避开眼睛。根据歌词偶尔加 emoji。用户点名发光特效时再增加光效层。

## 工作方式

- 先听完主歌后续的段落，确定有没有第二段主歌、桥段、变奏或尾唱。记下选段的入点、落点和依据。试听音源到头时先找同一版本的长录音，不能把试听结束当作唱段结束。多人交叠优先留原始交接。
- 默认走 [人物时间轴](references/portrait.md)，支持批量、独立封面、音量和逐帧检测。普通中文用粗黑体，关键词可用手写或窄体。用 photos 放透明实物，marks 放品牌轮廓。先确认具体事物和型号，无法确认时保留通用品类。每次只强调一个视觉重点。
- 使用完整画幅。优先手动定镜，需要追随时用 scripts/studio/autoframe.py 生成相对镜头起点的取景关键帧。在多人、侧脸、抬头、转身处逐镜检查。对不上的正面演唱换为其他镜头。
- 只有 LRC 或以秒为单位的短剪，可按下方简版渲染。需要多层粒子或精确到帧的重排，用文末按帧模式。三个入口的时间轴格式独立。
- 首次启动先核对 Python、requirements.txt 和 FFmpeg。可执行 `python scripts/demo.py demo-output` 在新目录测试。实际素材与渲染结果放在独立项目下，导出前核对使用范围。

## 剪辑

1. 有 MV 时先找同段的干净镜头。若已有压制文字，逐镜检查能否重构图、用上下分屏，或保留原字只加图案。没有合适 MV 时按段落选相关实拍或可用的素材库视频。记录每段的来源及可用范围，保持色调和人物连贯。
2. 先把人声分成容易读的短句。LRC 用来粗排，把连读、提前入拍和重音另行试听后细分为 cues。中文通常每组 2 到 7 字，英文按实际连读分组。鼓点主要用于切镜。
3. 依据该镜头内人物运动和留白放置主句。按意思选少量图案，等关键词唱到才画出来。重复句可用 echo 或 tilt 形成空心字回声。高亮可用竖线拆分色块，注意英文空格。
4. 先出预览。检查首帧、每个转场前后、密集文字、人物眼睛和手机右侧互动区，监听快句和停顿处。修正后导出，并核对时长、解码、音轨、首尾帧和画幅。

## 秒级短剪

需要 Python 3.10+、Pillow 10+、带 libx264 的 FFmpeg 和 ffprobe。在项目中建立 edit.json，所有媒体路径相对这个文件。下例从有音轨的 MV 剪出三秒。

```json
{
  "audio": "mv.mp4",
  "duration": 3,
  "shots": [
    {"at": 0, "file": "mv.mp4", "from": 0, "push": 0.06},
    {"at": 1.5, "file": "mv.mp4", "from": 1.5, "punch": 0.12, "sweep": 0.22}
  ],
  "cues": [
    {"at": 0, "end": 1.5, "text": "最后一班|地铁", "w": 0.75, "colors": "wa", "fx": "slide"},
    {"at": 1.5, "end": 3, "text": "开去哪", "w": 0.56, "fx": "echo"}
  ],
  "stickers": [
    {"at": 1.55, "end": 2.92, "icon": "question", "color": "a", "w": 0.3, "x": 0.76, "y": 0.24}
  ]
}
```

从本技能目录执行，输出用新文件名。

```bash
python scripts/render.py /path/to/edit.json /path/to/check.mp4 --preview
python scripts/render.py /path/to/edit.json /path/to/final.mp4
```

- `audio` 接受歌曲文件或带声音的视频。用 `start`、`duration`（秒）选择音频区间。使用整轨 AAC 时直接复制音频。默认 30 fps，1080×1920，预览宽 432 像素。
- 成片时间从零开始。`shots` 第一段从 0 起，后续按 `at` 递增。`from` 为原视频入点，`speed` 为倍速。检查每段剩余时长。仅当音频源同时是 MV 时可省略 shots。`pan` 是多余裁切范围的水平和竖直比例，默认 [0.5,0.5]。`box` 是预裁切的 [左,上,宽,高] 比例。`panels` 可按 [[上,下,水平比例],[上,下,水平比例]] 取两段画面竖向拼接，`film` 设为 true 可给下半幅着色并加分割线。
- `lrc` 和 `cues` 二选一。LRC 使用音源原时间，可用 `offset` 秒微调，正值延后。cues 和 stickers 的 at、end 均用成片秒数。`x`、`y` 是中心位置在画幅中的比例，`w` 是相对画宽，`angle` 为逆时针角度。
- `fx` 支持 pop、bounce、slide、hit、rise、echo、tilt、title、still、serif。斜衬线字可设 `font` 为 serif，也可指向字体文件。配色 w 白、r 红、b 蓝、a 青、p 粉、y 黄、g 绿。`colors` 按竖线分段，也可传十六进制色值数组。
- `icon` 支持 rain、ring、tear、phone、msg、question、pin、heart、break、swash、wave、cross、star。传 `file` 指向透明 PNG 可替代内置图案。用 `color` 设光色，`spin` 设总旋转角度，`fall` 设下落距离占画高的比例。
- 中文使用 [DouyinSans](https://github.com/bytedance/fonts) 和随附的 [OFL](assets/OFL.txt)。英文优先用系统 Arial Black 和 Georgia Bold Italic，缺失时回退到随附字体。

## 按参考视频逐帧重剪

遇到要求复刻参考片、增加物件与字体、逐帧调整卡点的任务，使用 `scripts/motion.py` 和 [按帧示例](references/frames.json)。需要 NumPy 及上面的依赖。先把示例复制到媒体所在目录并改名。时间轴与旧版 edit.json 分开使用。

1. 用 ffprobe 核对原片、上一版的帧率、时长、音轨起点。帧率不一时先对齐时间戳，区别画面帧数与音轨长度。抽查首尾黑场，逐帧看中间字幕带。区分开始拖影、落稳、重音覆盖、退场四个时间点。比较重剪时要单独核对同拍的字形和上下叠字，背景差异会影响像素统计。
2. 字幕密集处优先保住字腔。重音可压在底字上，调低底层透明度并让底字在重音离开时短暂回显。按歌词安排有动作的物件，如消息弹出、指针转动、断链、碎心。重复句子变换构图或字型，注意手机屏幕的可读性。
3. `rebuild` 用镜头表和重新编排的字，`native` 用原视频和附加效果。原片若有压制字幕，标明哪些保留，避免重复覆盖。先用 432 像素宽预览，再检查成片中关键帧。
4. 从技能目录执行以下命令。渲染从音轨开头开始，音频比画面长超过 80 毫秒时会按画面时长剪短。若需要其他起点，提前准备好音频片段。

```bash
python scripts/motion.py /path/to/frames.json /path/to/proof.mp4 --mode rebuild --width 432
python scripts/motion.py /path/to/frames.json /path/to/recut.mp4 --mode rebuild
python scripts/motion.py /path/to/frames.json /path/to/plus.mp4 --mode native
```

- `fps` 建议 30，`frames` 是总帧数。第 0 帧开始，区间包含 f，不含 to。shots 由 f 递增，第一段从 0 起，原素材入点 from 仍用秒。native 模式优先取 original 视频，未指定时取 audio 中的视频。建立 cues、objects、particles 三个列表，空时用 []。
- `x`、`y` 是中心点相对全幅宽高的比例。文字 w 和 h **都用画面宽度为单位**。文字 mode 默认 rebuild，物件 mode 默认 both。粒子在两种模式均生效。底到顶依次为画面、粒子、物件、文字和 front 为 true 的物件。
- 文字 fx 支持 hold、push、punch、echo、red、typeout、overlay、smash、stack、wipe、ghost、ripple、roll、recoil。typeout 需给 swap 帧号，fade 为过渡帧数，residual 为底字保留比例。可加 back 指定回显帧，velocity 为 [横向模糊宽度比例,起始帧]。sheen 为 true 时字内出现高光，outline 指定空心描边色。以竖线切开歌词，colors 用 w 白、r 红、b 蓝、p 粉、y 黄、i 淡金、c 青、g 薄荷、v 紫，或传色值数组。
- font 选 han、wide、italic、slab、script、mono 或字体文件绝对路径。英文优先使用 macOS 系统字体 Arial Black、Times New Roman Italic、Impact、Brush Script、Courier New Bold。缺失时回退到抖音美好体。
- 物件 name 可选 stop、drop、water、cloud、phone、text、ask、pin、gauge、chain、star、gem、mic、butterfly、dice、heart，另有 glint、beam、line/swash、line/wave、line/cross、line/heart。glow 控制光色，spark 控制闪点。可用 fx 组合 phone + buzz（message 最多五个汉字）、chain + snap、heart + split、butterfly + flight、dice + throw、water + ring。用 dx、dy、spin 指定总位移和旋转，前两项为比例，旋转用度。粒子 kind 支持 rain、spark、bubble、warp、flare。

## 从复刻过渡到原创

用户允许自由发挥时，保留指定录音，先挑一件能在几句歌词中反复出现的物件。给它设计开场、变化与收尾，如玻璃心变为雨滴、落水激起涟漪、结尾变红后裂开。主字跟随唱词，镜头推动和光感跟随实测低频与鼓点，给动效错开起点。人像逆光且背景足够干净时，用亮度或色差提取轮廓，把一部分回声字放到人后，主句保留在前景。

先在缩略图中看整段冷暖变化，再按手机尺寸重看。重点检查每句交接前后 3 至 5 帧，处理重叠、笔画封闭、高光过曝和视线遮挡。循环设计需分别核对画面和声音。用户需要对比时提供同一时间轴的前后版本，并说明哪些素材或镜头由剪辑者另选。
