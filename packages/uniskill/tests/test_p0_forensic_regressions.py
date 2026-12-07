"""Forensic source guards for confirmed P0 defects.

These are intentionally marked expected-failure until the corresponding P0
implementation phase removes each known defect. Once a guard passes, remove
its expectedFailure decorator so it becomes a normal regression test.
"""
import ast
import unittest
from pathlib import Path

SOURCE = Path(__file__).parents[1] / "src" / "uniskill"


class KnownP0DefectGuards(unittest.TestCase):
    @unittest.expectedFailure
    def test_cli_parity_must_not_read_nonexistent_drift_key(self):
        source = (SOURCE / "cli.py").read_text(encoding="utf-8")
        self.assertNotIn('parity.get("drift", [])', source)

    @unittest.expectedFailure
    def test_linter_vehicle_tuple_order_must_match_provider(self):
        source = (SOURCE / "linter.py").read_text(encoding="utf-8")
        self.assertNotIn("for line_no, line_text, term in metas:", source)

    @unittest.expectedFailure
    def test_elevation_must_not_force_perfect_score(self):
        source = (SOURCE / "elevate.py").read_text(encoding="utf-8")
        self.assertNotIn("max(final_score, 100.0)", source)

    @unittest.expectedFailure
    def test_runner_must_not_spawn_host_process_directly(self):
        tree = ast.parse((SOURCE / "runner.py").read_text(encoding="utf-8"))
        calls = [
            node for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "subprocess"
            and node.func.attr == "run"
        ]
        self.assertEqual(calls, [])

    @unittest.expectedFailure
    def test_sync_must_not_delete_published_target_before_staging(self):
        source = (SOURCE / "sync.py").read_text(encoding="utf-8")
        self.assertNotIn("shutil.rmtree(target_dir)", source)

    @unittest.expectedFailure
    def test_economizer_must_not_present_chars_divided_by_four_as_tokens(self):
        source = (SOURCE / "economizer.py").read_text(encoding="utf-8")
        self.assertNotIn("original_chars // 4", source)
        self.assertNotIn("economized_chars // 4", source)


if __name__ == "__main__":
    unittest.main()
