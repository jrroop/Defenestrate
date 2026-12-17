import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import defenestrate as d

ROOT = Path(__file__).resolve().parent.parent


class TestExamples(unittest.TestCase):
    def test_incompatible_skill_is_blocked_with_batched_stops(self):
        findings, tools, n = d.scan(ROOT / "examples/incompatible-skill", "5.1")
        name, code = d.verdict(findings)
        self.assertEqual((name, code), ("BLOCKED", 4))
        stops = {f.rule for f in findings if f.fix == "stop"}
        self.assertEqual(stops, {"sudo", "ln-s"})
        rules = {f.rule for f in findings}
        for expected in ("shebang", "sh-script-invoke", "heredoc", "mcp-npx",
                         "mcp-python3", "chain-ops", "curl-alias", "export",
                         "touch", "which", "macos-clipboard", "pkg-mgr"):
            self.assertIn(expected, rules)
        self.assertIn("jq", tools)

    def test_clean_workflow_is_compatible(self):
        findings, _, _ = d.scan(ROOT / "examples/clean-workflow", "5.1")
        self.assertEqual(findings, [])
        self.assertEqual(d.verdict(findings), ("COMPATIBLE", 0))

    def test_chain_ops_only_flagged_for_51(self):
        f51, _, _ = d.scan(ROOT / "examples/incompatible-skill", "5.1")
        f7, _, _ = d.scan(ROOT / "examples/incompatible-skill", "7")
        self.assertIn("chain-ops", {f.rule for f in f51})
        self.assertNotIn("chain-ops", {f.rule for f in f7})

    def test_secret_values_redacted_in_excerpts(self):
        findings, _, _ = d.scan(ROOT / "examples/incompatible-skill", "5.1")
        for f in findings:
            self.assertNotIn("changeme", f.excerpt)
        export = [f for f in findings if f.rule == "export"][0]
        self.assertIn("<redacted>", export.excerpt)

    def test_shims_generated_only_for_shim_findings(self):
        findings, _, _ = d.scan(ROOT / "examples/incompatible-skill", "5.1")
        shims = d.render_shims(findings)
        for fn in ("function touch", "function which", "function export",
                   "function python3", "function pbcopy"):
            self.assertIn(fn, shims)
        self.assertNotIn("function rm", shims)

    def test_graphify_openspec_optional_and_context_reported(self):
        # Optional tools are detected with install hints, never blocking,
        # and a project carrying graphify-out/ + openspec/ gets both
        # context lines in its plan.
        self.assertIn("graphify", d.OPTIONAL_TOOLS)
        self.assertIn("openspec", d.OPTIONAL_TOOLS)
        findings, tools, n = d.scan(ROOT, "5.1")
        self.assertTrue({"graphify", "openspec"} <= set(tools))
        plan = d.render_plan(str(ROOT), "5.1", findings, tools, n, "BLOCKED")
        self.assertIn("graphify-out/graph.json", plan)
        self.assertIn("openspec/specs/", plan)
        self.assertIn("(optional)", plan)

    def test_no_duplicate_rule_per_file(self):
        findings, _, _ = d.scan(ROOT / "examples/incompatible-skill", "5.1")
        keys = [(f.rule, f.file) for f in findings]
        self.assertEqual(len(keys), len(set(keys)))


if __name__ == "__main__":
    unittest.main()
