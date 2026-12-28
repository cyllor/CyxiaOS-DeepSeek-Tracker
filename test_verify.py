"""Small negative fixtures. No application code, packages or network required."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import verify


class BaselineTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def inventory(self, names):
        records = [{"path": name} for name in names]
        data = json.dumps(records, sort_keys=True, separators=(",", ":")).encode()
        return {"entries": len(records), "inventory": records,
                "inventory_sha256": hashlib.sha256(data).hexdigest()}

    def test_case_folded_copy_cannot_replace_complete_inventory(self):
        full = self.inventory(["E/Eterm", "e/eterm"])
        pin = {key: full[key] for key in ("entries", "inventory_sha256")}
        path = self.root / "inventory.json"
        path.write_text(json.dumps(full))
        verify.check_inventory(path, pin)
        path.write_text(json.dumps(self.inventory(["E/Eterm"])))
        with self.assertRaisesRegex(ValueError, "inventory entries"):
            verify.check_inventory(path, pin)

    def test_unchanged_summary_does_not_hide_modified_inventory(self):
        report = self.inventory(["one"])
        pin = {"inventory_sha256": report["inventory_sha256"]}
        report["inventory"][0]["path"] = "other"
        path = self.root / "inventory.json"
        path.write_text(json.dumps(report))
        with self.assertRaisesRegex(ValueError, "inventory body"):
            verify.check_inventory(path, pin)

    def test_change_to_watched_file_requires_review(self):
        (self.root / "patch").write_bytes(b"new")
        with self.assertRaisesRegex(ValueError, "patch"):
            verify.check_sources(self.root, {"files_sha256": {"patch": hashlib.sha256(b"old").hexdigest()}})
