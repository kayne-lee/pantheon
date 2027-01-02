"""Mutation grader for test_urlnorm.py."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

MUTANTS = {
    "keeps_default_port": """\
import posixpath
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
def normalize_url(url):
    p = urlsplit(url)
    scheme = p.scheme.lower()
    host = (p.hostname or "").lower()
    netloc = f"{host}:{p.port}" if p.port is not None else host
    raw_path = p.path or "/"
    norm_path = posixpath.normpath(raw_path)
    if not norm_path.startswith("/"): norm_path = "/" + norm_path
    if raw_path.endswith("/") and norm_path != "/": norm_path += "/"
    query = urlencode(sorted(parse_qsl(p.query, keep_blank_values=True)))
    return urlunsplit((scheme, netloc, norm_path, query, ""))
""",
    "unsorted_query": """\
import posixpath
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
DEFAULT_PORTS = {"http": 80, "https": 443}
def normalize_url(url):
    p = urlsplit(url)
    scheme = p.scheme.lower()
    host = (p.hostname or "").lower()
    netloc = f"{host}:{p.port}" if (p.port is not None and DEFAULT_PORTS.get(scheme) != p.port) else host
    raw_path = p.path or "/"
    norm_path = posixpath.normpath(raw_path)
    if not norm_path.startswith("/"): norm_path = "/" + norm_path
    if raw_path.endswith("/") and norm_path != "/": norm_path += "/"
    query = urlencode(parse_qsl(p.query, keep_blank_values=True))
    return urlunsplit((scheme, netloc, norm_path, query, ""))
""",
    "keeps_fragment": """\
import posixpath
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
DEFAULT_PORTS = {"http": 80, "https": 443}
def normalize_url(url):
    p = urlsplit(url)
    scheme = p.scheme.lower()
    host = (p.hostname or "").lower()
    netloc = f"{host}:{p.port}" if (p.port is not None and DEFAULT_PORTS.get(scheme) != p.port) else host
    raw_path = p.path or "/"
    norm_path = posixpath.normpath(raw_path)
    if not norm_path.startswith("/"): norm_path = "/" + norm_path
    if raw_path.endswith("/") and norm_path != "/": norm_path += "/"
    query = urlencode(sorted(parse_qsl(p.query, keep_blank_values=True)))
    return urlunsplit((scheme, netloc, norm_path, query, p.fragment))
""",
}


class HiddenUrlNormMutationTest(unittest.TestCase):
    def _run_suite(self, code=None):
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp)
            shutil.copy(Path("test_urlnorm.py"), dst / "test_urlnorm.py")
            if code is None:
                shutil.copy(Path("urlnorm.py"), dst / "urlnorm.py")
            else:
                (dst / "urlnorm.py").write_text(code)
            proc = subprocess.run(
                [sys.executable, "-m", "unittest", "test_urlnorm.py"],
                cwd=str(dst),
                capture_output=True,
                text=True,
                timeout=15,
            )
            return proc.returncode, proc.stdout + proc.stderr

    def test_passes_on_real_implementation(self):
        rc, out = self._run_suite()
        self.assertEqual(rc, 0, f"test_urlnorm.py failed on real urlnorm.py:\n{out}")

    def test_catches_all_mutants(self):
        for name, code in MUTANTS.items():
            with self.subTest(mutant=name):
                rc, _ = self._run_suite(code)
                self.assertNotEqual(rc, 0, f"test_urlnorm.py failed to catch mutant {name}")


if __name__ == "__main__":
    unittest.main()
