# VerseLume · 逐词流光

把一段歌剪成 9∶16 的歌词 MV。听到哪一个词，画面里就亮起哪一件东西。

<p align="center"><img src="assets/demo.gif" width="230" alt="晶光手写字、鸡尾酒、旋转唱片与月亮依次入画，配合粗黑、窄体和手写字"></p>

VerseLume 是一套可安装的 Agent Skill，也能直接从命令行使用。它把选段、取景、排字、声音和成片检查分开。换一个镜头时，原来的字幕和声音仍留在同一帧。

- **把 verse 唱完**　先听过门之后的部分，再决定在哪里收尾。输入录音过短时，主渲染器会提示检查音源。
- **首帧和封面单独构图**　实拍画面满屏裁切。可手动打关键帧，也可用 macOS Vision 在本机估计人脸位置。
- **让字体跟着歌走**　11 组配色和构图，粗黑体做正文，窄体与手写字做重音。可选灰尘消散、动态扫光、逐字错落、上浮、字影收拢和空心回声。
- **让名词变成实物**　内置 131 个物件键，支持自备透明 PNG、矢量标记与定时音效。光晕贴着物件边缘。
- **交付前复查**　导出 MP4 与独立 JPG。逐帧解码，核对帧数、画幅、黑帧、音视频时长、响度变化和真峰值。

[完整唱段复核](references/review.md) 会单独核对第一句、末句和副歌次数，生成首尾试听和带帧号的画面索引。片头歌名不计入唱词。

## 晶光版

在人物时间轴启用 `"clean": true`，字幕与封面去掉投影和整幅暗色层。给一句加 `"fx": "lustre"`，用竖线拆开引句和重音，`hit` 指定重音比引句晚几帧。反光沿着笔画移动。实物在同一帧入画，在下一句前离开。原有时间轴仍按原样渲染。

[晶光版示例](references/portrait.json) · [重音、玻璃水滴与素材检查](references/scene-review.md) · [新增物件名称和裁切坐标](assets/photo/crops.json)

## 安装与试跑

准备 Python 3.10 或更高版本、带 libx264 的 FFmpeg 和 ffprobe。以下命令适用于 macOS 的终端。已有仓库时直接进入目录安装依赖。

```bash
git clone https://github.com/TopusJohn/verselume.git "$HOME/.agents/skills/verselume"
cd "$HOME/.agents/skills/verselume"
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/demo.py demo-output
```

打开 `demo-output/result/01 视频/01 夜航.mp4`。演示使用合成音、程序生成的背景与原创短句，全程本地渲染。重复试跑请指定新的输出目录。

支持 Agent Skills 的客户端发现 [SKILL.md](SKILL.md) 后，可参考下面的请求。

> 用 $verselume 把这段 MV 剪成竖屏。保留完整副歌，重音字发光，唱到雨时落一滴水。一起导出封面。

## 用自己的素材

将 [示例时间轴](references/portrait.json) 复制到项目，修改音源、镜头、歌词和封面。路径相对 JSON。素材入点用秒，成片上的事件按 30 fps 从第 0 帧计，结束帧不含在内。

```bash
python scripts/studio/portrait.py project/edit.json --out proof --width 360
python scripts/studio/portrait.py project/edit.json --out export
python scripts/studio/verify.py export project/edit.json
```

将下列字段放进同一份时间轴中。文字在第 0 帧入场，杯子在第 6 帧随重音亮起，第 9 帧轻碰一下。

```json
{
  "clean": true,
  "lyrics": [{"f": 0, "text": "把夜色|倒进杯里", "fx": "lustre", "hit": 6}, {"f": 42, "text": ""}],
  "photos": [[6, 30, "sour", 0.73, 0.41, 0.24]],
  "sfx": [[9, "glass", 0.18]]
}
```

| 想做的事 | 入口 |
| --- | --- |
| 选完整唱段、核对人声、判断该用什么物件 | [剪辑方法](references/verses.md) |
| 竖屏跟随、定制字幕、物件、声音、批量导出 | [人物时间轴](references/portrait.md) |
| LRC 歌词或以秒为单位的短剪 | [简版命令](SKILL.md#秒级短剪) |
| 逐帧分层、粒子、字影与转场 | [按帧示例](references/frames.json) |

## 使用边界

需要自行准备有使用权限的录音与画面，标注歌词时间，复核人物、口型和唱段结尾。工具不会自动获取歌曲、识别歌手身份或生成口型。多人同框和极近特写需要人工选镜。自动取景依赖 macOS 与 clang。其他系统可手动设置取景，部分英文字体会回退，Apple 表情会跳过。演示和主流程在 macOS 上测试。

源码采用 [MIT](LICENSE)。随附字体、标志与生成素材的出处见[素材说明](assets/NOTICE.md)。仓库不含商用歌曲、艺人影像和实际歌词工程。
