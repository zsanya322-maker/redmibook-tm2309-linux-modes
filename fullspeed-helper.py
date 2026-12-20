#!/usr/bin/python3 -I
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 Aleksandr and contributors
"""Enable only the verified TM2309 Fullspeed mode through the patched driver."""
from pathlib import Path
import json
import os
import subprocess
import sys

def profile(value):
    subprocess.run(['/usr/bin/powerprofilesctl', 'set', value], check=True, timeout=15)

def main():
    if os.geteuid() != 0 or sys.argv[1:] != ['enable']:
        raise RuntimeError('Недопустимый запрос.')
    expected = {'sys_vendor':'XIAOMI', 'board_name':'TM2309',
                'bios_version':'RMAMT6B0P0B0B'}
    if any((Path('/sys/class/dmi/id')/name).read_text().strip() != value
           for name,value in expected.items()):
        raise RuntimeError('Поддерживается только XIAOMI TM2309 с BIOS RMAMT6B0P0B0B.')
    if not os.uname().release.startswith(('7.2.', '7.3.')):
        raise RuntimeError('Эта версия проверена только для ядер 7.2.x и 7.3.x.')
    if Path('/sys/module/bitland_mifs_wmi/version').read_text().strip() != '0.1.1-tm2309':
        raise RuntimeError('Исправленный драйвер не загружен.')
    if Path('/sys/class/power_supply/ADP1/online').read_text().strip() != '1':
        raise RuntimeError('Для Fullspeed подключите зарядку.')
    devices = [p for p in Path('/sys/bus/wmi/devices').glob('B60BFB48-*') if (p/'firmware_mode').exists()]
    if len(devices) != 1:
        raise RuntimeError('Интерфейс режимов недоступен.')
    device = devices[0]
    previous = subprocess.check_output(['/usr/bin/powerprofilesctl','get'], text=True, timeout=15).strip()
    if previous not in ['power-saver','balanced','performance']:
        raise RuntimeError('Не удалось определить прежний профиль.')
    try:
        profile('performance')
        (device/'full_speed').write_text('1\n')
        if (device/'firmware_mode').read_text().strip() != '4':
            raise RuntimeError('Ноутбук не подтвердил включение Fullspeed.')
        print(json.dumps({'mode':4,'verified':True}))
    except Exception:
        try:
            (device/'full_speed').write_text('0\n')
        finally:
            profile(previous)
        raise

if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
