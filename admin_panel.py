#!/usr/bin/env python3
"""
Админ-панель для мессенджера - ИСПРАВЛЕННАЯ ВЕРСИЯ
"""

import sys
import socket
import json
import threading
import time
from datetime import datetime
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *

class AdminClient(QObject):
    """Клиент для админ-панели"""
    
    data_received = pyqtSignal(dict)
    connection_status = pyqtSignal(bool, str)
    
    def __init__(self):
        super().__init__()
        self.sock = None
        self.connected = False
        self.running = False
        self.buffer = ""
        
    def connect(self, host, port):
        """Подключение к серверу"""
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.connect((host, int(port)))
            self.sock.settimeout(0.1)
            self.connected = True
            self.running = True
            
            # Отправляем запрос на админ-доступ
            self.send({'type': 'admin_login', 'password': 'admin123'})
            
            # Запускаем поток приема
            thread = threading.Thread(target=self.receive, daemon=True)
            thread.start()
            
            self.connection_status.emit(True, "Подключено")
            return True, "Подключено"
        except Exception as e:
            self.connection_status.emit(False, str(e))
            return False, str(e)
            
    def receive(self):
        """Поток приема сообщений"""
        while self.running and self.sock:
            try:
                data = self.sock.recv(4096)
                if not data:
                    break
                    
                self.buffer += data.decode('utf-8')
                
                while '\n' in self.buffer:
                    line, self.buffer = self.buffer.split('\n', 1)
                    if line.strip():
                        try:
                            msg = json.loads(line)
                            self.data_received.emit(msg)
                        except:
                            pass
                            
            except socket.timeout:
                continue
            except:
                break
                
        self.connected = False
        self.connection_status.emit(False, "Отключено")
        
    def send(self, data):
        """Отправка данных"""
        if not self.connected or not self.sock:
            return False
        try:
            self.sock.send((json.dumps(data) + '\n').encode())
            return True
        except:
            return False
            
    def get_stats(self):
        """Запрос статистики"""
        self.send({'type': 'admin_get_stats'})
        
    def get_users(self):
        """Запрос списка пользователей"""
        self.send({'type': 'admin_get_users'})
        
    def get_rooms(self):
        """Запрос списка комнат"""
        self.send({'type': 'admin_get_rooms'})
        
    def kick_user(self, username):
        """Кик пользователя"""
        self.send({'type': 'admin_kick', 'username': username})
        
    def ban_user(self, username):
        """Бан пользователя"""
        self.send({'type': 'admin_ban', 'username': username})
        
    def broadcast(self, message):
        """Рассылка"""
        self.send({'type': 'admin_broadcast', 'message': message})
        
    def stop(self):
        """Остановка"""
        self.running = False
        if self.sock:
            try:
                self.sock.close()
            except:
                pass


