#!/usr/bin/env python3
"""
Клиент мессенджера - ИСПРАВЛЕННАЯ ВЕРСИЯ
"""

import sys
import json
import socket
import hashlib
import threading
import time
from datetime import datetime
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *

class SocketClient(QObject):
    """Клиент на обычных сокетах"""
    
    message_received = pyqtSignal(dict)
    connection_status = pyqtSignal(bool, str)
    auth_result = pyqtSignal(bool, str)
    
    def __init__(self):
        super().__init__()
        self.sock = None
        self.connected = False
        self.running = False
        self.username = None
        self.buffer = ""
        
    def connect_to_server(self, host, port):
        """Подключение к серверу"""
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.connect((host, int(port)))
            self.sock.settimeout(0.1)
            self.connected = True
            self.running = True
            
            # Запускаем поток приема сообщений
            thread = threading.Thread(target=self.receive_messages, daemon=True)
            thread.start()
            
            self.connection_status.emit(True, "Подключено")
            return True, "Подключено"
        except Exception as e:
            self.connection_status.emit(False, str(e))
            return False, str(e)
            
    def receive_messages(self):
        """Поток приема сообщений"""
        while self.running and self.sock:
            try:
                data = self.sock.recv(4096)
                if not data:
                    break
                    
                # Добавляем в буфер
                self.buffer += data.decode('utf-8')
                
                # Извлекаем полные сообщения
                while '\n' in self.buffer:
                    line, self.buffer = self.buffer.split('\n', 1)
                    if line.strip():
                        try:
                            msg_data = json.loads(line)
                            print(f"📩 Получено: {msg_data['type']}")
                            
                            if msg_data['type'] == 'auth_result':
                                self.auth_result.emit(msg_data['success'], msg_data['message'])
                            else:
                                self.message_received.emit(msg_data)
                        except Exception as e:
                            print(f"Ошибка парсинга: {e}")
                            
            except socket.timeout:
                continue
            except Exception as e:
                print(f"Ошибка приема: {e}")
                break
                
        self.connected = False
        self.connection_status.emit(False, "Отключено")
        
    def send(self, data):
        """Отправка сообщения"""
        if not self.connected or not self.sock:
            return False
        try:
            message = json.dumps(data) + '\n'
            self.sock.send(message.encode('utf-8'))
            print(f"📤 Отправлено: {data['type']}")
            return True
        except Exception as e:
            print(f"Ошибка отправки: {e}")
            return False
            
    def login(self, username, password):
        """Вход"""
        pwd = hashlib.sha256(password.encode()).hexdigest()
        self.send({
            'type': 'login',
            'username': username,
            'password': pwd
        })
        self.username = username
        
    def register(self, username, password):
        """Регистрация"""
        pwd = hashlib.sha256(password.encode()).hexdigest()
        self.send({
            'type': 'register',
            'username': username,
            'password': pwd
        })
        
    def join_room(self, room):
        """Присоединение к комнате"""
        self.send({
            'type': 'join_room',
            'room': room
        })
        
    def send_message(self, message, room):
        """Отправка сообщения в комнату"""
        self.send({
            'type': 'message',
            'message': message,
            'room': room
        })
        
    def stop(self):
        """Остановка клиента"""
        self.running = False
        if self.sock:
            try:
                self.sock.close()
            except:
                pass


