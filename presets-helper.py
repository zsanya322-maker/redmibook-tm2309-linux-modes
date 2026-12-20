#!/usr/bin/python3 -I
# SPDX-License-Identifier: GPL-2.0-or-later
"""Scoped TM2309 software presets. No raw EC access or thermal-policy bypass."""
import contextlib
import fcntl
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import time

RUNTIME = Path('/run/redmibook-presets')
UNIT = 'redmibook-presets.service'
NORMAL = {'quiet': ('power-saver', 2), 'balanced': ('balanced', 1),
          'turbo': ('performance', 3), 'fullspeed': ('performance', 4)}
PRESETS = {'ultra': {'base': 'quiet', 'mode': 2},
           'cool': {'base': 'turbo', 'mode': 3}}


class Hardware:
    def __init__(self):
        self.device = None

    def guard(self, full=True):
        for name, value in {'sys_vendor': 'XIAOMI', 'board_name': 'TM2309',
                            'bios_version': 'RMAMT6B0P0B0B'}.items():
            if (Path('/sys/class/dmi/id')/name).read_text().strip() != value:
                raise RuntimeError('Поддерживается только TM2309 с проверенным BIOS RMAMT6B0P0B0B.')
        if full:
            if not os.uname().release.startswith(('7.2.', '7.3.')):
                raise RuntimeError('Эта версия проверена только с ядрами 7.2.x и 7.3.x.')
            if Path('/sys/module/bitland_mifs_wmi/version').read_text().strip() != '0.1.1-tm2309':
                raise RuntimeError('Нужен проверенный драйвер TM2309.')
            self.find_device()

    def find_device(self):
        matches = [p for p in Path('/sys/bus/wmi/devices').glob('B60BFB48-*')
                   if (p/'firmware_mode').exists()]
        if len(matches) != 1:
            raise RuntimeError('Интерфейс OEM-режимов недоступен.')
        self.device = matches[0]
        return self.device

    def mode(self):
        return int((self.find_device()/'firmware_mode').read_text())

    def ac(self):
        return Path('/sys/class/power_supply/ADP1/online').read_text().strip() == '1'

    def profile(self):
        value = subprocess.check_output(['/usr/bin/powerprofilesctl', 'get'],
                                        text=True, timeout=15).strip()
        if value not in {'power-saver', 'balanced', 'performance'}:
            raise RuntimeError('Не удалось определить профиль KDE/PPD.')
        return value

    def set_profile(self, key):
        subprocess.run(['/usr/bin/powerprofilesctl', 'set', key], check=True, timeout=15)

    def select_base(self, key):
        profile, mode = NORMAL[key]
        if key == 'fullspeed' and not self.ac():
                raise RuntimeError('Для Fullspeed подключите зарядку.')
        current = self.profile()
        if current == profile and self.mode() != mode and key != 'fullspeed':
            self.set_profile('power-saver' if key == 'balanced' else 'balanced')
        self.set_profile(profile)
        if key == 'fullspeed':
            (self.find_device()/'full_speed').write_text('1\n')
        if self.mode() != mode:
            raise RuntimeError(f'Прошивка не подтвердила OEM-код {mode}.')

    def path(self, key):
        return Path({'boost': '/sys/devices/system/cpu/intel_pstate/no_turbo',
                     'pl1': '/sys/class/powercap/intel-rapl:0/constraint_0_power_limit_uw',
                     'pl2': '/sys/class/powercap/intel-rapl:0/constraint_1_power_limit_uw'}[key])

    def read(self, key):
        return int(self.path(key).read_text())

    def write(self, key, value):
        self.path(key).write_text(str(value)+'\n')
        if self.read(key) != value:
            raise RuntimeError(f'Настройка {key} не прошла проверку чтением.')

    def check_powercap(self):
        root = Path('/sys/class/powercap/intel-rapl:0')
        if (root/'enabled').read_text().strip() != '1':
            raise RuntimeError('RAPL выключен; Прохладный не будет его принудительно включать.')
        for index, expected in [(0, 'long_term'), (1, 'short_term')]:
            if (root/f'constraint_{index}_name').read_text().strip() != expected:
                raise RuntimeError('Неожиданное назначение ограничений RAPL.')
        if min(self.read('pl1'), self.read('pl2')) <= 0:
            raise RuntimeError('Исходные ограничения RAPL не подтверждены.')


class Store:
    def load(self):
        path = RUNTIME/'state.json'
        if not path.exists():
            return None
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
            raise RuntimeError('Небезопасный файл состояния.')
        data = json.loads(path.read_text())
        if data.get('boot_id') != Path('/proc/sys/kernel/random/boot_id').read_text().strip():
            raise RuntimeError('Состояние относится к другой загрузке.')
        return data

    def save(self, data):
        data['boot_id'] = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
        temp = RUNTIME/'state.new'
        fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o644)
        with os.fdopen(fd, 'w') as stream:
            json.dump(data, stream, ensure_ascii=False, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, RUNTIME/'state.json')


