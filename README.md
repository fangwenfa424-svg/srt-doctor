# srt-doctor 字幕医生

给短视频创作者用的 SRT 字幕检查与修复工具。零依赖，一个 Python 文件，下载就能跑。

做抖音 / 小红书 / YouTube Shorts 时，字幕最常出这几种问题：

- 两条字幕时间**重叠**，播放器显示错乱
- 一条字幕只闪 0.3 秒，**根本看不清**
- 一行字太长，竖屏上**跑出画面**
- 剪完一段之后编号和顺序全乱了

srt-doctor 先把问题一条条列出来，再一键修好能自动修的部分（排序、去重叠、延长闪现字幕、重新编号）。它**从不改你的文字**，需要人工拆句的问题会单独报给你。

## 用法

```bash
# 检查：只报告，不改文件（有问题时退出码为 1，可接进剪辑流水线）
python3 srt_doctor.py check captions.srt

# 中文字幕阅读速度建议 --max-cps 12
python3 srt_doctor.py check captions.srt --max-cps 12

# JSON 输出，方便脚本调用
python3 srt_doctor.py check captions.srt --json

# 修复：写出新文件，原文件不动
python3 srt_doctor.py fix captions.srt -o captions.fixed.srt
```

试一下自带例子：

```bash
python3 srt_doctor.py check examples/sample.srt --max-cps 12
python3 srt_doctor.py fix examples/sample.srt -o /tmp/fixed.srt
```

## 检查项

| 类型 | 含义 |
|---|---|
| `overlap` | 与下一条字幕时间重叠 |
| `too-short` | 显示时长 < 0.8 秒，看不清 |
| `too-long` | 显示时长 > 7 秒，建议拆句 |
| `too-fast` | 阅读速度超标（默认 20 字/秒，中文建议 12） |
| `line-too-long` | 单行超过 42 字，竖屏会溢出 |
| `gap-too-small` | 与下一条间隔 < 80ms，可能闪烁 |
| `empty` / `bad-range` / `out-of-order` | 空字幕、时间倒置、顺序错乱 |

## 测试

```bash
python3 -m unittest -v
```

## English

srt-doctor is a zero-dependency CLI that checks and repairs SRT subtitle
files for short-video creators: overlapping cues, flash-by cues that are
too short to read, lines too long for vertical video, excessive reading
speed (chars/sec), and broken numbering after edits. `check` reports
issues (exit code 1 if any, `--json` for pipelines); `fix` writes a
repaired file without ever changing your text.

## License

MIT