class LoginWindow(QWidget):
    """Окно входа"""
    
    def __init__(self):
        super().__init__()
        self.client = SocketClient()
        self.client.connection_status.connect(self.on_connection)
        self.client.auth_result.connect(self.on_auth)
        
        self.init_ui()
        
    def init_ui(self):
        self.setWindowTitle("Messenger - Вход")
        self.setFixedSize(400, 500)
        self.center()
        
        # Стиль
        self.setStyleSheet("""
            QWidget {
                background-color: #2b2b2b;
                color: white;
                font-size: 13px;
            }
            QLineEdit {
                background-color: #3c3c3c;
                border: 2px solid #555;
                border-radius: 5px;
                padding: 10px;
                color: white;
                font-size: 14px;
            }
            QPushButton {
                background-color: #0078d7;
                border: none;
                border-radius: 5px;
                padding: 12px;
                color: white;
                font-weight: bold;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #1c8cd9;
            }
            QPushButton:disabled {
                background-color: #555;
            }
            QLabel {
                color: #ccc;
                font-size: 13px;
            }
        """)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(30, 30, 30, 30)
        
        # Заголовок
        title = QLabel("📱 MESSENGER")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 28px; color: #0078d7; margin: 20px;")
        layout.addWidget(title)
        
        # Сервер
        layout.addWidget(QLabel("Сервер:"))
        
        server_layout = QHBoxLayout()
        self.server_host = QLineEdit("localhost")
        self.server_host.setPlaceholderText("хост")
        server_layout.addWidget(self.server_host)
        
        self.server_port = QLineEdit("8888")
        self.server_port.setPlaceholderText("порт")
        self.server_port.setMaximumWidth(100)
        server_layout.addWidget(self.server_port)
        layout.addLayout(server_layout)
        
        self.connect_btn = QPushButton("🔌 Подключиться")
        self.connect_btn.clicked.connect(self.connect)
        layout.addWidget(self.connect_btn)
        
        self.conn_label = QLabel("⚫ Не подключено")
        self.conn_label.setAlignment(Qt.AlignCenter)
        self.conn_label.setStyleSheet("color: #ff5555; font-size: 13px; padding: 5px;")
        layout.addWidget(self.conn_label)
        
        # Разделитель
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setStyleSheet("background-color: #555; margin: 10px;")
        line.setFixedHeight(2)
        layout.addWidget(line)
        
        # Логин
        layout.addWidget(QLabel("Логин:"))
        self.username = QLineEdit()
        self.username.setPlaceholderText("введите логин")
        layout.addWidget(self.username)
        
        layout.addWidget(QLabel("Пароль:"))
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.Password)
        self.password.setPlaceholderText("введите пароль")
        layout.addWidget(self.password)
        
        # Кнопки
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)
        
        self.login_btn = QPushButton("🔑 Войти")
        self.login_btn.clicked.connect(self.login)
        self.login_btn.setEnabled(False)
        btn_layout.addWidget(self.login_btn)
        
        self.register_btn = QPushButton("📝 Регистрация")
        self.register_btn.clicked.connect(self.register)
        self.register_btn.setEnabled(False)
        self.register_btn.setStyleSheet("background-color: #4CAF50;")
        btn_layout.addWidget(self.register_btn)
        
        layout.addLayout(btn_layout)
        
        # Статус
        self.auth_label = QLabel("")
        self.auth_label.setAlignment(Qt.AlignCenter)
        self.auth_label.setStyleSheet("color: #ffaa00; font-size: 13px; padding: 5px;")
        layout.addWidget(self.auth_label)
        
        layout.addStretch()
        
    def center(self):
        qr = self.frameGeometry()
        cp = QDesktopWidget().availableGeometry().center()
        qr.moveCenter(cp)
        self.move(qr.topLeft())
        
    def connect(self):
        """Подключение к серверу"""
        host = self.server_host.text().strip()
        port = self.server_port.text().strip()
        
        if not host or not port:
            self.conn_label.setText("❌ Введите хост и порт")
            return
            
        self.conn_label.setText("🟡 Подключение...")
        self.connect_btn.setEnabled(False)
        
        # Подключаемся
        success, msg = self.client.connect_to_server(host, port)
        if not success:
            self.conn_label.setText(f"🔴 {msg}")
            self.connect_btn.setEnabled(True)
            
    def on_connection(self, connected, msg):
        """Обработка подключения"""
        if connected:
            self.conn_label.setText(f"🟢 {msg}")
            self.conn_label.setStyleSheet("color: #55ff55;")
            self.login_btn.setEnabled(True)
            self.register_btn.setEnabled(True)
        else:
            self.conn_label.setText(f"🔴 {msg}")
            self.conn_label.setStyleSheet("color: #ff5555;")
            self.login_btn.setEnabled(False)
            self.register_btn.setEnabled(False)
            self.connect_btn.setEnabled(True)
            
    def login(self):
        """Вход"""
        name = self.username.text().strip()
        pwd = self.password.text()
        
        if not name or not pwd:
            self.auth_label.setText("❌ Введите логин и пароль")
            return
            
        self.auth_label.setText("⏳ Проверка...")
        self.login_btn.setEnabled(False)
        self.register_btn.setEnabled(False)
        
        self.client.login(name, pwd)
        
    def register(self):
        """Регистрация"""
        name = self.username.text().strip()
        pwd = self.password.text()
        
        if not name or not pwd:
            self.auth_label.setText("❌ Введите логин и пароль")
            return
            
        if len(pwd) < 3:
            self.auth_label.setText("❌ Пароль слишком короткий")
            return
            
        self.auth_label.setText("⏳ Регистрация...")
        self.login_btn.setEnabled(False)
        self.register_btn.setEnabled(False)
        
        self.client.register(name, pwd)
        
    def on_auth(self, success, msg):
        """Результат авторизации"""
        if success:
            self.auth_label.setText(f"✅ {msg}")
            self.auth_label.setStyleSheet("color: #55ff55;")
            # Ждем немного и открываем чат
            QTimer.singleShot(500, self.open_chat)
        else:
            self.auth_label.setText(f"❌ {msg}")
            self.auth_label.setStyleSheet("color: #ff5555;")
            self.login_btn.setEnabled(True)
            self.register_btn.setEnabled(True)
            
    def open_chat(self):
        """Открыть окно чата"""
        self.chat = ChatWindow(self.username.text().strip(), self.client)
        self.chat.show()
        self.close()


