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
    def test_go_standard_library(self):
        # net/http and mime/multipart (GO-2026-7037, 7039, 7049, 7051, 7052).
        mod = (ROOT / "go.mod").read_text()
        releases = re.findall(r"^go (\S+)$", mod, re.MULTILINE)
        self.assertEqual(len(releases), 1)
        self.assertGreaterEqual(version(releases[0]), version("1.26.12"))

    def test_go_network_modules(self):
        # Test the module versions used by Go and require distribution checksums.
        mod = (ROOT / "go.mod").read_text()
        sums = (ROOT / "go.sum").read_text().splitlines()
        for name, minimum in {"net": "0.64.0", "crypto": "0.60.0", "sys": "0.50.0",
                              "text": "0.44.0", "sync": "0.25.0"}.items():
            with self.subTest(module=name):
                package = "golang.org/x/" + name
                releases = re.findall(rf"^\s*{re.escape(package)} v(\S+)", mod, re.MULTILINE)
                self.assertEqual(len(releases), 1)
                self.assertGreaterEqual(version(releases[0]), version(minimum))
                for suffix in ("", "/go.mod"):
                    prefix = f"{package} v{releases[0]}{suffix} h1:"
                    self.assertEqual(sum(line.startswith(prefix) for line in sums), 1)

    def test_go_build_images(self):
        paths = ["deploy/minio", "tools/fake-oauth", "tools/fake-gmail",
                 "services/connector-hub", "services/control-plane", "services/gateway",
                 "services/index-writer", "services/ingest", "services/query"]
        for path in paths:
            with self.subTest(builder=path):
                recipe = (ROOT / path / "Dockerfile").read_text()
                tags = re.findall(
                    r"^FROM (?:--platform=\S+ )?golang:(\d+\.\d+\.\d+)"
                    r"(?:-alpine)?@sha256:[0-9a-f]{64}\s", recipe, re.MULTILINE)
                self.assertEqual(len(tags), 1)
                self.assertGreaterEqual(version(tags[0]), version("1.26.12"))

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

    def test_local_inference_encoder(self):
        local = pins("services/local-inference/requirements.txt", "sentence-transformers")
        self.assertEqual(len(local), 1)
        self.assertGreaterEqual(version(local[0]), (5, 6, 0))
        self.assertEqual(local, pins("services/reranker/requirements.txt", "sentence-transformers"))


if __name__ == "__main__":
    unittest.main()
