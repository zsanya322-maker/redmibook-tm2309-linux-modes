#!/usr/bin/python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 Aleksandr and contributors
"""Small on-demand KDE-compatible UI. No background service or raw EC access."""
from pathlib import Path
import sys
from PyQt6.QtCore import QProcess, QTimer
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication, QWidget, QLabel, QPushButton, QVBoxLayout, QGridLayout

MODES = {0:'Баланс', 1:'Баланс', 2:'Тихий', 3:'Турбо', 4:'Fullspeed'}

def device():
    return next((p for p in Path('/sys/bus/wmi/devices').glob('B60BFB48-*') if (p/'firmware_mode').exists()), None)

class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('RedmiBook — режимы питания')
        self.setWindowIcon(QIcon.fromTheme('preferences-system-power-management'))
        self.resize(690, 480)
        self.process = None
        layout = QVBoxLayout(self)
        title = QLabel('Режимы RedmiBook')
        title.setStyleSheet('font-size:22px; font-weight:600;')
        layout.addWidget(title)
        self.state = QLabel()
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
        for i,(text,key,tip) in enumerate([
            ('Тихий','power-saver','Меньше мощности и шума.'),
            ('Баланс','balanced','Обычная работа ноутбука.'),
            ('Турбо','performance','Больше производительности.'),
            ('Fullspeed','fullspeed','Максимальный режим. Нужна подключённая зарядка.'),
        ]):
            button = QPushButton(text)
            button.setMinimumHeight(52)
            button.setToolTip(tip)
            button.clicked.connect(lambda checked=False,k=key:self.select(k))
            grid.addWidget(button,i//2,i%2)
            self.buttons.append(button)
        layout.addLayout(grid)
        note = QLabel('Fullspeed повышает мощность и меняет охлаждение.\nОн не задаёт фиксированные 100% оборотов вентиляторов.')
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
        try:
            if found:
                mode = int((found/'firmware_mode').read_text())
            self.state.setText('Сейчас: '+MODES.get(mode,'режим недоступен')+(f' · прошивка подтвердила код {mode}' if mode is not None else ''))
        except (OSError, ValueError):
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
            self.policy.setText(f'Текущий предел мощности DTT: {mmio:.0f} Вт · MSR: {msr:.0f} Вт\n'
                                f'Политика прошивки OEM: {oem} · CPU EPP: {epp}\n'
                                'Предел — разрешённая мощность, а не текущий расход.\n'
                                'Он меняется с температурой. Турбо и Fullspeed при лёгкой нагрузке могут потреблять одинаково.')
        except (OSError, ValueError):
            self.policy.setText('Пределы мощности сейчас недоступны.')
        for i,button in enumerate(self.buttons):
            button.setEnabled(available and self.process is None and (i!=3 or ac))

    def select(self,key):
        if self.process:
            return
        self.message.setText('Переключаю режим…')
        self.process = QProcess(self)
        self.process.finished.connect(self.finished)
        self.process.errorOccurred.connect(self.failed_to_start)
        if key=='fullspeed':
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
        self.message.setText('Режим применён и прочитан из ноутбука.' if code==0 else ('Не удалось переключить: '+(error or 'запрос отменён.')))
        self.refresh()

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