class AdminWindow(QMainWindow):
    """Главное окно админ-панели"""
    
    def __init__(self):
        super().__init__()
        self.admin = AdminClient()
        self.admin.connection_status.connect(self.on_connection)
        self.admin.data_received.connect(self.on_data)
        
        self.init_ui()
        
    def init_ui(self):
        self.setWindowTitle("👑 Админ-панель мессенджера")
        self.setGeometry(100, 100, 1000, 700)
        self.center()
        
        # Стиль
        self.setStyleSheet("""
            QMainWindow {
                background-color: #1e1e1e;
            }
            QWidget {
                background-color: #2b2b2b;
                color: #d4d4d4;
                font-size: 12px;
            }
            QGroupBox {
                color: #0078d7;
                font-weight: bold;
                border: 2px solid #3c3c3c;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
            QTableWidget {
                background-color: #1e1e1e;
                border: 1px solid #3c3c3c;
                gridline-color: #3c3c3c;
            }
            QTableWidget::item {
                padding: 5px;
            }
            QTableWidget::item:selected {
                background-color: #094771;
            }
            QHeaderView::section {
                background-color: #333333;
                color: #0078d7;
                padding: 5px;
                border: 1px solid #3c3c3c;
            }
            QPushButton {
                background-color: #0078d7;
                color: white;
                border: none;
                border-radius: 3px;
                padding: 8px;
                min-width: 80px;
            }
            QPushButton:hover {
                background-color: #1c8cd9;
            }
            QPushButton:disabled {
                background-color: #555;
            }
            QPushButton.danger {
                background-color: #d32f2f;
            }
            QPushButton.danger:hover {
                background-color: #f44336;
            }
            QPushButton.success {
                background-color: #4CAF50;
            }
            QLineEdit, QTextEdit {
                background-color: #1e1e1e;
                border: 1px solid #3c3c3c;
                border-radius: 3px;
                padding: 5px;
                color: #d4d4d4;
            }
            QStatusBar {
                background-color: #007acc;
                color: white;
            }
        """)
        
        # Центральный виджет
        central = QWidget()
        self.setCentralWidget(central)
        
        # Главный layout
        layout = QVBoxLayout(central)
        layout.setSpacing(10)
        layout.setContentsMargins(10, 10, 10, 10)
        
        # Верхняя панель подключения
        top_panel = self.create_connection_panel()
        layout.addWidget(top_panel)
        
        # Табы
        tabs = QTabWidget()
        tabs.addTab(self.create_stats_tab(), "📊 Статистика")
        tabs.addTab(self.create_users_tab(), "👥 Пользователи")
        tabs.addTab(self.create_rooms_tab(), "📁 Комнаты")
        tabs.addTab(self.create_control_tab(), "⚙️ Управление")
        
        layout.addWidget(tabs)
        
        # Статус бар
        self.statusBar().showMessage("Не подключено к серверу")
        
        # Таймер обновления
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.refresh_data)
        self.update_timer.start(2000)
        
    def create_connection_panel(self):
        """Панель подключения"""
        panel = QWidget()
        panel.setStyleSheet("background-color: #333333; border-radius: 5px;")
        
        layout = QHBoxLayout(panel)
        layout.setContentsMargins(10, 5, 10, 5)
        
        layout.addWidget(QLabel("Сервер:"))
        self.server_host = QLineEdit("localhost")
        self.server_host.setFixedWidth(120)
        layout.addWidget(self.server_host)
        
        layout.addWidget(QLabel("Порт:"))
        self.server_port = QLineEdit("8888")
        self.server_port.setFixedWidth(60)
        layout.addWidget(self.server_port)
        
        self.connect_btn = QPushButton("🔌 Подключиться")
        self.connect_btn.clicked.connect(self.connect)
        layout.addWidget(self.connect_btn)
        
        self.conn_status = QLabel("⚫ Не подключено")
        self.conn_status.setStyleSheet("color: #ff5555;")
        layout.addWidget(self.conn_status)
        
        layout.addStretch()
        
        return panel
        
    def create_stats_tab(self):
        """Вкладка статистики"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Карточки статистики
        cards_layout = QHBoxLayout()
        
        self.online_card = self.create_stat_card("🟢 Онлайн", "0")
        cards_layout.addWidget(self.online_card)
        
        self.users_card = self.create_stat_card("👥 Всего пользователей", "0")
        cards_layout.addWidget(self.users_card)
        
        self.rooms_card = self.create_stat_card("📁 Комнат", "0")
        cards_layout.addWidget(self.rooms_card)
        
        layout.addLayout(cards_layout)
        
        # Информация о сервере
        info_group = QGroupBox("Информация о сервере")
        info_layout = QVBoxLayout()
        
        self.server_info = QTextEdit()
        self.server_info.setReadOnly(True)
        self.server_info.setMaximumHeight(100)
        info_layout.addWidget(self.server_info)
        
        info_group.setLayout(info_layout)
        layout.addWidget(info_group)
        
        layout.addStretch()
        
        return widget
        
    def create_stat_card(self, title, value):
        """Создание карточки статистики"""
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background-color: #333333;
                border: 1px solid #3c3c3c;
                border-radius: 5px;
                padding: 10px;
                min-width: 150px;
            }
        """)
        
        layout = QVBoxLayout(card)
        
        title_label = QLabel(title)
        title_label.setStyleSheet("color: #888888; font-size: 12px;")
        layout.addWidget(title_label)
        
        self.stat_value = QLabel(value)
        self.stat_value.setStyleSheet("color: #0078d7; font-size: 24px; font-weight: bold;")
        layout.addWidget(self.stat_value)
        
        return card
        
    def create_users_tab(self):
        """Вкладка пользователей"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Поиск
        search_layout = QHBoxLayout()
        search_layout.addWidget(QLabel("🔍 Поиск:"))
        self.user_search = QLineEdit()
        self.user_search.setPlaceholderText("Введите имя пользователя...")
        self.user_search.textChanged.connect(self.filter_users)
        search_layout.addWidget(self.user_search)
        layout.addLayout(search_layout)
        
        # Таблица пользователей
        self.users_table = QTableWidget()
        self.users_table.setColumnCount(4)
        self.users_table.setHorizontalHeaderLabels(["Имя", "Статус", "Комната", "Действия"])
        self.users_table.horizontalHeader().setStretchLastSection(True)
        self.users_table.setSelectionBehavior(QTableWidget.SelectRows)
        layout.addWidget(self.users_table)
        
        # Кнопки
        btn_layout = QHBoxLayout()
        
        self.refresh_users_btn = QPushButton("🔄 Обновить")
        self.refresh_users_btn.clicked.connect(lambda: self.admin.get_users())
        btn_layout.addWidget(self.refresh_users_btn)
        
        btn_layout.addStretch()
        
        layout.addLayout(btn_layout)
        
        return widget
        
    def create_rooms_tab(self):
        """Вкладка комнат"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Таблица комнат
        self.rooms_table = QTableWidget()
        self.rooms_table.setColumnCount(3)
        self.rooms_table.setHorizontalHeaderLabels(["Комната", "Участников", "Действия"])
        self.rooms_table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.rooms_table)
        
        # Кнопки
        btn_layout = QHBoxLayout()
        
        self.refresh_rooms_btn = QPushButton("🔄 Обновить")
        self.refresh_rooms_btn.clicked.connect(lambda: self.admin.get_rooms())
        btn_layout.addWidget(self.refresh_rooms_btn)
        
        btn_layout.addStretch()
        
        layout.addLayout(btn_layout)
        
        return widget
        
    def create_control_tab(self):
        """Вкладка управления"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Рассылка
        broadcast_group = QGroupBox("📢 Рассылка")
        broadcast_layout = QVBoxLayout()
        
        self.broadcast_text = QTextEdit()
        self.broadcast_text.setPlaceholderText("Текст сообщения для всех пользователей...")
        self.broadcast_text.setMaximumHeight(100)
        broadcast_layout.addWidget(self.broadcast_text)
        
        self.broadcast_btn = QPushButton("📨 Отправить всем")
        self.broadcast_btn.setStyleSheet("background-color: #4CAF50;")
        self.broadcast_btn.clicked.connect(self.send_broadcast)
        broadcast_layout.addWidget(self.broadcast_btn)
        
        broadcast_group.setLayout(broadcast_layout)
        layout.addWidget(broadcast_group)
        
        # Опасные действия
        danger_group = QGroupBox("⚠️ Опасная зона")
        danger_layout = QVBoxLayout()
        
        self.test_btn = QPushButton("🔄 Тест соединения")
        self.test_btn.clicked.connect(self.test_connection)
        danger_layout.addWidget(self.test_btn)
        
        danger_group.setLayout(danger_layout)
        layout.addWidget(danger_group)
        
        layout.addStretch()
        
        return widget
        
    def center(self):
        qr = self.frameGeometry()
        cp = QDesktopWidget().availableGeometry().center()
        qr.moveCenter(cp)
        self.move(qr.topLeft())
        
    def connect(self):
        """Подключение к серверу"""
        host = self.server_host.text().strip()
        port = self.server_port.text().strip()
        
        self.conn_status.setText("🟡 Подключение...")
        self.connect_btn.setEnabled(False)
        
        success, msg = self.admin.connect(host, port)
        
        if not success:
            self.conn_status.setText(f"🔴 {msg}")
            self.connect_btn.setEnabled(True)
            
    def on_connection(self, connected, msg):
        """Обработка подключения"""
        if connected:
            self.conn_status.setText("🟢 Подключено")
            self.conn_status.setStyleSheet("color: #55ff55;")
            self.statusBar().showMessage("Подключено к серверу")
            self.connect_btn.setText("✅ Подключено")
            
            # Запрашиваем данные
            QTimer.singleShot(500, self.admin.get_stats)
            QTimer.singleShot(600, self.admin.get_users)
            QTimer.singleShot(700, self.admin.get_rooms)
        else:
            self.conn_status.setText(f"🔴 {msg}")
            self.conn_status.setStyleSheet("color: #ff5555;")
            self.connect_btn.setText("🔌 Подключиться")
            self.connect_btn.setEnabled(True)
            
    def on_data(self, data):
        """Обработка полученных данных"""
        msg_type = data.get('type')
        
        if msg_type == 'admin_stats':
            self.update_stats(data.get('data', {}))
        elif msg_type == 'admin_users':
            self.update_users(data.get('data', []))
        elif msg_type == 'admin_rooms':
            self.update_rooms(data.get('data', []))
        elif msg_type == 'admin_login_success':
            self.statusBar().showMessage("✅ Админ авторизован")
            
    def update_stats(self, stats):
        """Обновление статистики"""
        online = stats.get('online', 0)
        total = stats.get('total_users', 0)
        rooms = stats.get('rooms', 0)
        
        self.online_card.findChild(QLabel, "", Qt.FindDirectChildrenOnly).setText(str(online))
        self.users_card.findChild(QLabel, "", Qt.FindDirectChildrenOnly).setText(str(total))
        self.rooms_card.findChild(QLabel, "", Qt.FindDirectChildrenOnly).setText(str(rooms))
        
        info = f"Сервер запущен\nОнлайн: {online}\nВсего пользователей: {total}\nКомнат: {rooms}"
        self.server_info.setText(info)
        
    def update_users(self, users):
        """Обновление списка пользователей"""
        self.users_table.setRowCount(len(users))
        
        for i, user in enumerate(users):
            # Имя
            self.users_table.setItem(i, 0, QTableWidgetItem(user['name']))
            
            # Статус
            status = "🟢 Онлайн" if user.get('online', False) else "⚫ Офлайн"
            self.users_table.setItem(i, 1, QTableWidgetItem(status))
            
            # Комната
            self.users_table.setItem(i, 2, QTableWidgetItem(user.get('room', '-')))
            
            # Кнопки
            btn_widget = QWidget()
            btn_layout = QHBoxLayout(btn_widget)
            btn_layout.setContentsMargins(2, 2, 2, 2)
            
            kick_btn = QPushButton("👢 Кик")
            kick_btn.setFixedSize(50, 25)
            kick_btn.clicked.connect(lambda checked, u=user['name']: self.kick_user(u))
            btn_layout.addWidget(kick_btn)
            
            ban_btn = QPushButton("🔨 Бан")
            ban_btn.setFixedSize(50, 25)
            ban_btn.setStyleSheet("background-color: #d32f2f;")
            ban_btn.clicked.connect(lambda checked, u=user['name']: self.ban_user(u))
            btn_layout.addWidget(ban_btn)
            
            self.users_table.setCellWidget(i, 3, btn_widget)
            
    def update_rooms(self, rooms):
        """Обновление списка комнат"""
        self.rooms_table.setRowCount(len(rooms))
        
        for i, room in enumerate(rooms):
            self.rooms_table.setItem(i, 0, QTableWidgetItem(room['name']))
            self.rooms_table.setItem(i, 1, QTableWidgetItem(str(room.get('users', 0))))
            
            # Кнопка
            btn = QPushButton("❌ Удалить")
            btn.setStyleSheet("background-color: #d32f2f;")
            btn.clicked.connect(lambda checked, r=room['name']: self.delete_room(r))
            self.rooms_table.setCellWidget(i, 2, btn)
            
    def filter_users(self, text):
        """Фильтрация пользователей"""
        for row in range(self.users_table.rowCount()):
            item = self.users_table.item(row, 0)
            if item:
                match = text.lower() in item.text().lower()
                self.users_table.setRowHidden(row, not match)
                
    def refresh_data(self):
        """Автоматическое обновление"""
        if self.admin.connected:
            self.admin.get_stats()
            self.admin.get_users()
            self.admin.get_rooms()
            
    def kick_user(self, username):
        """Кик пользователя"""
        reply = QMessageBox.question(self, "Подтверждение", 
                                     f"Кикнуть пользователя {username}?",
                                     QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.admin.kick_user(username)
            
    def ban_user(self, username):
        """Бан пользователя"""
        reply = QMessageBox.question(self, "Подтверждение", 
                                     f"Забанить пользователя {username}?",
                                     QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.admin.ban_user(username)
            
    def delete_room(self, room):
        """Удаление комнаты"""
        reply = QMessageBox.question(self, "Подтверждение", 
                                     f"Удалить комнату #{room}?",
                                     QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            # Здесь можно добавить удаление комнаты
            pass
            
    def send_broadcast(self):
        """Отправка рассылки"""
        message = self.broadcast_text.toPlainText().strip()
        if not message:
            return
            
        reply = QMessageBox.question(self, "Подтверждение", 
                                     "Отправить сообщение всем пользователям?",
                                     QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.admin.broadcast(message)
            self.broadcast_text.clear()
            
    def test_connection(self):
        """Тест соединения"""
        self.admin.send({'type': 'ping'})
        self.statusBar().showMessage("🔄 Тестовый запрос отправлен", 2000)
        
    def closeEvent(self, event):
        """Закрытие окна"""
        self.admin.stop()
        event.accept()


def main():
    app = QApplication(sys.argv)
    window = AdminWindow()
    window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()