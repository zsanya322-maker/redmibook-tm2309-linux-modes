# SPDX-License-Identifier: GPL-2.0-or-later
"""Hardware-free helper checks; never call real PPD, pkexec or sysfs."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch, Mock

ROOT = Path(__file__).resolve().parents[1]


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ControlTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.dev = self.root / 'sys/bus/wmi/devices/B60BFB48-test'
        self.dev.mkdir(parents=True)
        self.values = {
            '/sys/class/dmi/id/sys_vendor': 'XIAOMI',
            '/sys/class/dmi/id/board_name': 'TM2309',
            '/sys/class/dmi/id/bios_version': 'RMAMT6B0P0B0B',
            '/sys/module/bitland_mifs_wmi/version': '0.1.1-tm2309',
            '/sys/class/power_supply/ADP1/online': '1',
        }
        for path, text in self.values.items():
            self.put(path, text)
        (self.dev / 'firmware_mode').write_text('4\n')
        (self.dev / 'full_speed').write_text('0\n')
        self.helper = load('fullspeed_test', 'fullspeed-helper.py')
        self.normal = load('normal_test', 'profile-control.py')
        self.kernel = '7.2.8-arch1-2'

    def put(self, path, text):
        target = self.root / path.lstrip('/')
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text + '\n')

    def invoke(self, module, argument, current='performance', run_hook=None, uid=0):
        fake_run = Mock(side_effect=run_hook)
        fake_check = Mock(return_value=current + '\n')
        fake_os = SimpleNamespace(geteuid=lambda: uid,
                                  uname=lambda: SimpleNamespace(release=self.kernel))
        def fake_path(path):
            return self.root / str(path).lstrip('/')
        with patch.object(module, 'Path', side_effect=fake_path), \
             patch.object(module, 'os', fake_os), \
             patch.object(module.sys, 'argv', ['helper', argument]), \
             patch.object(module.subprocess, 'run', fake_run), \
             patch.object(module.subprocess, 'check_output', fake_check):
            try:
                module.main()
            finally:
                self.calls = fake_run.call_args_list

    def assert_rejected_without_commands(self, module, argument):
        with self.assertRaises((RuntimeError, FileNotFoundError)):
            self.invoke(module, argument)
        self.assertEqual(self.calls, [])
        self.assertEqual((self.dev / 'full_speed').read_text(), '0\n')

    def test_fullspeed_requires_root(self):
        with self.assertRaises(RuntimeError):
            self.invoke(self.helper, 'enable', uid=1000)
        self.assertEqual(self.calls, [])

    def test_fullspeed_rejects_unknown_argument(self):
        self.assert_rejected_without_commands(self.helper, 'disable')

    def test_wrong_model_rejected(self):
        self.put('/sys/class/dmi/id/board_name', 'TM2307')
        for mod, arg in [(self.helper, 'enable'), (self.normal, 'balanced')]:
            self.assert_rejected_without_commands(mod, arg)

    def test_wrong_vendor_rejected(self):
        self.put('/sys/class/dmi/id/sys_vendor', 'Other')
        for mod, arg in [(self.helper, 'enable'), (self.normal, 'balanced')]:
            self.assert_rejected_without_commands(mod, arg)

    def test_wrong_bios_rejected(self):
        self.put('/sys/class/dmi/id/bios_version', 'NEW-BIOS')
        for mod, arg in [(self.helper, 'enable'), (self.normal, 'balanced')]:
            self.assert_rejected_without_commands(mod, arg)

    def test_wrong_driver_rejected(self):
        self.put('/sys/module/bitland_mifs_wmi/version', 'other')
        for mod, arg in [(self.helper, 'enable'), (self.normal, 'balanced')]:
            self.assert_rejected_without_commands(mod, arg)

    def test_unsupported_kernel_rejected(self):
        for kernel in ['6.18.55-1-lts', '7.4.0-arch1-1', '7.30.0-arch1-1']:
            self.kernel = kernel
            for mod, arg in [(self.helper, 'enable'), (self.normal, 'balanced')]:
                self.assert_rejected_without_commands(mod, arg)

    def test_fullspeed_accepts_supported_kernel_series(self):
        for kernel in ['7.2.15-arch1-1', '7.3.4-arch1-1']:
            with self.subTest(kernel=kernel):
                self.kernel = kernel
                self.invoke(self.helper, 'enable')
                self.assertEqual((self.dev / 'full_speed').read_text(), '1\n')

    def test_normal_profile_accepts_linux_7_3(self):
        self.kernel = '7.3.4-arch1-1'
        self.invoke(self.normal, 'balanced', run_hook=self.profile_hook)
        self.assertEqual((self.dev / 'firmware_mode').read_text(), '1\n')

    def test_preset_guard_rejects_unknown_kernel_without_writes(self):
        module = load('preset_guard_test', 'presets-helper.py')
        for kernel in ['6.18.63-2-lts', '7.4.0-arch1-1', '7.30.0-arch1-1']:
            with self.subTest(kernel=kernel), \
                 patch.object(module, 'Path', side_effect=lambda p: self.root / str(p).lstrip('/')), \
                 patch.object(module.os, 'uname', return_value=SimpleNamespace(release=kernel)):
                with self.assertRaises(RuntimeError):
                    module.Hardware().guard()
        self.assertFalse((self.root / 'run').exists())

    def test_preset_guard_accepts_linux_7_3(self):
        module = load('preset_guard_valid_test', 'presets-helper.py')
        with patch.object(module, 'Path', side_effect=lambda p: self.root / str(p).lstrip('/')), \
             patch.object(module.os, 'uname', return_value=SimpleNamespace(release='7.3.4-arch1-1')):
            module.Hardware().guard()

    def test_fullspeed_rejects_battery(self):
        self.put('/sys/class/power_supply/ADP1/online', '0')
        self.assert_rejected_without_commands(self.helper, 'enable')

    def test_missing_interface_rejected(self):
        (self.dev / 'firmware_mode').unlink()
        self.assert_rejected_without_commands(self.helper, 'enable')

    def test_fullspeed_valid_request(self):
        self.invoke(self.helper, 'enable')
        self.assertEqual((self.dev / 'full_speed').read_text(), '1\n')
        self.assertEqual([c.args[0] for c in self.calls],
                         [['/usr/bin/powerprofilesctl', 'set', 'performance']])

    def test_fullspeed_failed_readback_restores_previous_profile(self):
        (self.dev / 'firmware_mode').write_text('3\n')
        with self.assertRaises(RuntimeError):
            self.invoke(self.helper, 'enable', current='balanced')
        self.assertEqual((self.dev / 'full_speed').read_text(), '0\n')
        self.assertEqual([c.args[0][-1] for c in self.calls],
                         ['performance', 'balanced'])

    def profile_hook(self, command, **kwargs):
        modes = {'power-saver': 2, 'balanced': 1, 'performance': 3}
        (self.dev / 'firmware_mode').write_text(str(modes[command[-1]]) + '\n')

    def test_fullspeed_to_turbo_handles_ppd_noop(self):
        self.invoke(self.normal, 'performance', run_hook=self.profile_hook)
        self.assertEqual([c.args[0][-1] for c in self.calls],
                         ['balanced', 'performance'])
        self.assertEqual((self.dev / 'firmware_mode').read_text(), '3\n')

    def test_legacy_balanced_normalized(self):
        (self.dev / 'firmware_mode').write_text('0\n')
        self.invoke(self.normal, 'balanced', current='balanced', run_hook=self.profile_hook)
        self.assertEqual([c.args[0][-1] for c in self.calls],
                         ['power-saver', 'balanced'])

    def test_already_correct_profile_has_no_extra_toggle(self):
        (self.dev / 'firmware_mode').write_text('1\n')
        self.invoke(self.normal, 'balanced', current='balanced', run_hook=self.profile_hook)
        self.assertEqual([c.args[0][-1] for c in self.calls], ['balanced'])

    def test_normal_mode_must_be_confirmed(self):
        with self.assertRaises(RuntimeError):
            self.invoke(self.normal, 'balanced')

    def test_unknown_normal_profile_rejected(self):
        self.assert_rejected_without_commands(self.normal, 'fullspeed')


if __name__ == '__main__':
    unittest.main()
