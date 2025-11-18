import sys
import random
from dataclasses import dataclass
from typing import Dict

from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput
from PyQt6.QtMultimediaWidgets import QVideoWidget
from PyQt6.QtCore import QUrl
from PyQt6 import uic
from PyQt6.QtCore import QTimer, pyqtSlot, QPoint, Qt
from PyQt6.QtGui import QAction, QIcon
from PyQt6.QtWidgets import (
    QApplication, QButtonGroup, QListWidgetItem, QMainWindow, QMessageBox, QPushButton, QWidget
)


@dataclass(frozen=True)
class LocationInfo:
    city: str
    ping_avg: int
    ping_dev: int

class CenteredWidget:
    def _center_on_screen(self):
        qr = self.frameGeometry()
        cp = self.screen().availableGeometry().center()
        qr.moveCenter(cp)
        self.move(qr.topLeft())

class SettingsWindow(QWidget, CenteredWidget):
    def __init__(self):
        super().__init__()
        uic.loadUi("settings.ui", self)
        self.setWindowTitle("Настройки")
        self.setMouseTracking(True)
        self._fps_count = 0
        self._paint_count = 0

        self._fps_timer = QTimer(self)
        self._fps_timer.timeout.connect(self._update_fps)
        self._fps_timer.start(1000)

        self.pushButton.clicked.connect(lambda: self.label_static.setText("Кнопка pushButton нажата!"))
        self.lineEdit.textChanged.connect(lambda text: self.label_static.setText(f"Введено: {text}"))
        self.checkBox.stateChanged.connect(lambda state: self.label_static.setText(f"Чекбокс: {'Да' if state else 'Нет'}"))
        self.radioButton.toggled.connect(lambda checked: self.label_static.setText(f"Радиокнопка: {'Включена' if checked else 'Выключена'}"))
        self.comboBox.currentIndexChanged.connect(lambda _: self.label_static.setText(f"Выбран: {self.comboBox.currentText()}"))
        self.listWidget.itemClicked.connect(lambda item: self.label_static.setText(f"Список: {item.text()}"))
        self.tabWidget.currentChanged.connect(lambda idx: self.label_static.setText(f"Вкладка: {idx + 1}"))
        self.fontComboBox.currentFontChanged.connect(lambda f: self.label_static.setText(f"Шрифт: {f.family()}"))
        self.horizontalSlider.valueChanged.connect(self.slider_changed)
        self.keySequenceEdit.keySequenceChanged.connect(lambda seq: self.label_static.setText(f"Горячая клавиша: {seq.toString()}"))

        self.push_1.clicked.connect(self.on_push_clicked)
        self.push_2.clicked.connect(self.on_push_clicked)

    
    @pyqtSlot()
    def slider_changed(self):
        self.label_static.setText(f"Слайдер: {self.horizontalSlider.value()}")
        self.progressBar.setValue(self.horizontalSlider.value())
        # print(f"Debug: Slider value changed to {self.horizontalSlider.value()}")

    def on_push_clicked(self):
        button = self.sender()
        if button.objectName() == "push_1":
            self.label_static.setText("Нажата кнопка 1")
            self.push_1.setEnabled(False)
            self.push_2.setEnabled(True)
            self.frame_buttons.setStyleSheet("""
                QFrame {
                    background-color: qlineargradient(
                        x1:0, y1:0, x2:1, y2:1,
                        stop:0 #e66465, stop:1 #9198e5
                    );
                }
            """)
        elif button.objectName() == "push_2":
            self.label_static.setText("Нажата кнопка 2")
            self.push_2.setEnabled(False)
            self.push_1.setEnabled(True)
            self.frame_buttons.setStyleSheet("""
                QFrame {
                    background-color: qlineargradient(
                        x1:0, y1:0, x2:1, y2:1,
                        stop:0 #9198e5, stop:1 #e66465
                    );
                }
            """)


    def paintEvent(self, event):
        self._paint_count += 1
        # self.label_static_2.setText(f"Paint событие! x{self._paint_count}")
        self._fps_count += 1
        super().paintEvent(event)

    def mouseMoveEvent(self, event):
        pos = event.position() if hasattr(event, "position") else event.pos()
        self.label_coords.setText(f"Координаты: x={int(pos.x())}, y={int(pos.y())}")
        super().mouseMoveEvent(event)

    def resizeEvent(self, event):
        sz = self.size()
        self.label_static.setText(f"Размер: {sz.width()}x{sz.height()}")
        super().resizeEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            btn = QPushButton(f"Кнопка {random.randint(1, 100)}", self)
            s = btn.sizeHint()
            pos = event.position() if hasattr(event, "position") else event.pos()
            btn.move(QPoint(int(pos.x() - s.width() / 2), int(pos.y() - s.height() / 2)))
            btn.show()
            btn.clicked.connect(lambda: QMessageBox.information(self, "Динамическая кнопка", f"Нажата: {btn.text()}"))
            self.label_static.setText("Создана кнопка!")
        super().mousePressEvent(event)

    def _update_fps(self):
        self.fps.display(self._fps_count)
        self._fps_count = 0

