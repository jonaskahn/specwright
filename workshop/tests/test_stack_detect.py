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

    def test_every_framework_and_library_keeps_its_own_version(self):
        found = self.detect(
            {
                "next": "15.2.0",
                "react": "19.0.0",
                "tailwindcss": "^4.1.0",
                "@prisma/client": "6.2.1",
                "prisma": "6.2.1",
                "@tanstack/react-query": "5.60.0",
                "zod": "3.24.0",
            }
        )["frontend"]
        self.assertEqual((found["framework"], found["framework_version"]), ("next", "15.2"))
        self.assertEqual(
            found["with"], ["tailwind 4.1", "tanstack-query 5.60", "prisma 6.2", "zod 3.24"]
        )

    def test_react_router_is_a_framework_only_with_its_own_tool(self):
        found = self.detect({"react": "19.2.0", "react-router": "7.1.0"})["frontend"]
        self.assertEqual(found["framework"], "react")
        deps = {"react": "19.2.0", "react-router": "7.1.0", "@react-router/dev": "7.1.0"}
        found = self.detect(deps)["frontend"]
        self.assertEqual((found["framework"], found["framework_version"]), ("react-router", "7.1"))
        self.assertNotIn("with", found)

    def test_a_mobile_app_with_react_is_one_app(self):
        deps = {"react": "19.2.0", "react-native": "0.83.0", "typescript": "~5.9.2"}
        found = self.detect(deps)
        self.assertEqual(set(found) & {"frontend", "mobile"}, {"mobile"})
        self.assertEqual(found["mobile"]["framework"], "react-native")
        self.assertEqual(found["mobile"]["language"], "typescript")
        found = self.detect({**deps, "expo": "~55.0.0", "expo-router": "~55.0.0", "zod": "4.1.0"})
        self.assertEqual(found["mobile"]["framework"], "expo")
        self.assertEqual(found["mobile"]["framework_version"], "55.0")
        self.assertEqual(found["mobile"]["with"], ["zod 4.1"])

    def test_a_second_user_interface_framework_is_not_lost(self):
        found = self.detect({"next": "15.2.0", "vue": "3.5.0"})["frontend"]
        self.assertEqual((found["framework"], found["with"]), ("next", ["vue 3.5"]))

    def test_a_library_for_data_belongs_to_the_backend_when_there_is_one(self):
        found = self.detect({"react": "19", "express": "5.0", "prisma": "6", "tailwindcss": "4"})
        self.assertEqual(found["frontend"]["with"], ["tailwind 4"])
        self.assertEqual(found["backend"]["with"], ["prisma 6"])


class DetectOthers(unittest.TestCase):
    def detect(self, name, text):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / name).write_text(text)
            return stack.detect(Path(tmp))

    def test_python_reads_the_framework_version_and_the_libraries(self):
        text = (
            "[project]\nrequires-python = '>=3.13'\n"
            "dependencies = [\n  'fastapi>=0.115',\n  'sqlalchemy~=2.0.36',\n  'celery'\n]\n"
        )
        found = self.detect("pyproject.toml", text)["backend"]
        self.assertEqual((found["framework"], found["framework_version"]), ("fastapi", "0.115"))
        self.assertEqual(found["with"], ["sqlalchemy 2.0", "celery"])

    def test_go_and_dart_libraries(self):
        go = self.detect("go.mod", "module x\n\ngo 1.25\n\nrequire gorm.io/gorm v1.25.12\n")
        self.assertEqual(go["backend"]["with"], ["gorm 1.25"])
        dart = self.detect(
            "pubspec.yaml", "dependencies:\n  flutter:\n    sdk: flutter\n  flutter_bloc: ^9.1.0\n"
        )
        self.assertEqual(dart["mobile"]["with"], ["bloc 9.1"])


class Profile(unittest.TestCase):
    def test_the_other_libraries_can_be_set_by_hand_and_are_shown(self):
        data = stack.empty()
        stack.set_value(data, "frontend.framework", "next", None)
        stack.set_value(data, "frontend.with", "tailwind 4, prisma 6", None)
        self.assertEqual(data["layers"]["frontend"]["with"], ["tailwind 4", "prisma 6"])
        self.assertIn("with tailwind 4, prisma 6", stack.layer_line(data, "frontend"))


if __name__ == "__main__":
    unittest.main()
