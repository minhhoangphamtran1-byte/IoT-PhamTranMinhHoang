import json
import sys
import time
from pathlib import Path

import paho.mqtt.client as mqtt
from PyQt5 import QtCore, QtGui, QtWidgets, uic

import config

HERE = Path(__file__).parent


class Window(QtWidgets.QMainWindow):
    # Callback MQTT chạy ở luồng khác: dùng signal để chuyển về luồng giao diện
    received = QtCore.pyqtSignal(str, dict)
    link = QtCore.pyqtSignal(bool)

    def __init__(self):
        super().__init__()
        uic.loadUi(str(Path(__file__).with_name("smartlab.ui")), self)
        self.setStyleSheet("QMainWindow, #central { background: white; }")
        if (HERE / "logo.png").exists():
            self.lblLogo.setPixmap(QtGui.QPixmap(str(HERE / "logo.png")))
        for lcd in (self.lblTemp, self.lblHum, self.lblLight):
            lcd.setDigitCount(4)
            lcd.setSegmentStyle(QtWidgets.QLCDNumber.Flat)
        self.tblLog.horizontalHeader().setStretchLastSection(True)
        self.tblLog.setColumnWidth(0, 110)

        self.temps, self.hums = [], []
        self.plot.setBackground("w")
        self.plot.addLegend()
        self.plot.setTitle("Nhiệt độ (°C) và độ ẩm (%)")
        self.plot.setLabel("bottom", "Lần đo")
        self.lineTemp = self.plot.plot(pen={"color": "#c2410c", "width": 2}, name="Nhiệt độ")
        self.lineHum = self.plot.plot(pen={"color": "#0369a1", "width": 2}, name="Độ ẩm")

        self.last_data = 0
        self.online = False
        self.fan_on = False
        self.gas_alarm = False

        self.btnLamp.clicked.connect(lambda on: self.send(lamp=on))
        self.btnFan.clicked.connect(self.manual_fan)
        self.sldSpeed.valueChanged.connect(lambda v: self.send(speed=v))
        self.received.connect(self.on_data)
        self.link.connect(self.on_link)

        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        self.client.on_connect = self.mqtt_connect
        self.client.on_disconnect = lambda *a: self.link.emit(False)
        self.client.on_message = self.mqtt_message
        self.client.connect_async(config.HOST, config.PORT)
        self.client.loop_start()

        self.timer = QtCore.QTimer(self)
        self.timer.timeout.connect(self.check_device)
        self.timer.start(1000)

    def mqtt_connect(self, client, userdata, flags, reason, properties):
        if not reason.is_failure:
            client.subscribe([(config.SENSORS, 0), (config.STATE, 0)])
            self.link.emit(True)

    def mqtt_message(self, client, userdata, msg):
        try:
            self.received.emit(msg.topic, json.loads(msg.payload))
        except (ValueError, TypeError):
            pass  # bỏ qua gói tin sai định dạng

    def on_link(self, ok):
        self.log("Đã kết nối broker" if ok else "Mất kết nối broker")
        self.lblStatus.setText("Đã kết nối, chờ thiết bị" if ok else "Mất kết nối")

    def check_device(self):
        self.statusBar().showMessage(time.strftime("%H:%M:%S   %d/%m/%Y"))
        online = time.time() - self.last_data < 5
        if online != self.online:
            self.online = online
            for w in (self.btnLamp, self.btnFan, self.sldSpeed):
                w.setEnabled(online)
            self.lblStatus.setText("● Thiết bị trực tuyến" if online else "○ Thiết bị ngoại tuyến")
            self.log(self.lblStatus.text()[2:])

    def send(self, **command):
        self.client.publish(config.COMMAND, json.dumps(command))

    def manual_fan(self, on):
        self.chkAuto.setChecked(False)  # bấm tay thì tắt chế độ tự động
        self.send(fan=on)

    def on_data(self, topic, data):
        if topic == config.STATE:  # nút chỉ đổi theo phản hồi của thiết bị
            for button, image, name, key, text in (
                    (self.btnLamp, self.imgLamp, "bulb", "lamp", "Đèn"),
                    (self.btnFan, self.imgFan, "fan", "fan", "Quạt")):
                on = bool(data.get(key))
                if button.property('state') != on:
                    button.setProperty('state', on)
                    self.log(f"{text}: {'BẬT' if on else 'TẮT'}")
                button.setChecked(on)
                path = HERE / "images" / f"{name}_{'on' if on else 'off'}.png"
                image.setPixmap(QtGui.QPixmap(str(path)))
            self.fan_on = bool(data.get("fan"))
            self.lblSpeed.setText(f"Tốc độ quạt: {data.get('speed', 1)}")
            return
        try:
            temp, hum = float(data["temp"]), float(data["hum"])
            light, gas = int(data["light"]), int(data["gas"])
        except (KeyError, ValueError, TypeError):
            return
        self.last_data = time.time()
        self.check_device()
        self.lblTemp.display(f"{temp:.1f}")
        self.lblHum.display(f"{hum:.0f}")
        self.lblLight.display(light)
        alarm = gas > 400
        self.lblGas.setText("Nguy hiểm" if alarm else "Bình thường")
        if alarm and not self.gas_alarm:
            self.log(f"Cảnh báo khí gas: {gas}")
        self.gas_alarm = alarm
        self.temps = (self.temps + [temp])[-60:]
        self.hums = (self.hums + [hum])[-60:]
        self.lineTemp.setData(self.temps)
        self.lineHum.setData(self.hums)
        # Bật trên 30 °C, tắt dưới 29 °C để quạt không nhấp nháy
        if self.chkAuto.isChecked():
            if temp > 30 and not self.fan_on:
                self.send(fan=True)
            elif temp < 29 and self.fan_on:
                self.send(fan=False)

    def log(self, text):
        self.tblLog.insertRow(0)
        self.tblLog.setItem(0, 0, QtWidgets.QTableWidgetItem(time.strftime("%H:%M:%S")))
        self.tblLog.setItem(0, 1, QtWidgets.QTableWidgetItem(text))
        self.tblLog.setRowCount(min(self.tblLog.rowCount(), 100))

    def closeEvent(self, event):
        self.client.disconnect()
        self.client.loop_stop()
        event.accept()


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = Window()
    window.show()
    sys.exit(app.exec_())