class MyGUI(QMainWindow, CenteredWidget):
    LOCATIONS: Dict[str, LocationInfo] = {
        "США":     LocationInfo("New York", 80, 10),
        "Германия": LocationInfo("Berlin", 70, 8),
        "Франция": LocationInfo("Paris", 75, 12),
        "Япония":  LocationInfo("Osaka", 100, 20),
    }
    PROTOCOLS = ("socks5", "tcp", "vless")

    def __init__(self):
        super().__init__()
        uic.loadUi("mygui.ui", self)

        self._act_settings = QAction("Настройки", self)
        self._act_faq = QAction("FAQ", self)

        self._menu_service = self.menuBar().addMenu("Сервис")
        self._menu_service.addAction(self._act_settings)
        self._menu_service.addAction(self._act_faq)
        self._act_faq.triggered.connect(self._on_faq)
        self._act_settings.triggered.connect(self.open_settings)

        self._center_on_screen()

        self.connected = False
        self.connect_time = 0
        self.location = ""
        self.protocol = ""
        self.ip_loc = ""

        self.john_pork_window = None

        self._timer = QTimer(self)
        self._timer.timeout.connect(self.update_status)
        self._timer.start(1000)

        self._john_pork_timer = QTimer(self)
        self._john_pork_timer.timeout.connect(self.john_pork)
        self._john_pork_timer.start(random.randint(30000, 60000))

        for loc in MyGUI.LOCATIONS:
            item = QListWidgetItem(loc, self.countryList)
            font = item.font()
            font.setPointSize(16)
            font.setFamily("MS Shell Dlg 2")
            item.setFont(font)
        self.countryList.itemClicked.connect(self.select_location)

        self.connectButton.clicked.connect(self.toggle_connection)

        self._proto_group = QButtonGroup(self)
        self._proto_group.setExclusive(True)
        for rb, proto in zip([self.radioButton, self.radioButton_2, self.radioButton_3], MyGUI.PROTOCOLS):
            self._proto_group.addButton(rb)
            rb.toggled.connect(lambda checked, p=proto: checked and self.set_protocol(p))

        self.update_status()
        self.show()

    @pyqtSlot()
    def toggle_connection(self):
        if not (self.location and self.protocol):
            QMessageBox.warning(self, "Ошибка", "Выберите локацию и протокол перед подключением.")
            print('Debug: Location or protocol not selected.')
            return
        self.label_2.setStyleSheet("color: orange;" if self.connected else "color: yellow;")
        QTimer.singleShot(1000, self.finish_connection)

    @pyqtSlot()
    def finish_connection(self):
        self.connected = not self.connected
        self.connect_time = 0
        if self.connected:
            self.label_2.setText("Подключено")
            self.label_2.setStyleSheet("color: green;")
            self.connectButton.setText("Отключиться")
            self.conn_info.setText(f"ip: {self.ip_loc}, protocol: {self.protocol}")
        else:
            # self.__media_player.mediaStatusChanged.connect(self._on_media_status)  # ← Удалить или закомментировать
            self.label_2.setStyleSheet("color: red;")
            self.connectButton.setText("Подключиться")
            self.label_time.setText("")
            self.label_ping.setText("")
            self.conn_info.setText("")

    @pyqtSlot()
    def update_status(self):
        if self.connected:
            self.connect_time += 1
            mins, secs = divmod(self.connect_time, 60)
            self.label_time.setText(f"Время: {mins:02}:{secs:02}")
            info = MyGUI.LOCATIONS.get(self.location, LocationInfo("N/A", 80, 10))
            ping = int(random.normalvariate(info.ping_avg, info.ping_dev))
            ping = max(40, min(120, ping))
            self.label_ping.setText(f"Пинг: {ping} ms")
        else:
            self.label_2.setStyleSheet("color: red;")

    @pyqtSlot()
    def open_settings(self):
        self.settings_window = SettingsWindow()
        self.settings_window.show()

    @pyqtSlot()
    def _on_faq(self):
        QMessageBox.information(self, "FAQ", "Всем привет! Здесь будет FAQ.")

    @pyqtSlot("QListWidgetItem*")
    def select_location(self, item):
        self.location = item.text()
        info = MyGUI.LOCATIONS.get(self.location)
        self.ip_loc = info.city if info else ""

    def set_protocol(self, protocol):
        self.protocol = protocol if protocol in MyGUI.PROTOCOLS else ""

    @pyqtSlot()
    def john_pork(self):
        if self.john_pork_window and self.john_pork_window.isVisible():
            return
        self.john_pork_window = JohnPork_screamer(parent_timer=self._john_pork_timer)
        self.john_pork_window._center_on_screen()
        self.john_pork_window.show()

