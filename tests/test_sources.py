# SPDX-License-Identifier: GPL-2.0-or-later
"""Source integrity and packaging contract checks; no device access."""
import ast
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class SourceTests(unittest.TestCase):
    def test_python_syntax(self):
        for name in ['mode-control.py', 'profile-control.py', 'fullspeed-helper.py', 'presets-helper.py']:
            ast.parse((ROOT / name).read_text(), filename=name)

    def test_upstream_provenance(self):
        provenance = json.loads((ROOT / 'evidence/source-provenance.json').read_text())
        digest = hashlib.sha256((ROOT / 'upstream/bitland-mifs-wmi.c').read_bytes()).hexdigest()
        self.assertTrue(provenance['linux_base']['saved_original_matches_v7_2'])
        self.assertEqual(digest, provenance['linux_base']['sha256'])

    def test_patch_reproduces_driver(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'bitland-mifs-wmi.c'
            path.write_bytes((ROOT / 'upstream/bitland-mifs-wmi.c').read_bytes())
            subprocess.run(['patch', '--batch', '-p1', '-i',
                            str(ROOT / 'patches/tm2309.patch')],
                           cwd=temp, check=True, capture_output=True)
            self.assertEqual(path.read_bytes(), (ROOT / 'bitland-mifs-wmi.c').read_bytes())

    def test_packaging_source_checksums(self):
        for recipe in ['PKGBUILD', 'PKGBUILD.thermald']:
            text = (ROOT / recipe).read_text()
            self.assertNotIn("'SKIP'", text)
            self.assertNotIn('sha256sums=()', text)
        result = subprocess.run(['bash', '-c',
            'source ./PKGBUILD; for i in "${!source[@]}"; do '
            'printf "%s %s\\n" "${sha256sums[$i]}" "${source[$i]}"; done'],
            cwd=ROOT, text=True, check=True, capture_output=True)
        for line in result.stdout.splitlines():
            digest, name = line.split(' ', 1)
            self.assertEqual(digest, hashlib.sha256((ROOT / name).read_bytes()).hexdigest())

    def test_packaged_privileged_helper_path(self):
        tree = ast.parse((ROOT / 'mode-control.py').read_text())
        strings = {node.value for node in ast.walk(tree)
                   if isinstance(node, ast.Constant) and isinstance(node.value, str)}
        self.assertIn('/usr/lib/redmibook-tm2309/fullspeed-helper.py', strings)
        self.assertNotIn('/usr/local/libexec/redmibook-fullspeed-helper.py', strings)

    def test_dkms_kernel_scope(self):
        text = (ROOT / 'dkms.conf').read_text()
        expression = re.search(r'BUILD_EXCLUSIVE_KERNEL="([^"]+)"', text).group(1)
        self.assertRegex('7.2.8-arch1-2', expression)
        self.assertRegex('7.3.4-arch1-1', expression)
        for kernel in ['6.18.55-1-lts', '7.4.0-arch1-1', '7.30.0-arch1-1']:
            self.assertIsNone(re.search(expression, kernel))


if __name__ == '__main__':
    unittest.main()
