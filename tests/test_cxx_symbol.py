import json
import subprocess
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent / "cxx-symbol"
SOURCES = {
    "a.h": "int target_fn(int);\n",
    "a.cpp": '#include "a.h"\nint target_fn(int x) { return x + 1; }\n',
    "b.cpp": '#include "a.h"\nint b_user() { return target_fn(2); }\n',
    "c.cpp": '#include "a.h"\nint c_user() { return target_fn(3) + target_fn(4); }\n',
}


class CxxSymbolTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        for name, text in SOURCES.items():
            (self.root / name).write_text(text)
        commands = [{"directory": str(self.root), "file": f"{self.root}/{name}",
                     "command": f"/usr/bin/clang++ -std=c++20 -c {self.root}/{name}"}
                    for name in SOURCES if name.endswith(".cpp")]
        (self.root / "compile_commands.json").write_text(json.dumps(commands))

    def run_tool(self, *args):
        return subprocess.run([TOOL, *args], cwd=self.root, capture_output=True, text=True, timeout=120)

    def test_lists_references_in_files_that_are_not_open(self):
        result = self.run_tool("refs", "b.cpp:2:23")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(sorted(result.stdout.splitlines()), [
            "a.cpp:2:5:int target_fn(int x) { return x + 1; }",
            "a.h:1:5:int target_fn(int);",
            "b.cpp:2:23:int b_user() { return target_fn(2); }",
            "c.cpp:2:23:int c_user() { return target_fn(3) + target_fn(4); }",
            "c.cpp:2:38:int c_user() { return target_fn(3) + target_fn(4); }",
        ])

    def test_renames_symbol_in_each_file(self):
        result = self.run_tool("rename", "b.cpp:2:23", "renamed")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual({name: (self.root / name).read_text() for name in SOURCES},
                         {name: text.replace("target_fn", "renamed") for name, text in SOURCES.items()})
        self.assertEqual(sorted(result.stdout.splitlines()), ["a.cpp: 1", "a.h: 1", "b.cpp: 1", "c.cpp: 2"])

    def test_fails_without_compile_commands(self):
        (self.root / "compile_commands.json").unlink()
        result = self.run_tool("refs", "b.cpp:2:23")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("compile_commands.json", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_fails_when_position_is_not_a_symbol(self):
        result = self.run_tool("rename", "b.cpp:2:1", "renamed")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual((self.root / "b.cpp").read_text(), SOURCES["b.cpp"])


if __name__ == "__main__":
    unittest.main()
