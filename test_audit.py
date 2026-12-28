import tempfile
import unittest
from pathlib import Path
from scripts.audit import audit, read

root = Path(__file__).resolve().parent / "examples"


def sample(name):
    return audit([root / (name.split("-")[0] + ".csv"), root / (name + ".xlsx"),
                  root / (name + ".csv")], "record")


class AuditTests(unittest.TestCase):
    def test_controls(self):
        for name in ("accounts-text", "events-literal"):
            for stage in sample(name):
                self.assertFalse(stage["changes"])
                self.assertFalse(stage["collisions"])

    def test_ids(self):
        first, last = sample("accounts-typed")
        self.assertEqual(len(first["changes"]), 5)
        self.assertEqual([r["column"] for r in first["collisions"]], ["account", "postcode"])
        self.assertEqual(first["collisions"][0]["value"], "1234567890123456800")
        self.assertFalse(last["changes"])

    def test_time(self):
        first, last = sample("events-auto")
        self.assertEqual([len(stage["changes"]) for stage in (first, last)], [2, 2])
        self.assertEqual(first["collisions"][0]["column"], "time")
        self.assertFalse(last["collisions"])

    def test_null(self):
        first, last = sample("events-typed")
        self.assertEqual(len(first["changes"]), 3)
        self.assertEqual(first["collisions"][0]["column"], "status")
        self.assertEqual(len(last["changes"]), 2)

    def test_structure(self):
        with tempfile.TemporaryDirectory() as folder:
            a, b = [Path(folder) / f for f in ("a.csv", "b.csv")]
            a.write_text("id,x,y\na,1,A\nb,2,B\nc,3,C\n")
            b.write_text("z,id,x\nN,b,2\nN,a,1\nN,d,0\n")
            row = audit([a, b], "id")[0]
            self.assertEqual(row["changes"], [])
            self.assertEqual(row["added_rows"], ["d"])
            self.assertEqual(row["removed_rows"], ["c"])
            self.assertEqual(row["added_columns"], ["z"])
            self.assertEqual(row["removed_columns"], ["y"])

    def test_invalid(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "broken.csv"
            for body in ("id,x\na,1\na,2", "id,id\na,a", "id,x\n,2", "id,x\na"):
                path.write_text(body)
                with self.assertRaises(ValueError):
                    read(path, "id")

    def test_recovery(self):
        original = root / "accounts.csv"
        stages = audit([original, root / "accounts-typed.xlsx", original], "record")
        self.assertEqual([len(s["changes"]) for s in stages], [5, 5])
