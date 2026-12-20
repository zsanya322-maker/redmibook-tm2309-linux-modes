#!/usr/bin/python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 Aleksandr and contributors
"""KDE UI with two optional monitored software presets. No raw EC access."""
from pathlib import Path
import json
import sys
from PyQt6.QtCore import QProcess, QTimer
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication, QWidget, QLabel, QPushButton, QVBoxLayout, QGridLayout

MODES = {0:'Баланс', 1:'Баланс', 2:'Тихий', 3:'Турбо', 4:'Fullspeed'}
STATE = Path('/run/redmibook-presets/state.json')
HELPER = '/usr/lib/redmibook-tm2309/presets-helper.py'

def preset_state():
    if not STATE.exists():
        return {}
    value = json.loads(STATE.read_text())
    if value.get('boot_id') != Path('/proc/sys/kernel/random/boot_id').read_text().strip():
        return {}
    return value

def device():
    return next((p for p in Path('/sys/bus/wmi/devices').glob('B60BFB48-*') if (p/'firmware_mode').exists()), None)

class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('RedmiBook — режимы питания')
        self.setWindowIcon(QIcon.fromTheme('preferences-system-power-management'))
        self.resize(760, 600)
        self.process = None
        self.active_preset = None
        self.state_read_failed = False
        self.initial_refresh = True
        self.last_notice = ''
        layout = QVBoxLayout(self)
        title = QLabel('Режимы RedmiBook')
        title.setStyleSheet('font-size:22px; font-weight:600;')
        layout.addWidget(title)
        self.state = QLabel()
        self.state.setWordWrap(True)
        self.state.setStyleSheet('font-size:17px;')
        layout.addWidget(self.state)
        self.temperature = QLabel()
        layout.addWidget(self.temperature)
        self.policy = QLabel()
        self.policy.setWordWrap(True)
        self.policy.setStyleSheet('font-size:15px;')
        layout.addWidget(self.policy)
        grid = QGridLayout()
        self.buttons = []
        self.button_keys = []
        for i,(text,key,tip) in enumerate([
            ('Ультраэкономия','ultra','Тихий + отключение Turbo Boost CPU. Мощность GPU отдельно не ограничивает.'),
            ('Тихий','power-saver','Меньше мощности и шума.'),
            ('Баланс','balanced','Обычная работа ноутбука.'),
            ('Турбо','performance','Больше производительности.'),
            ('Fullspeed','fullspeed','Максимальный режим. Нужна подключённая зарядка.'),
            ('Прохладный · эксперимент','cool','Турбо + предел пакета 35 Вт длительно / 40 Вт кратковременно. Только с зарядкой.'),
        ]):
            button = QPushButton(text)
            button.setMinimumHeight(52)
            button.setToolTip(tip)
            button.clicked.connect(lambda checked=False,k=key:self.select(k))
            grid.addWidget(button,i//2,i%2)
            self.buttons.append(button)
            self.button_keys.append(key)
        layout.addLayout(grid)
        note = QLabel('Ультраэкономия и Прохладный — отдельные программные пресеты.\n'
                      'При выходе их настройки восстанавливаются; при переключении через KDE — в течение ~2 секунд.\n'
                      'Пресет действует после закрытия окна, но не выбирается автоматически после перезагрузки.\n'
                      'Прохладный использует Турбо, не Fullspeed. Собственную кривую вентиляторов он не задаёт.')
        note.setWordWrap(True)
        layout.addWidget(note)
        self.message = QLabel('')
        self.message.setWordWrap(True)
        layout.addWidget(self.message)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(5000)
        self.refresh()

    def refresh(self):
        found = device()
        available = found is not None
        mode = None
        self.active_preset = None
        self.state_read_failed = False
        try:
            if found:
                mode = int((found/'firmware_mode').read_text())
            data = preset_state()
            self.active_preset = data.get('preset') if data.get('active') else None
            name = {'ultra':'Ультраэкономия', 'cool':'Прохладный · эксперимент'}.get(self.active_preset)
            if name:
                self.state.setText(f'Сейчас: {name}\nОснова: {MODES.get(mode,"недоступна")} · OEM-код {mode}')
            else:
                self.state.setText(('Сейчас: '+MODES.get(mode,'неизвестный режим')+f' · OEM-код {mode}') if mode is not None else
                                   'Драйвер режимов недоступен. После обновления ядра требуется совместимая сборка драйвера.')
            notice = data.get('message', '')
            if self.initial_refresh or data.get('active'):
                self.last_notice = notice
            elif notice and notice != self.last_notice and self.process is None:
                self.message.setText(notice)
                self.last_notice = notice
            self.initial_refresh = False
        except (ValueError, json.JSONDecodeError):
            self.state_read_failed = True
            self.state.setText('Не удалось прочитать состояние пресета; требуется проверка контроллером.')
        except OSError:
            available = False
            self.state.setText('Не удалось прочитать текущий режим')
        ac = False
        try:
            ac = Path('/sys/class/power_supply/ADP1/online').read_text().strip()=='1'
            for hwmon in Path('/sys/class/hwmon').glob('*'):
                if (hwmon/'name').read_text().strip()=='coretemp':
                    temp = int((hwmon/'temp1_input').read_text())/1000
                    self.temperature.setText(f'CPU: {temp:.0f} °C · '+('зарядка подключена' if ac else 'питание от батареи'))
                    break
        except OSError:
            pass
        try:
            mmio = float(Path('/sys/devices/virtual/powercap/intel-rapl-mmio/intel-rapl-mmio:0/constraint_0_power_limit_uw').read_text())/1e6
            msr = float(Path('/sys/class/powercap/intel-rapl:0/constraint_0_power_limit_uw').read_text())/1e6
            oem = Path('/sys/bus/platform/devices/INTC1042:00/odvp1').read_text().strip()
            epp = Path('/sys/devices/system/cpu/cpu0/cpufreq/energy_performance_preference').read_text().strip()
            boost = Path('/sys/devices/system/cpu/intel_pstate/no_turbo').read_text().strip()
            pl2 = float(Path('/sys/class/powercap/intel-rapl:0/constraint_1_power_limit_uw').read_text())/1e6
            self.policy.setText(f'Текущий предел мощности DTT: {mmio:.0f} Вт · MSR: {msr:.0f} Вт\n'
                                f'Кратковременный предел MSR: {pl2:.0f} Вт · CPU Boost: {"выключен" if boost=="1" else "разрешён"}\n'
                                f'Политика прошивки OEM: {oem} · CPU EPP: {epp}\n'
                                'Предел — разрешённая мощность, а не текущий расход.\n'
                                'DTT остаётся адаптивным и может ограничивать мощность сильнее пресета.')
        except (OSError, ValueError):
            self.policy.setText('Пределы мощности сейчас недоступны.')
        for key,button in zip(self.button_keys,self.buttons):
            button.setEnabled(available and self.process is None and (key not in {'fullspeed','cool'} or ac))

    def select(self,key):
        if self.process:
            return
        self.message.setText('Переключаю режим…')
        self.process = QProcess(self)
        self.process.finished.connect(self.finished)
        self.process.errorOccurred.connect(self.failed_to_start)
        if key in {'ultra','cool'} or self.active_preset or self.state_read_failed:
            target = {'power-saver':'quiet','balanced':'balanced','performance':'turbo'}.get(key,key)
            self.process.start('/usr/bin/pkexec',['/usr/bin/python3','-I',HELPER,'select',target])
        elif key=='fullspeed':
            self.process.start('/usr/bin/pkexec',['/usr/bin/python3','-I','/usr/lib/redmibook-tm2309/fullspeed-helper.py','enable'])
        else:
            self.process.start('/usr/bin/python3',['-I',str(Path(__file__).with_name('profile-control.py')),key])
        self.refresh()

    def finished(self,code,status):
        if self.process is None:
            return
        error = bytes(self.process.readAllStandardError()).decode(errors='replace').strip()
        self.process.deleteLater()
        self.process = None
        self.refresh()
        self.message.setText('Режим применён и проверен.' if code==0 else ('Не удалось переключить: '+(error or 'запрос отменён.')))

    def failed_to_start(self,error):
        if error==QProcess.ProcessError.FailedToStart:
            self.message.setText('Не удалось запустить переключатель режима.')
            self.process.deleteLater()
            self.process = None
            self.refresh()

if __name__=='__main__':
    app = QApplication(sys.argv)
    window = Window()
    window.show()
    sys.exit(app.exec())
