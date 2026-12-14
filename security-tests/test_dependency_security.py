"""Check dependency floors without installing packages or importing the application."""
from pathlib import Path
import json
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]


def version(value):
    match = re.fullmatch(r"[~^]?(\d+(?:\.\d+)*)(?:\.Final|\.RELEASE)?", value)
    if not match:
        raise ValueError(f"Expected a numeric release, got {value!r}")
    return tuple(map(int, match[1].split(".")))


def locked(path, package):
    entries = json.loads((ROOT / path).read_text(encoding="utf-8"))["packages"]
    entry = entries["node_modules/" + package]
    if not entry.get("integrity", "").startswith("sha512-"):
        raise ValueError(f"Missing integrity for {package}")
    return [entry["version"]]


def pins(path, package):
    text = (ROOT / path).read_text(encoding="utf-8")
    pattern = rf"^\s*{re.escape(package)}\s*==\s*([^\s#;]+)"
    return re.findall(pattern, text, re.MULTILINE | re.IGNORECASE)


class DependencySecurity(unittest.TestCase):
    def test_cross_spawn(self):
        values = locked("web/package-lock.json", "cross-spawn")
        self.assertTrue(values, "Missing cross-spawn")
        for value in values:
            self.assertGreaterEqual(version(value), version("7.1.2"))

    def test_ws(self):
        values = locked("web/package-lock.json", "ws")
        self.assertTrue(values, "Missing ws")
        for value in values:
            self.assertGreaterEqual(version(value), version("8.23.1"))

    def test_sentence_transformers(self):
        values = pins("services/reranker/requirements.txt", "sentence-transformers")
        self.assertTrue(values, "Missing sentence-transformers")
        for value in values:
            self.assertGreaterEqual(version(value), version("5.6.0"))

    def test_vite(self):
        values = locked("web/package-lock.json", "vite")
        self.assertTrue(values, "Missing vite")
        for value in values:
            self.assertGreaterEqual(version(value), version("8.3.4"))

    def test_vitest(self):
        values = locked("web/package-lock.json", "vitest")
        self.assertTrue(values, "Missing vitest")
        for value in values:
            self.assertGreaterEqual(version(value), version("4.1.11"))

    def test_vitest_mocker(self):
        values = locked("web/package-lock.json", "@vitest/mocker")
        self.assertTrue(values, "Missing @vitest/mocker")
        for value in values:
            self.assertGreaterEqual(version(value), version("4.1.11"))

    def test_source_map_js(self):
        values = locked("web/package-lock.json", "source-map-js")
        self.assertTrue(values, "Missing source-map-js")
        for value in values:
            self.assertGreaterEqual(version(value), version("1.2.2"))

    def test_pillow(self):
        values = pins("services/enrich/requirements.txt", "pillow")
        self.assertTrue(values, "Missing pillow")
        for value in values:
            self.assertGreaterEqual(version(value), version("13.0.0"))


if __name__ == "__main__":
    unittest.main()