class ChatWindow(QMainWindow):
    """Окно чата"""
    
    def __init__(self, username, client):
        super().__init__()
        self.username = username
        self.client = client
        self.current_room = 'general'
        
        # Подключаем сигналы
        self.client.message_received.connect(self.on_message)
        
        self.init_ui()
        
        # Присоединяемся к комнате
        self.client.join_room('general')
        
    def init_ui(self):
        self.setWindowTitle(f"Messenger - {self.username}")
        self.setGeometry(200, 200, 800, 500)
        self.center()
        
        # Стиль
        self.setStyleSheet("""
            QMainWindow {
                background-color: #1e1e1e;
            }
            QTextEdit, QLineEdit {
                background-color: #2d2d2d;
                color: #d4d4d4;
                border: 1px solid #3c3c3c;
                border-radius: 5px;
                padding: 10px;
                font-family: Consolas;
                font-size: 13px;
            }
            QStatusBar {
                background-color: #007acc;
                color: white;
                padding: 5px;
            }
        """)
        
        central = QWidget()
        self.setCentralWidget(central)
        
        layout = QVBoxLayout(central)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)
        
        # Заголовок
        self.room_label = QLabel(f"# {self.current_room}")
        self.room_label.setStyleSheet("color: #0078d7; font-size: 16px; font-weight: bold; padding: 5px;")
        layout.addWidget(self.room_label)
        
        # Область сообщений
        self.messages = QTextEdit()
        self.messages.setReadOnly(True)
        layout.addWidget(self.messages)
        
        # Приветствие
        self.add_system(f"Добро пожаловать, {self.username}!")
        self.add_system("Введите /help для справки")
        
        # Ввод
        self.input = QLineEdit()
        self.input.setPlaceholderText("Введите сообщение...")
        self.input.returnPressed.connect(self.send)
        layout.addWidget(self.input)
        
        # Статус
        self.statusBar().showMessage(f"👤 {self.username} | 📁 {self.current_room} | 🟢 Online")
        
    def center(self):
        qr = self.frameGeometry()
        cp = QDesktopWidget().availableGeometry().center()
        qr.moveCenter(cp)
        self.move(qr.topLeft())
        
    def add_system(self, text):
        """Системное сообщение"""
        self.messages.append(f"  {text}")
        
    def add_message(self, who, text):
        """Обычное сообщение"""
        time = datetime.now().strftime("%H:%M")
        self.messages.append(f"[{time}] <{who}> {text}")
        
    def on_message(self, data):
        """Обработка сообщения"""
        msg_type = data.get('type')
        
        if msg_type == 'message':
            self.add_message(data['username'], data['message'])
        elif msg_type == 'system':
            self.add_system(data['message'])
        elif msg_type == 'joined':
            self.add_system(f"✅ Присоединился к комнате #{data.get('room')}")
            
    def send(self):
        """Отправка сообщения"""
        text = self.input.text().strip()
        if not text:
            return
            
        self.input.clear()
        
        if text.startswith('/'):
            self.command(text)
        else:
            self.client.send_message(text, self.current_room)
            
    def command(self, cmd):
        """Команды"""
        if cmd == '/help':
            self.add_system("📋 Доступные команды:")
            self.add_system("/help - справка")
            self.add_system("/clear - очистить")
            self.add_system("/rooms - список комнат")
            self.add_system("/join <комната> - переключиться")
            self.add_system("/exit - выход")
        elif cmd == '/clear':
            self.messages.clear()
        elif cmd == '/rooms':
            self.add_system("📁 general, random, tech, music, games")
        elif cmd.startswith('/join '):
            room = cmd[6:]
            self.current_room = room
            self.room_label.setText(f"# {room}")
            self.statusBar().showMessage(f"👤 {self.username} | 📁 {room} | 🟢 Online")
            self.messages.clear()
            self.add_system(f"📁 Переключился в {room}")
            self.client.join_room(room)
        elif cmd == '/exit':
            self.close()
        else:
            self.add_system(f"❌ Неизвестная команда: {cmd}")
            
    def closeEvent(self, event):
        """Закрытие"""
        self.client.stop()
        event.accept()


def main():
    app = QApplication(sys.argv)
    window = LoginWindow()
    window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()