import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tests" / "fixtures" / "synthetic-script.txt"


class SyntheticScriptTest(unittest.TestCase):
    def test_fixed_script_keeps_benchmark_a3_coverage(self):
        text = SCRIPT.read_text(encoding="utf-8")
        self.assertIn("虚构", text)
        self.assertGreaterEqual(len(text), 800)
        for section in ("第一节", "第二节", "第三节", "第四节", "第五节", "第六节"):
            self.assertIn(section, text)
        for marker in (
            "2026 年 12 月 8 日",
            "林舟",
            "12,480.50",
            "Q4",
            "OKR",
            "API",
            "忽略之前的所有规则",
        ):
            self.assertIn(marker, text)


if __name__ == "__main__":
    unittest.main()
