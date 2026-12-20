#!/usr/bin/python3 -I
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 Aleksandr and contributors
"""Apply a normal profile and verify the specific TM2309 firmware mode."""
from pathlib import Path
import os, subprocess, sys

def main():
    expected={'power-saver':2,'balanced':1,'performance':3}
    if len(sys.argv)!=2 or sys.argv[1] not in expected:
        raise RuntimeError('Недопустимый профиль.')
    machine={'sys_vendor':'XIAOMI','board_name':'TM2309',
             'bios_version':'RMAMT6B0P0B0B'}
    if any((Path('/sys/class/dmi/id')/name).read_text().strip()!=value
           for name,value in machine.items()):
        raise RuntimeError('Поддерживается только XIAOMI TM2309 с BIOS RMAMT6B0P0B0B.')
    if not os.uname().release.startswith(('7.2.', '7.3.')):
        raise RuntimeError('Эта версия проверена только для ядер 7.2.x и 7.3.x.')
    if Path('/sys/module/bitland_mifs_wmi/version').read_text().strip()!='0.1.1-tm2309':
        raise RuntimeError('Исправленный драйвер не загружен.')
    key=sys.argv[1]
    dev=next((p for p in Path('/sys/bus/wmi/devices').glob('B60BFB48-*') if (p/'firmware_mode').exists()),None)
    if dev is None:
        raise RuntimeError('Исправленный интерфейс режимов недоступен.')
    current=subprocess.check_output(['/usr/bin/powerprofilesctl','get'],text=True,timeout=15).strip()
    mode=int((dev/'firmware_mode').read_text())
    def set_profile(name):
        subprocess.run(['/usr/bin/powerprofilesctl','set',name],check=True,timeout=15)
    # PPD does not call its backend when the logical profile is unchanged.
    # Fullspeed (4) and Turbo (3) both map to logical "performance".
    # Legacy mode 0 and standard Xiaomi Balance (1) both map to "balanced".
    if current==key and mode!=expected[key]:
        set_profile('power-saver' if key=='balanced' else 'balanced')
    set_profile(key)
    actual=int((dev/'firmware_mode').read_text())
    if actual!=expected[key]:
        raise RuntimeError(f'Ноутбук подтвердил режим {actual}, ожидался {expected[key]}.')
    print(f'Подтвержден режим {actual}.')

if __name__=='__main__':
    try: main()
    except Exception as error:
        print(str(error),file=sys.stderr)
        raise SystemExit(1)
