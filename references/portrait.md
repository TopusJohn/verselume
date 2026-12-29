# 用真实人像剪一首歌

## 先听录音，再剪画面

1. 确认歌名、唱段和版本。除非特意要现场版，听开头、过门和句尾，排除观众接唱、扩声、返听和主持人声音。唱段相同的不同歌曲也要核对正式曲名。换歌要标明，不能拿现场版的时间点套在录音室版本上。
2. 选歌手本人的实拍。优先找同曲 MV 对应段，再考虑同歌手其他作品。保留来源，标记跨曲混剪。原画只剪辑、裁切、调色，人物保持真实动作。混剪优先选走动、转身或侧面，避开明显错口型。镜头内的原音始终静音。不要生成或驱动歌手肖像。
3. 单独找一帧睁眼、脸清楚、下方能放歌名的封面。第一帧也要看得到人。首句直接唱，开头两三秒用近景和一次构图变化建立节奏。检查切点前后、镜头中点和大幅移动处的人脸。有压制字幕时，用裁切去掉，或换镜头。别把额头、眼睛或嘴挤出画面。
4. 每首先选一个视觉方向。安静段落让画面和字都慢下来。快嘴用短句和重音。优先用走位、灯光或视线变化剪接。只在有对应意象的少数词旁放 emoji，避免每首都加。实测原片分辨率，低清横屏大特写可保留横向留白。
5. 实际听人声后标注每个字组。检查首尾是否切字、重音是否落在发音处、夜景有没有把脸压黑。在手机大小的预览中复看，每个封面和第一帧分开审。批量点播页用真实封面，逐首验证相对路径、播放、下一首和来源。

## 满屏与原唱口型

优先使用同曲高清 MV。默认排除演唱会画面、现场录音和观众翻拍。先把 MV 音频与目标唱段转为同采样率单声道，以短时频谱粗定位，再用波形互相关精调，注意反相及重复副歌。在开头、中间和尾句各复查一次。按实际唱词、嘴部和发音微调，波形一致本身不能证明口型一致。找不到对应唱段时，用同名专辑预告、动作、侧影与环境镜头过渡，列明素材关系。

满屏时用 fill 1，避开带留白的 ivory 样式。先检查原素材边缘黑条和压制歌词位置，再设 top、bottom、center、endcenter。封面与首帧单独挑。碰到眼睛或嘴的特效优先挪到侧面，在同一句里尽量少移动主字。发光控制在字与物件附近。用短音效呼应重点动作，合成后重新限峰、抽听并与原时间轴查时移。

## 时间轴

复制同目录 portrait.json 到素材目录，每首一份，文件名和 id 各自唯一。示范文字需换成目标唱段。素材路径相对 JSON。顶层 audio 和 start 指向录音文件及其秒数，frames 为 30 fps 下的总帧数。所有镜头与歌词的 f 按成片帧计，两表分别从 0 严格递增。末段延续到成片结束，空字串可让字幕消失。需单独显示片名时给第一句加 "poster": true 并填好文字。

cover 和 shots 中的 file、start（秒）决定原片取景。center 横向归一化，0.5 为画心，endcenter 用于跟随人物横移。top、bottom 限定源帧可用高度。fill 为所占竖屏画高（晶光版 clean 开启时必须为 1），exposure 大于 1 时提亮。先检查原片旋转方向，确保区间足够。credit 可指定封面署名，subtitle 可写英文副题。emoji 的键是歌词起始帧的字符串。分组标记 | 每句至多一次，前后要有文字。

| look | 构图与可选歌词字段 |
|---|---|
| letter | 冷色手写副题，分组可拆上下两行。rule 显示短线 |
| skyline | 天光与粗黑体，drop 让短句末字下落 |
| cab | 夜街黄字，分组后下行放大 |
| text | 靠左排版，bubble 给指定短句加聊天气泡，right 为真时靠右 |
| smoke | 灰色纪实，accent 用冷灰色突出末句 |
| scarlet | 红色手写副题，script 给简短英文做笔触揭示 |
| day | 黑白与窄体，分组给后半句上色 |
| alley | 暖色街拍，带分组的句子用金色 |
| ivory | 奶白宽幅，封面及所有镜头填 fill 约 0.53，留出浅色字区 |
| train | 暮色回声，echo 取 0 至 3 逐句处理重复句。cover_title 可用短前缀和长主标题，中间用竖线分隔 |
| horse | 冷色正面人像，手写英文副题和双色重音 |

