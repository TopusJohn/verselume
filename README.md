# VerseLume · 逐词流光

**把一段歌剪成竖屏歌词 MV，让字跟着人走，让重音落在画面里。**

<p align="center">
  <img src="assets/gallery/tide.gif" width="30%" alt="潮汐，月亮向右移动，手写字跟随，信封和水滴依次亮起">
  <img src="assets/demo.gif" width="30%" alt="夜航，晶光字配合酒杯、唱片和月亮">
  <img src="assets/gallery/rail.gif" width="30%" alt="末班车，晚霞里的歌词在切镜时跳到另一侧的留白">
</p>

<p align="center"><b>潮汐</b>　随景移动　　 ·　　 <b>夜航</b>　重音扫光　　 ·　　 <b>末班车</b>　切镜换位</p>

VerseLume 是一套可以装进 AI 助手的 [Agent Skill](SKILL.md)，也能从命令行运行。你准备录音、画面和歌词时间轴，它提供选段方法、竖屏取景、文字动效、物件合成和成片检查。上面三段均由仓库内的脚本在本地渲染，使用原创画面和短句。

[安装与试跑](#安装与试跑) · [复现首页动图](#复现首页动图) · [让字跟着镜头走](#让字跟着镜头走) · [批量检查](#批量检查)

## 看完整作品

在抖音 [@作业纸](https://www.douyin.com/user/MS4wLjABAAAASdfx2LbH5RjFEVxObES9Em3jVwGSO7-Lkn9rqgcY-6OAfZhP-LvFg4Lv5vWqUUIA) 看实拍画面里的人物、歌词和音乐如何配合。

[艾志恒 Asen《在雨后醒来》](https://www.douyin.com/video/7724744143167114515)　·　[艾志恒 Asen《唯唯》](https://www.douyin.com/video/7724734019836890408)

## 先试一句提示词

> 用 $verselume 把这段 MV 剪成 9∶16。保留第二段主歌，唱完尾句再收。前半段让字沿车窗移动，切到正脸时换到肩侧。第一次唱到雨，让水滴点亮一个字。第二次让字映到水面上。先出小样，再导出视频和独立封面。

做一批歌时，先把首屏、主歌、副歌和尾句并排看。关掉声音后，画面里还有什么能让你认出这首歌？如果只剩配色不同，回到镜头里找新的动作。可以从一段手势、一阵风或车窗外的光开始。

## 让字跟着镜头走

![末班车第 14、48、49、68 帧，同一句歌词在切镜前后从左上方移到右侧](assets/gallery/shot-cut.png)

**同一句话，两个机位。** 左边两帧，字沿着电线往左移。第 49 帧切镜，太阳来到画面左侧，字直接落到右边。后两帧里，电车跟着重音入画。这样既能保留一句话，也不必让字幕横穿画面。

把下列对象放进人物时间轴的 `lyrics` 数组。示例来自 [末班车的渲染脚本](scripts/gallery.py)，下一句从第 75 帧开始。

```json
{
  "f": 0, "text": "下一站|是黄昏", "fx": "lustre", "hit": 7,
  "ink": "gold", "font": "han",
  "motion": [
    [0, 0.50, 0.34, -4, 1.00],
    [43, 0.34, 0.36, -7, 0.92],
    [49, 0.68, 0.52, 5, 0.92, true],
    [74, 0.60, 0.49, 1, 1.00]
  ]
}
```

每个关键帧依次填写 **本句内的帧号、横向位置、纵向位置、角度、缩放**。位置用画幅比例，左上角为原点。末尾的 `true` 表示到这一帧才换位置。普通关键帧之间平滑移动。省略 `motion` 时沿用原来的位置。

轨迹可以手工标，也可以由剪辑工程的跟踪结果生成。内置的 macOS 人脸检测用于竖屏取景，歌词轨迹要另行提供。人物遮字、前后景分离和实景光流的做法见[逐镜排字指南](references/shot-motion.md)。

## 安装与试跑

准备 Python 3.10 或更新版本、支持 libx264 的 FFmpeg 和 ffprobe。以下命令适用于 macOS。已有仓库时直接进入目录安装依赖。

```bash
git clone https://github.com/TopusJohn/verselume.git "$HOME/.agents/skills/verselume"
cd "$HOME/.agents/skills/verselume"
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/demo.py demo-output
```

打开 `demo-output/result/01 视频/01 夜航.mp4`。在 `02 竖屏封面` 中可以找到独立的 JPG。演示使用本地生成的音轨，无需下载歌曲。重复运行时请改用新的输出目录。

## 复现首页动图

```bash
python scripts/gallery.py demo-output-gallery
```

脚本会绘制海面、月亮、楼群与电线，再交给人物时间轴渲染器。输出目录中有 `tide.gif`、`rail.gif` 和切镜对比图。打开 `tide/edit.json` 或 `rail/edit.json` 可以查看全部参数和对应的 MP4 工程。

<p align="center">
  <img src="assets/gallery/tide-cover.jpg" width="26%" alt="潮汐的月夜山海封面">
  <img src="assets/gallery/night-cover.jpg" width="26%" alt="夜航的中英混排封面">
  <img src="assets/gallery/rail-cover.jpg" width="26%" alt="末班车的落日城市封面">
</p>

封面可以单独选帧。做真人 MV 时，优先选眼神自然、口型清楚的画面，再用 3∶4 居中裁切预览检查歌名和人脸。

## 用自己的素材

1. **选完整唱段。** 听到下一句或下一位歌手接唱，记下首字和最后一个尾音。以录音为准，别把试听截止点当成结尾。[选段与歌词核对](references/verses.md)
2. **确定镜头。** 优先用同曲 MV。检查人声和口型，在明显错位处安排合适的过场。先确定竖屏取景，再定字的位置。[人物时间轴](references/portrait.md)
3. **只强调该强调的词。** 内置 11 组视觉风格、131 个物件键。用 `|` 分开引句与重音，`hit` 指定重音晚几帧。支持透明 PNG、矢量标记和定时音效。[物件与晶光](references/scene-review.md)
4. **先看小样。** 把[示例时间轴](references/portrait.json)复制到项目目录，替换音源、镜头、歌词和封面。文件路径相对 JSON，素材入点用秒，成片按 30 fps 从第 0 帧计，结束帧不含在内。

```bash
python scripts/studio/portrait.py project/edit.json --out proof --width 360
python scripts/studio/portrait.py project/edit.json --out export
python scripts/studio/verify.py export project/edit.json
```

## 批量检查

| 想检查什么 | 用什么检查 |
| --- | --- |
| 开头有没有唱出指定句、尾音是否保留 | [完整唱段复核](references/review.md)输出首尾试听和带帧号的画面索引 |
| 贴图是否重复、过大或太靠边 | [cue_audit.py](scripts/studio/cue_audit.py) 读取人物时间轴 |
| 主句是否总在同一处，物件有没有被遮住，不同歌曲的动作顺序是否相似 | [scene_audit.py](scripts/studio/scene_audit.py) 读取[布局记录](references/shot-motion.md) |
| 黑帧、画幅、声画时长、响度和真峰值 | [verify.py](scripts/studio/verify.py) 检查输出文件 |

```bash
python scripts/studio/cue_audit.py references/portrait.json --minimum 3
python scripts/studio/scene_audit.py project/*-scene.json
```

第二条命令需要从自定义剪辑工程中导出的布局记录。它会提示疑似重复的动作序列，无法从视频直接判断风格。普通的歌词时间轴和 MP4 不能替代这些记录。遇到提示，回看对应帧和连续动作，优先确认眼睛、嘴和字幕都能看清。

只有 LRC 或秒级时间轴时用[简版命令](SKILL.md#秒级短剪)。需要逐帧分层、粒子和字影时可参考[逐帧示例](references/frames.json)。

## 素材与许可

请使用有权使用的录音、歌词和画面。工具不会自动获取歌曲、识别歌手身份或生成口型。自动取景依赖 macOS 与 clang，其他系统可以手动设置取景。部分系统字体会回退，Apple 表情会跳过。

代码与文档采用 [MIT](LICENSE)。随附字体、图形和标志的出处见[素材说明](assets/NOTICE.md)。公开示例不含商业录音、艺人影像和实际歌曲的歌词工程。