class JohnPork_screamer(QWidget, CenteredWidget):
    def __init__(self, parent_timer=None):
        super().__init__()
        uic.loadUi("john_pork.ui", self)
        self.setWindowTitle("FaceTime")
        self.setWindowIcon(QIcon("facetime.png"))
        self.setMouseTracking(True)
        self._parent_timer = parent_timer
        if self._parent_timer:
            self._parent_timer.stop()

        # music
        self.__media_player = QMediaPlayer(self)
        self.__audio_output = QAudioOutput(self)
        self.__media_player.setAudioOutput(self.__audio_output)
        self.__media_player.setSource(QUrl.fromLocalFile("music.mp3"))
        self.__audio_output.setVolume(0.5)
        self.__media_player.play()

        QTimer.singleShot(5000, self.decline_slot)

        self.decline.clicked.connect(self.decline_slot)

        # --- Видео ---
        self.video_widget = QVideoWidget(self)
        self.video_widget.setGeometry(self.rect())
        self.video_widget.hide()

        self.accept.clicked.connect(self.accept_slot)
        self.__media_player.mediaStatusChanged.connect(self._on_media_status)

    @pyqtSlot()
    def decline_slot(self):
        # Не закрывать, если видео играет
        if self.__media_player or self.video_widget.isVisible() or self.__media_player.mediaStatus() == QMediaPlayer.MediaStatus.LoadedMedia:
            return
        
        self.__media_player.stop()
        self.close()

    @pyqtSlot()
    def accept_slot(self):
        self.__media_player.stop()
        self.video_widget.show()
        self.__media_player.setVideoOutput(self.video_widget)
        self.__media_player.setSource(QUrl.fromLocalFile("john_pork_nega.mp4"))  # замените на ваш файл
        self.__media_player.play()

    @pyqtSlot(QMediaPlayer.MediaStatus)
    def _on_media_status(self, status):
        if status == QMediaPlayer.MediaStatus.EndOfMedia:
            self.close()

    def closeEvent(self, event):
        if self._parent_timer:
            self._parent_timer.start(random.randint(30000, 60000))
        super().closeEvent(event)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MyGUI()
    app.exec()