## 实物、字体和跟随裁切

[晶光版](scene-review.md) 支持分组跟唱、笔画发光和按帧落下的水滴。使用旧版 ivory 的留白排版，请关闭 clean。

给歌词行选择 `font`，普通中文用 `han`，重音可选 `brush` 手写或 `narrow` 窄体。`fx` 取 `shine` 扫光、`stamp` 弹入、`reveal` 笔触揭示、`dust` 冷灰消散。前三种还支持 `ink` 取 `crystal`、`scarlet`、`pearl`、`honey`、`chalk`、`mint` 或十六进制颜色。使用这些效果时整行合并显示，双行排版用原生 look 和竖线分组。

在顶层增加实物和标记。格式依次为起始帧、结束帧（不含）、名称或透明 PNG、中心横坐标、中心纵坐标、相对画宽的尺寸。文件相对时间轴，避免在不可信的时间轴中引用私有文件。

```json
{
  "photos": [[0, 22, "sour", 0.72, 0.43, 0.23], [43, 63, "props/shoe.png", 0.26, 0.44, 0.24]],
  "marks": [[88, 107, "left", 0.28, 0.44, 0.18]]
}
```

内置 photos 有 sour、mic、vinyl、jersey、bottle、plane、letter、umbrella、jacket、chrome。marks 可用 left、right、mill、snow、water、toyota、wechat 等，完整名称见 scripts/studio/wordmarks.py。外部文件只用于 photos。

另有 16 件写实贴图。bear 为绿绒熊，blue 为蓝蝶，bolt 为闪电，moon 为月亮，malatang 为麻辣烫，mahjong 为麻将牌，kite 为风筝，taxi 为出租车，torch 为火把，sword 为剑，knight 为马头棋子，helmet 为头盔，flower 为花，camera 为相机，droplet 为水滴，clock 为时钟。优先按词义挑选，遇到已有画面特写可略过。短句的 stair、echo、lift、flash 用法和选段字段见[完整唱段复核](review.md)。

镜头可以加 `"centers": [[0,0.42],[16,0.51],[29,0.57]]`。帧号从该镜头起点计，中心按原图宽度归一化。centers 比 endcenter 优先。macOS 配备 clang 时可选本地检测，命令会在原目录新建时间轴，临时人脸框用完即清理。

```bash
python scripts/studio/autoframe.py /path/to/edit.json /path/to/tracked.json
```

检测适合 16∶9 横屏素材。先用 center 指向目标人物。已有关键帧或设置 `"follow": false` 的镜头跳过检测。封面单独构图。导出时只选原版或跟随版其中一份。

## 给动作配轻声效

顶层的 `"sfx": [[5, "glass", 0.18], [40, "zip", 0.14]]` 表示起始或落点帧、音色、0 到 1 的线性强度。可选 glass、drop、msg、sparkle、zip、air、lift、blade、engine、hit、thunk、iron、pop、tap、tick。滑动音的峰值对准指定帧。只挑少数重拍，先从低强度起听。省略该字段可关闭声音装饰。修改 sfx、入点或音量后，重新生成音频缓存。编码后检查真峰值与人声清晰度。

## 导出与检查

使用 Python 3.10+、Pillow 10+、NumPy、SciPy、resvg-py、带 libx264 的 FFmpeg 和 ffprobe。参考字型和 Apple Color Emoji 来自 macOS。其他系统会回退到随附字体并略过 Apple 表情。该渲染器无需编译 Metal。从技能目录执行，输出选新路径。

```bash
python scripts/studio/portrait.py /path/to/edits/*.json --out /path/to/proof --width 324
python scripts/studio/portrait.py /path/to/edits/*.json --out /path/to/export
python scripts/studio/verify.py /path/to/export /path/to/edits/*.json
```

只看封面时加 --covers-only。默认会提响原声并限峰。画面单独调整时可用 --cache 指向同一组时间轴之前生成的 proof-audio 文件夹。只要改了录音、入点或时长就要重新生成音频。核对编码后真峰值、同段响度差、音画时长、黑帧和封面尺寸。另行听检音质与歌词对齐。顾及源画质和素材使用范围，交付时说明版本与来源。
