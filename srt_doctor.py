#!/usr/bin/env python3
"""srt-doctor: check and fix SRT subtitle files.

Zero-dependency CLI for short-video creators who burn subtitles into
Douyin / Xiaohongshu / YouTube Shorts clips and keep hitting the same
problems: overlapping cues, cues that flash by too fast to read, lines
that run off the side of a vertical video, and broken numbering after
an edit.

Usage:
    python3 srt_doctor.py check captions.srt
    python3 srt_doctor.py check captions.srt --json
    python3 srt_doctor.py fix captions.srt -o captions.fixed.srt
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

TIMESTAMP_RE = re.compile(
    r"(\d{1,2}):(\d{2}):(\d{2})[,.](\d{1,3})\s*-->\s*"
    r"(\d{1,2}):(\d{2}):(\d{2})[,.](\d{1,3})"
)


@dataclass
class Cue:
    index: int
    start_ms: int
    end_ms: int
    text: str

    @property
    def duration_ms(self) -> int:
        return self.end_ms - self.start_ms

    @property
    def plain_text(self) -> str:
        return re.sub(r"<[^>]+>", "", self.text).replace("\n", "")

    @property
    def chars_per_second(self) -> float:
        if self.duration_ms <= 0:
            return float("inf")
        return len(self.plain_text) / (self.duration_ms / 1000)


@dataclass
class Issue:
    cue_index: int
    kind: str
    message: str

    def to_dict(self) -> dict:
        return {"cue": self.cue_index, "kind": self.kind, "message": self.message}


def _to_ms(h: str, m: str, s: str, ms: str) -> int:
    return ((int(h) * 60 + int(m)) * 60 + int(s)) * 1000 + int(ms.ljust(3, "0"))


def format_timestamp(ms: int) -> str:
    ms = max(0, ms)
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, milli = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{milli:03d}"


def parse_srt(content: str) -> list[Cue]:
    content = content.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    cues: list[Cue] = []
    for block in re.split(r"\n\s*\n", content.strip()):
        lines = [line for line in block.split("\n") if line.strip() != ""]
        if not lines:
            continue
        pos = 0
        index = len(cues) + 1
        if lines[0].strip().isdigit():
            index = int(lines[0].strip())
            pos = 1
        if pos >= len(lines):
            continue
        match = TIMESTAMP_RE.search(lines[pos])
        if not match:
            continue
        g = match.groups()
        start = _to_ms(g[0], g[1], g[2], g[3])
        end = _to_ms(g[4], g[5], g[6], g[7])
        text = "\n".join(lines[pos + 1 :]).strip()
        cues.append(Cue(index=index, start_ms=start, end_ms=end, text=text))
    return cues


def render_srt(cues: list[Cue]) -> str:
    blocks = []
    for i, cue in enumerate(cues, start=1):
        blocks.append(
            f"{i}\n{format_timestamp(cue.start_ms)} --> "
            f"{format_timestamp(cue.end_ms)}\n{cue.text}"
        )
    return "\n\n".join(blocks) + "\n"


@dataclass
class CheckConfig:
    max_cps: float = 20.0
    max_line_chars: int = 42
    min_duration_ms: int = 800
    max_duration_ms: int = 7000
    min_gap_ms: int = 80


def check_cues(cues: list[Cue], config: CheckConfig | None = None) -> list[Issue]:
    cfg = config or CheckConfig()
    issues: list[Issue] = []
    for i, cue in enumerate(cues):
        if cue.end_ms <= cue.start_ms:
            issues.append(Issue(cue.index, "bad-range",
                                f"end ({cue.end_ms}ms) is not after start ({cue.start_ms}ms)"))
        if not cue.plain_text.strip():
            issues.append(Issue(cue.index, "empty", "cue has no text"))
        if 0 < cue.duration_ms < cfg.min_duration_ms:
            issues.append(Issue(cue.index, "too-short",
                                f"duration {cue.duration_ms}ms < {cfg.min_duration_ms}ms, "
                                "viewers cannot read it"))
        if cue.duration_ms > cfg.max_duration_ms:
            issues.append(Issue(cue.index, "too-long",
                                f"duration {cue.duration_ms}ms > {cfg.max_duration_ms}ms, "
                                "consider splitting"))
        if cue.chars_per_second > cfg.max_cps and cue.plain_text.strip():
            issues.append(Issue(cue.index, "too-fast",
                                f"{cue.chars_per_second:.1f} chars/sec > {cfg.max_cps}, "
                                "reading speed too high"))
        for line in cue.text.split("\n"):
            if len(line) > cfg.max_line_chars:
                issues.append(Issue(cue.index, "line-too-long",
                                    f"line has {len(line)} chars > {cfg.max_line_chars}: "
                                    f"{line[:30]}..."))
        if i + 1 < len(cues):
            nxt = cues[i + 1]
            if nxt.start_ms < cue.start_ms:
                issues.append(Issue(cue.index, "out-of-order",
                                    "next cue starts before this one"))
            elif nxt.start_ms < cue.end_ms:
                issues.append(Issue(cue.index, "overlap",
                                    f"overlaps next cue by {cue.end_ms - nxt.start_ms}ms"))
            elif nxt.start_ms - cue.end_ms < cfg.min_gap_ms:
                issues.append(Issue(cue.index, "gap-too-small",
                                    f"gap to next cue is {nxt.start_ms - cue.end_ms}ms "
                                    f"< {cfg.min_gap_ms}ms, may flicker"))
    return issues


def fix_cues(cues: list[Cue], config: CheckConfig | None = None) -> list[Cue]:
    """Return a repaired copy: sorted, de-overlapped, renumbered.

    Repairs are conservative: text is never changed, cues are never
    dropped (except empty ones), and a cue is only shortened when the
    next cue genuinely starts inside it.
    """
    cfg = config or CheckConfig()
    fixed = [Cue(c.index, c.start_ms, c.end_ms, c.text)
             for c in cues if c.plain_text.strip()]
    fixed.sort(key=lambda c: (c.start_ms, c.end_ms))
    for i, cue in enumerate(fixed):
        if cue.end_ms <= cue.start_ms:
            cue.end_ms = cue.start_ms + cfg.min_duration_ms
        if i + 1 < len(fixed):
            nxt = fixed[i + 1]
            # Leave a small gap before the next cue.
            latest_end = nxt.start_ms - cfg.min_gap_ms
            if cue.end_ms > latest_end and latest_end > cue.start_ms:
                cue.end_ms = latest_end
            # Extend flash-by cues into the empty gap, if there is room.
            if cue.duration_ms < cfg.min_duration_ms:
                room = nxt.start_ms - cfg.min_gap_ms - cue.start_ms
                if room > cue.duration_ms:
                    cue.end_ms = cue.start_ms + min(cfg.min_duration_ms, room)
        elif cue.duration_ms < cfg.min_duration_ms:
            cue.end_ms = cue.start_ms + cfg.min_duration_ms
        cue.index = i + 1
    return fixed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="srt-doctor",
                                     description="Check and fix SRT subtitle files.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_check = sub.add_parser("check", help="report problems, change nothing")
    p_check.add_argument("file")
    p_check.add_argument("--max-cps", type=float, default=20.0,
                         help="max reading speed in chars/sec (default 20, "
                              "try 12 for Chinese)")
    p_check.add_argument("--max-line-chars", type=int, default=42)
    p_check.add_argument("--json", action="store_true")

    p_fix = sub.add_parser("fix", help="write a repaired SRT")
    p_fix.add_argument("file")
    p_fix.add_argument("-o", "--output", required=True)
    p_fix.add_argument("--max-cps", type=float, default=20.0)
    p_fix.add_argument("--max-line-chars", type=int, default=42)

    args = parser.parse_args(argv)
    content = Path(args.file).read_text(encoding="utf-8-sig")
    cues = parse_srt(content)
    if not cues:
        print(f"no cues found in {args.file}", file=sys.stderr)
        return 2
    cfg = CheckConfig(max_cps=args.max_cps, max_line_chars=args.max_line_chars)

    if args.command == "check":
        issues = check_cues(cues, cfg)
        if args.json:
            print(json.dumps({"file": args.file, "cues": len(cues),
                              "issues": [i.to_dict() for i in issues]},
                             ensure_ascii=False, indent=2))
        elif issues:
            for issue in issues:
                print(f"cue {issue.cue_index}: [{issue.kind}] {issue.message}")
            print(f"\n{len(cues)} cues, {len(issues)} issue(s)")
        else:
            print(f"{len(cues)} cues, no issues")
        return 1 if issues else 0

    fixed = fix_cues(cues, cfg)
    Path(args.output).write_text(render_srt(fixed), encoding="utf-8")
    remaining = check_cues(fixed, cfg)
    print(f"wrote {args.output}: {len(fixed)} cues, "
          f"{len(remaining)} issue(s) need a human (text/splitting)")
    for issue in remaining:
        print(f"cue {issue.cue_index}: [{issue.kind}] {issue.message}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
