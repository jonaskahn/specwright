"""What `stack.detect` reads from the build files of a JavaScript or TypeScript app."""

import json
import tempfile
import unittest
from pathlib import Path

from kitlib import stack


class DetectNode(unittest.TestCase):
    def detect(self, deps, node="", pin=""):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pkg = {"dependencies": deps, "engines": {"node": node}} if node else {}
            (root / "package.json").write_text(json.dumps(pkg or {"dependencies": deps}))
            if pin:
                (root / ".nvmrc").write_text(pin + "\n")
            return stack.detect(root)

    def test_typescript_takes_the_version_of_its_own_package(self):
        found = self.detect({"next": "^15.2.0", "typescript": "~5.9.3"}, node=">=22")["frontend"]
        self.assertEqual((found["language"], found["version"]), ("typescript", "5.9"))
        self.assertEqual(found["framework_version"], "15.2")
        self.assertEqual(found["notes"], "node 22")

    def test_the_node_pin_never_becomes_the_typescript_version(self):
        found = self.detect({"react": "19.0.0", "typescript": "latest"}, pin="v22.11.0")
        self.assertNotIn("version", found["frontend"])
        self.assertEqual(found["frontend"]["notes"], "node 22.11")

    def test_javascript_keeps_the_node_version(self):
        self.assertEqual(self.detect({"vue": "3.5.0"}, node="22")["frontend"]["version"], "22")
        self.assertEqual(self.detect({"vue": "3.5.0"}, pin="20")["frontend"]["version"], "20")

    def test_a_typescript_backend_reads_the_same_way(self):
        found = self.detect({"@nestjs/core": "11.0.1", "typescript": "5.8.2"}, node="24")
        self.assertEqual(found["backend"]["framework"], "nestjs")
        self.assertEqual(found["backend"]["version"], "5.8")
        self.assertEqual(found["backend"]["notes"], "node 24")


if __name__ == "__main__":
    unittest.main()
