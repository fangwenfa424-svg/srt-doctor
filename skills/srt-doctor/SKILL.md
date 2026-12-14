---
name: srt-doctor
description: 检查并修复 SRT 字幕文件：字幕重叠、闪现过短、阅读速度过快、单行过长（竖屏溢出）、间隔过小、空字幕、时间倒置。适用于短视频创作者导出字幕后、烧录/发布前的质检；修复时只动时间轴，绝不改字幕文字。
---

# srt-doctor 字幕医生

零依赖 Python 工具，`scripts/srt_doctor.py`，Python 3.8+ 直接跑。

## 什么时候用

- 用户给了 .srt 文件，要求检查、质检、修复字幕
- 视频导出前检查字幕会不会重叠、闪现、看不清、超出竖屏
- 批量处理一个文件夹里的字幕

## 怎么用

检查（只报告，不改文件）：

```bash
python3 scripts/srt_doctor.py check captions.srt
python3 scripts/srt_doctor.py check captions.srt --max-cps 12   # 阅读速度阈值（字/秒）
python3 scripts/srt_doctor.py check captions.srt --json         # 机器可读输出
```

修复（输出新文件，不覆盖原文件）：

```bash
python3 scripts/srt_doctor.py fix captions.srt -o captions.fixed.srt
```

修复只做：按时间排序、消除重叠、把闪现字幕延长进后面的空档、删空字幕、重新编号。**绝不改字幕文字**；阅读速度过快、单行过长这类需要拆句的问题，报告里会标出来，交给人改文字。

## 报告怎么读

- `overlap`：两条字幕时间重叠，播放时会叠在一起
- `too_short`：显示时间太短（闪现），观众看不清
- `too_fast`：阅读速度超过阈值（默认 20 字/秒，竖屏短视频建议 12）
- `line_too_long`：单行太长，竖屏会溢出画面
- `gap_too_small`：相邻字幕间隔太小，眼睛跟不上
- `empty` / `bad_range` / `out_of_order`：空字幕、结束早于开始、顺序乱

## 给用户的汇报方式

先说查出几个问题、最严重的哪条，再说修好了几个、剩下几个需要改文字。不要把完整 JSON 糊给用户。
