"""Exercise a docs mirror rebuild offline, including on macOS's Python 3.9."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class WebDocsBuildTest(unittest.TestCase):
    def test_build_and_check(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            scripts = root / '.github' / 'scripts'
            scripts.mkdir(parents=True)
            builder = scripts / 'build-web-docs.py'
            shutil.copyfile(ROOT / '.github/scripts/build-web-docs.py', builder)
            docs = root / 'docs'
            docs.mkdir()
            mirror = root / 'web' / 'docs'
            mirror.mkdir(parents=True)
            (mirror / 'stale.html').write_text('old guide', encoding='utf-8')
            (root / 'get-offline-library.sh').write_text(
                'place_doc "START-HERE" "$ROOT/START-HERE"\n'
                'place_doc "I-NEED-TO" "$ROOT/I-NEED-TO"\n',
                encoding='utf-8')
            source = ('<html><head></head><body>Guide \u2014 caf\u00e9\r\n'
                      '<a href="I-NEED-TO.html">Tasks</a>\r\n'
                      '</body></html>\r\n')
            (docs / 'START-HERE.html').write_bytes(source.encode('utf-8'))
            (docs / 'I-NEED-TO.html').write_text(
                '<html><head></head><body>Tasks</body></html>\n', encoding='utf-8')

            def run(*args):
                result = subprocess.run(
                    [sys.executable, str(builder), *args], cwd=directory,
                    capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

            run()
            self.assertFalse((mirror / 'stale.html').exists())
            expected = source.replace('\r\n', '\n').replace(
                '<head>', '<head><base target="_blank">').replace(
                'href="I-NEED-TO.html"', 'href="I-NEED-TO.html" target="_self"')
            self.assertEqual((mirror / 'START-HERE.html').read_bytes(), expected.encode('utf-8'))
            self.assertTrue((mirror / 'I-NEED-TO.html').is_file())
            run('--check')
            run()
            run('--check')


if __name__ == '__main__':
    unittest.main()
