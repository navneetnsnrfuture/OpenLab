import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tools.iac_plan_review import PlanError, review, inspect_plan

CANARY = "synthetic-private-token-do-not-output"


def change(i, actions, mode="managed", kind="aws_instance"):
    return {"address": f"module.{CANARY}.{kind}.element[{i}]", "mode": mode, "type": kind,
            "name": CANARY, "provider_name": CANARY, "change": {
                "actions": actions, "before": {"password": CANARY}, "after": {"id": CANARY},
                "before_sensitive": {"password": True}, "after_sensitive": {"id": True},
                "replace_paths": [[CANARY]],
            }}


def plan(**updates):
    return {"format_version": "1.0", "terraform_version": "1.12.13",
            "configuration": {"sensitive": CANARY}, "planned_values": {"secret": CANARY},
            "variables": {"private": {"value": CANARY}}, "output_changes": {"private": CANARY},
            "applyable": True, "complete": False, "errored": False,
            "resource_changes": [], **updates}


def encoded(obj):
    return json.dumps(obj).encode("utf-8")


class PlanReviewTests(unittest.TestCase):
    def test_counts_ordered_replacements_and_drift(self):
        actions = [["create"], ["update"], ["read"], ["no-op"], ["delete"],
                   ["delete", "create"], ["create", "delete"]]
        rows = [change(i, a, "data" if i == 2 else "managed") for i, a in enumerate(actions)]
        rows[0]["change"]["importing"] = {"id": CANARY}
        rows[3]["previous_address"] = CANARY
        result = review(encoded(plan(resource_changes=rows, resource_drift=[change(0, ["update"])],
                                     deferred_changes=[{"secret": CANARY}])))
        data = result["planned_resource_changes"]
        self.assertEqual(data["entries"], 7)
        self.assertEqual(set(data["action_counts"].values()), {1})
        self.assertEqual(data["entries_with_delete_in_action"], 3)
        self.assertEqual(data["entries_with_create_in_action"], 3)
        self.assertEqual(data["moved_markers"], 1)
        self.assertEqual(data["import_markers"], 1)
        self.assertEqual(result["reported_resource_drift"]["action_counts"]["update"], 1)
        self.assertEqual(result["reported_flags"], {"applyable": True, "complete": False, "errored": False})
        self.assertEqual(result["additional_unreviewed_structure_counts"]["deferred_changes"], 1)
        self.assertEqual(result["status"], "manual_review_required")
        self.assertNotIn(CANARY, json.dumps(result))

    def test_private_type_redaction_and_missing_arrays(self):
        obj = plan(resource_changes=[change(1, ["no-op"], kind=CANARY)])
        result = review(encoded(obj))
        self.assertIsNone(result["reported_resource_drift"])
        self.assertIn("other_type", json.dumps(result))
        self.assertNotIn(CANARY, json.dumps(result))
        for key in ("resource_changes", "applyable", "complete", "errored"):
            del obj[key]
        result = review(encoded(obj))
        self.assertIsNone(result["planned_resource_changes"])
        self.assertEqual(result["reported_flags"], {"applyable": None, "complete": None, "errored": None})

    def test_deposed_distinct_duplicate_addresses_rejected(self):
        same = change(1, ["no-op"])
        with self.assertRaises(PlanError):
            review(encoded(plan(resource_changes=[same, same])))
        another = {**same, "deposed": CANARY, "change": {"actions": ["delete"]}}
        result = review(encoded(plan(resource_changes=[same, another])))
        self.assertEqual(result["planned_resource_changes"]["entries"], 2)
        self.assertNotIn(CANARY, json.dumps(result))

    def test_unsupported_actions_modes_format_flags_and_state(self):
        invalid = [plan(resource_changes=[change(0, seq)]) for seq in (
            [], ["create", "create"], ["forget"], ["create", "delete", "update"],
            [[CANARY]], [CANARY], "create")]
        invalid += [plan(resource_changes=[change(0, ["create"], mode="ephemeral")]),
                    plan(resource_changes=[change(0, ["update"], mode="data")]),
                    plan(format_version="2.0"), plan(applyable=1),
                    plan(resource_changes=None), plan(deferred_changes={}), {"format_version": "1.0", "values": {}}]
        for obj in invalid:
            with self.assertRaises(PlanError):
                review(encoded(obj))

    def test_bounds_and_json_duplicates(self):
        for raw in (b"x" * (4*1024*1024+1), b"\xff", b'{"format_version":"1.0","format_version":"1.1"}',
                    b"["*2000+b"]"*2000, b'{"value":NaN}'):
            with self.assertRaises(PlanError):
                review(raw)
        obj = plan(resource_changes=[{"address": "a"}] * 5001)
        with self.assertRaises(PlanError):
            review(encoded(obj))

    @unittest.skipUnless(os.name == "posix", "POSIX guard required")
    def test_file_cli_and_redacted_error(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            src = root / "plan.json"
            src.write_bytes(encoded(plan(resource_changes=[change(0, ["create"])])))
            src.chmod(0o600)
            self.assertEqual(inspect_plan(src)["planned_resource_changes"]["action_counts"]["create"], 1)
            link = root / "link"
            link.symlink_to(src)
            with self.assertRaises(PlanError):
                inspect_plan(link)
            link.unlink()
            os.link(src, link)
            with self.assertRaises(PlanError):
                inspect_plan(src)
            link.unlink()
            src.chmod(0o644)
            with self.assertRaises(PlanError):
                inspect_plan(src)
            src.chmod(0o600)
            os.mkfifo(link)
            with self.assertRaises(PlanError):
                inspect_plan(link)
            link.unlink()
            sub = root / "sub"
            sub.mkdir()
            moved = sub / src.name
            src.rename(moved)
            link.symlink_to(sub, target_is_directory=True)
            with self.assertRaises(PlanError):
                inspect_plan(link / moved.name)
            with self.assertRaises(PlanError):
                inspect_plan(sub / ".." / "sub" / moved.name)
            cmd = [sys.executable, str(Path(__file__).resolve().parents[1] / "iac_plan_review.py"),
                   "--file", str(moved), "--confirm-local-plan-only"]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn(CANARY, result.stdout + result.stderr)
            moved.write_bytes(CANARY.encode())
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, "")
            self.assertNotIn(CANARY, result.stderr)
            self.assertNotIn(str(moved), result.stderr)

    @unittest.skipUnless(os.environ.get("OPENLAB_SYNTHETIC_TOFU_PLAN"), "opt-in isolated CI fixture only")
    def test_actual_isolated_opentofu_plan(self):
        # Path is fixture exported in dedicated workflow; no tofu invocation here.
        path = Path(os.environ["OPENLAB_SYNTHETIC_TOFU_PLAN"])
        raw = path.read_bytes()
        self.assertIn(b"fixture-secret-not-real", raw)
        result = inspect_plan(path)
        self.assertEqual(result["planned_resource_changes"]["action_counts"]["create"], 1)
        self.assertEqual(result["planned_resource_changes"]["entries"], 1)
        self.assertIn("terraform_data", json.dumps(result))
        self.assertNotIn("fixture-secret-not-real", json.dumps(result))
        self.assertEqual(result["status"], "manual_review_required")


if __name__ == "__main__":
    unittest.main()
