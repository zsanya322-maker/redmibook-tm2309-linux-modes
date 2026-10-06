"""Exercise ownership, rollback, profile isolation and external changes; no real hardware."""
import copy
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('presets', Path(__file__).resolve().parents[1] / 'presets-helper.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class FakeHardware:
    def __init__(self):
        self.values = {'boost': 0, 'pl1': 100_000_000, 'pl2': 115_000_000}
        self.current_mode = 1
        self.on_ac = True
        self.events = []
        self.fail_write_once = None
        self.fail_base_once = None
        self.powercap_enabled = True

    def ac(self): return self.on_ac
    def mode(self): return self.current_mode
    def profile(self): return m.NORMAL[{1:'balanced',2:'quiet',3:'turbo',4:'fullspeed'}[self.current_mode]][0]
    def read(self, key): return self.values[key]
    def write(self, key, value):
        if self.fail_write_once == key:
            self.fail_write_once = None
            raise OSError('simulated failed write')
        self.events.append(('write', key, value))
        self.values[key] = value
    def check_powercap(self):
        if not self.powercap_enabled: raise RuntimeError('disabled')
    def set_profile(self, key):
        self.select_base({'power-saver':'quiet','balanced':'balanced','performance':'turbo'}[key])
    def select_base(self, key):
        if self.fail_base_once == key:
            self.fail_base_once = None
            raise RuntimeError('simulated profile failure')
        self.events.append(('base',key))
        self.current_mode = m.NORMAL[key][1]


class FakeStore:
    def __init__(self): self.data = None
    def load(self): return copy.deepcopy(self.data)
    def save(self, data): self.data = copy.deepcopy(data)


class PresetTests(unittest.TestCase):
    def setUp(self):
        self.hw, self.store = FakeHardware(), FakeStore()
        self.ctl = m.Controller(self.hw, self.store)

    def test_ultra_is_quiet_with_boost_disabled(self):
        self.ctl.select('ultra')
        self.assertEqual(self.hw.mode(), 2)
        self.assertEqual(self.hw.values, {'boost':1,'pl1':100_000_000,'pl2':115_000_000})
        self.assertTrue(self.ctl.poll())

    def test_cool_is_turbo_not_fullspeed(self):
        self.ctl.select('cool')
        self.assertEqual(self.hw.mode(), 3)
        self.assertEqual(self.hw.values, {'boost':0,'pl1':35_000_000,'pl2':40_000_000})
        self.assertNotIn(('base','fullspeed'), self.hw.events)
        self.assertTrue(self.ctl.poll())

    def test_limits_applied_before_turbo(self):
        self.ctl.select('cool')
        self.assertEqual(self.hw.events[:3], [('write','pl1',35_000_000),('write','pl2',40_000_000),('base','turbo')])

    def test_ultra_to_cool_restores_boost(self):
        self.ctl.select('ultra'); self.ctl.select('cool')
        self.assertEqual(self.hw.values['boost'],0)
        self.assertEqual(self.hw.mode(),3)
        self.assertEqual(self.store.data['preset'],'cool')

    def test_cool_to_ultra_restores_caps(self):
        self.ctl.select('cool'); self.ctl.select('ultra')
        self.assertEqual(self.hw.values,{'boost':1,'pl1':100_000_000,'pl2':115_000_000})
        self.assertEqual(self.hw.mode(),2)

    def test_all_ordinary_modes_restore_ultra(self):
        for key, (_, mode) in m.NORMAL.items():
            with self.subTest(key=key):
                self.setUp(); self.ctl.select('ultra'); self.ctl.select(key)
                self.assertEqual(self.hw.values['boost'],0)
                self.assertEqual(self.hw.mode(),mode)
                self.assertFalse(self.store.data['active'])

    def test_all_ordinary_modes_restore_cool(self):
        for key, (_, mode) in m.NORMAL.items():
            with self.subTest(key=key):
                self.setUp(); self.ctl.select('cool'); self.ctl.select(key)
                self.assertEqual(self.hw.values,{'boost':0,'pl1':100_000_000,'pl2':115_000_000})
                self.assertEqual(self.hw.mode(),mode)
                self.assertFalse(self.store.data['active'])

    def test_leave_turbo_before_restoring_high_caps(self):
        self.ctl.select('cool'); self.hw.events=[]; self.ctl.restore()
        self.assertEqual(self.hw.events[0],('base','balanced'))

    def test_external_profile_change_preserved(self):
        self.ctl.select('cool'); self.hw.current_mode=2; self.hw.events=[]
        self.assertFalse(self.ctl.poll())
        self.assertEqual(self.hw.mode(),2)
        self.assertFalse(any(x[0]=='base' for x in self.hw.events))
        self.assertEqual(self.hw.values['pl1'],100_000_000)

    def test_external_power_limit_not_overwritten(self):
        self.ctl.select('cool'); self.hw.values['pl1']=25_000_000
        self.assertFalse(self.ctl.poll())
        self.assertEqual(self.hw.values['pl1'],25_000_000)
        self.assertEqual(self.hw.values['pl2'],115_000_000)
        self.assertEqual(self.store.data['external_values_preserved'],['pl1'])

    def test_external_boost_policy_not_overwritten(self):
        self.ctl.select('ultra'); self.hw.values['boost']=0
        self.assertFalse(self.ctl.poll())
        self.assertEqual(self.hw.values['boost'],0)

    def test_battery_cancels_cool_and_selects_quiet(self):
        self.ctl.select('cool'); self.hw.on_ac=False
        self.assertFalse(self.ctl.poll())
        self.assertEqual(self.hw.mode(),2)
        self.assertEqual(self.hw.values['pl1'],100_000_000)

    def test_battery_keeps_ultra(self):
        self.ctl.select('ultra'); self.hw.on_ac=False
        self.assertTrue(self.ctl.poll())

    def test_reject_cool_on_battery_preserves_ultra(self):
        self.ctl.select('ultra'); self.hw.on_ac=False
        with self.assertRaises(RuntimeError): self.ctl.select('cool')
        self.assertEqual(self.store.data['preset'],'ultra')
        self.assertEqual(self.hw.values['boost'],1)

    def test_invalid_request_does_not_cancel_active_preset(self):
        self.ctl.select('cool')
        with self.assertRaises(RuntimeError): self.ctl.select('unknown')
        self.assertTrue(self.store.data['active'])
        self.assertEqual(self.hw.values['pl1'],35_000_000)

    def test_existing_lower_limits_are_not_raised(self):
        self.hw.values.update(pl1=20_000_000,pl2=30_000_000)
        self.ctl.select('cool')
        self.assertEqual(self.hw.values['pl1'],20_000_000)
        self.assertEqual(self.hw.values['pl2'],30_000_000)
        self.ctl.restore()
        self.assertEqual(self.hw.values['pl1'],20_000_000)

    def test_existing_disabled_boost_restored_disabled(self):
        self.hw.values['boost']=1
        self.ctl.select('ultra'); self.ctl.select('balanced')
        self.assertEqual(self.hw.values['boost'],1)

    def test_second_write_failure_rolls_back_first(self):
        self.hw.fail_write_once='pl2'
        with self.assertRaises(OSError): self.ctl.select('cool')
        self.assertEqual(self.hw.values,{'boost':0,'pl1':100_000_000,'pl2':115_000_000})
        self.assertEqual(self.hw.mode(),1)
        self.assertFalse(self.store.data['active'])

    def test_profile_failure_rolls_back_caps(self):
        self.hw.fail_base_once='turbo'
        with self.assertRaises(RuntimeError): self.ctl.select('cool')
        self.assertEqual(self.hw.values['pl1'],100_000_000)
        self.assertEqual(self.hw.values['pl2'],115_000_000)
        self.assertEqual(self.hw.mode(),1)

    def test_disabled_rapl_rejects_without_changes(self):
        self.hw.powercap_enabled=False
        with self.assertRaises(RuntimeError): self.ctl.select('cool')
        self.assertEqual(self.hw.events,[])

    def test_unfinished_transaction_restored(self):
        self.ctl.select('ultra'); self.store.data['phase']='applying'
        self.assertFalse(self.ctl.poll())
        self.assertEqual(self.hw.values['boost'],0)

    def test_inactive_watcher_exits(self):
        self.assertFalse(self.ctl.poll())
        self.ctl.select('cool'); self.ctl.restore()
        self.assertFalse(self.ctl.poll())


if __name__=='__main__': unittest.main()