class Controller:
    def __init__(self, hardware, store):
        self.hw = hardware
        self.store = store

    def restore(self, reason='Ограничения программного пресета сняты.'):
        state = self.store.load()
        if not state or not state.get('active'):
            return
        # First leave aggressive OEM mode, then lift our limits. Respect an
        # external profile switch rather than replacing the user's new choice.
        if state['preset'] == 'cool':
            try:
                mode = self.hw.mode()
            except (OSError, ValueError, RuntimeError):
                mode = None
            if mode is None or mode == state['expected_mode']:
                self.hw.select_base('balanced' if self.hw.ac() else 'quiet')
        changed = []
        untouched = []
        for key, target in state['targets'].items():
            original = state['previous'][key]
            if target == original:
                continue
            # Never undo a value subsequently changed by thermald/another tool.
            if self.hw.read(key) == target:
                self.hw.write(key, original)
                changed.append(key)
            else:
                untouched.append(key)
        self.store.save({'active': False, 'preset': None, 'message': reason,
                         'restored': changed, 'external_values_preserved': untouched})

    def select(self, key):
        if key not in {*NORMAL, *PRESETS}:
            raise RuntimeError('Недопустимый пресет.')
        if key in {'cool', 'fullspeed'} and not self.hw.ac():
            raise RuntimeError('Для этого режима подключите зарядку.')
        if key == 'cool':
            self.hw.check_powercap()
        self.restore()
        if key in NORMAL:
            self.hw.select_base(key)
            return {'preset': None, 'mode': self.hw.mode(), 'verified': True}
        if key not in PRESETS:
            raise RuntimeError('Недопустимый пресет.')
        if key == 'cool' and not self.hw.ac():
            raise RuntimeError('Прохладный доступен только с зарядкой.')
        old_mode = self.hw.mode()
        old_profile = self.hw.profile()
        targets = {'boost': 1}
        if key == 'cool':
            self.hw.check_powercap()
            # An already lower limit is respected. MMIO/DTT and protection
            # settings are never changed by this controller.
            targets = {'pl1': min(35_000_000, self.hw.read('pl1')),
                       'pl2': min(40_000_000, self.hw.read('pl2'))}
            targets['pl1'] = min(targets['pl1'], targets['pl2'])
        state = {'active': True, 'phase': 'applying', 'preset': key,
                 'expected_mode': PRESETS[key]['mode'],
                 'previous': {k: self.hw.read(k) for k in targets},
                 'targets': targets, 'message': '', 'activated_at': time.time()}
        self.store.save(state)
        try:
            # Lower limits BEFORE enabling the aggressive OEM profile.
            for name, value in targets.items():
                if self.hw.read(name) != value:
                    self.hw.write(name, value)
            self.hw.select_base(PRESETS[key]['base'])
            if not all(self.hw.read(k) == v for k,v in targets.items()):
                raise RuntimeError('Другой компонент изменил ограничения при переключении.')
            if key == 'cool' and not self.hw.ac():
                raise RuntimeError('Зарядка отключена во время переключения.')
            state['phase'] = 'active'
            self.store.save(state)
            return {'preset': key, 'mode': self.hw.mode(), 'verified': True, 'targets': targets}
        except Exception:
            self.restore('Не удалось применить пресет; выполнен откат.')
            old_key = {2: 'quiet', 1: 'balanced', 3: 'turbo', 4: 'fullspeed'}.get(old_mode)
            if old_key == 'fullspeed' and not self.hw.ac():
                old_key = 'quiet'
            if old_key:
                self.hw.select_base(old_key)
            else:
                self.hw.set_profile(old_profile)
            raise

    def poll(self):
        state = self.store.load()
        if not state or not state.get('active'):
            return False
        if state.get('phase') != 'active':
            self.restore('Незавершённое переключение отменено.')
            return False
        reason = None
        if state['preset'] == 'cool' and not self.hw.ac():
            reason = 'Зарядка отключена: Прохладный отменён, выбран Тихий.'
        elif self.hw.mode() != state['expected_mode']:
            reason = 'Профиль изменён вне программы; ограничения пресета сняты.'
        elif any(self.hw.read(k) != v for k,v in state['targets'].items()):
            reason = 'Настройки изменены другим компонентом; пресет отменён без принудительной перезаписи.'
        if reason:
            self.restore(reason)
            return False
        return True


def prepare_runtime():
    RUNTIME.mkdir(mode=0o755, exist_ok=True)
    info = RUNTIME.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
        raise RuntimeError('Небезопасный каталог состояния.')


@contextlib.contextmanager
def locked():
    fd = os.open(RUNTIME/'lock', os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'r+') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        yield


def main():
    args = sys.argv[1:]
    valid = args in [['watch'], ['restore'], ['status']] or (
        len(args) == 2 and args[0] == 'select' and args[1] in {*NORMAL, *PRESETS})
    if not valid or os.geteuid() != 0:
        raise RuntimeError('Недопустимый запрос контроллеру.')
    hw, store = Hardware(), Store()
    hw.guard(full=args[0] == 'select')
    prepare_runtime()
    ctl = Controller(hw, store)
    if args[0] == 'status':
        with locked():
            print(json.dumps(store.load(), ensure_ascii=False))
        return
    if args[0] == 'watch':
        while True:
            with locked():
                if not ctl.poll():
                    return
            time.sleep(2)
    elif args[0] == 'restore':
        with locked():
            ctl.restore('Контроль пресета остановлен; ограничения сняты.')
    else:
        # Reject requests BEFORE stopping an already active preset.
        if args[1] in {'cool', 'fullspeed'} and not hw.ac():
            raise RuntimeError('Для этого режима подключите зарядку.')
        if args[1] == 'cool':
            hw.check_powercap()
        # Do not hold our lock while ExecStop restores the previous preset.
        subprocess.run(['/usr/bin/systemctl', 'stop', UNIT], check=True, timeout=25)
        with locked():
            result = ctl.select(args[1])
        if args[1] in PRESETS:
            try:
                subprocess.run(['/usr/bin/systemctl', 'start', UNIT], check=True, timeout=20)
                subprocess.run(['/usr/bin/systemctl', 'is-active', '--quiet', UNIT], check=True, timeout=10)
            except Exception:
                with locked():
                    ctl.restore('Не запущен контроль пресета; ограничения сняты.')
                raise
        print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
