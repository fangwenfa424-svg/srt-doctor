import unittest

from srt_doctor import Cue, check_cues, fix_cues, parse_srt, render_srt

SAMPLE = """1
00:00:00,000 --> 00:00:02,000
第一句字幕

2
00:00:01,500 --> 00:00:02,000
和上一句重叠了

3
00:00:03,000 --> 00:00:03,300
闪一下就没了根本看不清

4
00:00:04,000 --> 00:00:06,000
最后一句
"""


class ParseTest(unittest.TestCase):
    def test_parse(self):
        cues = parse_srt(SAMPLE)
        self.assertEqual(len(cues), 4)
        self.assertEqual(cues[0].start_ms, 0)
        self.assertEqual(cues[0].end_ms, 2000)
        self.assertEqual(cues[3].text, "最后一句")

    def test_roundtrip(self):
        cues = parse_srt(SAMPLE)
        self.assertEqual(parse_srt(render_srt(cues))[1].start_ms, 1500)


class CheckTest(unittest.TestCase):
    def test_finds_overlap_and_flash(self):
        kinds = {i.kind for i in check_cues(parse_srt(SAMPLE))}
        self.assertIn("overlap", kinds)
        self.assertIn("too-short", kinds)

    def test_clean_file_has_no_issues(self):
        cues = [Cue(1, 0, 2000, "你好"), Cue(2, 2200, 4200, "世界")]
        self.assertEqual(check_cues(cues), [])


class FixTest(unittest.TestCase):
    def test_fix_removes_overlap(self):
        fixed = fix_cues(parse_srt(SAMPLE))
        for a, b in zip(fixed, fixed[1:]):
            self.assertLess(a.end_ms, b.start_ms)

    def test_fix_renumbers_and_keeps_text(self):
        fixed = fix_cues(parse_srt(SAMPLE))
        self.assertEqual([c.index for c in fixed], [1, 2, 3, 4])
        self.assertEqual(fixed[0].text, "第一句字幕")

    def test_fix_drops_empty_cues(self):
        fixed = fix_cues([Cue(1, 0, 1000, ""), Cue(2, 1200, 3200, "有字")])
        self.assertEqual(len(fixed), 1)


if __name__ == "__main__":
    unittest.main()
