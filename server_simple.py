#!/usr/bin/env python3
"""
Сервер мессенджера - ИСПРАВЛЕННАЯ ВЕРСИЯ
"""

import socket
import threading
import json
import sqlite3
from datetime import datetime

# База данных
conn = sqlite3.connect('users.db', check_same_thread=False)
cursor = conn.cursor()
cursor.execute('''
    CREATE TABLE IF NOT EXISTS users (
        username TEXT PRIMARY KEY,
        password TEXT,
        banned INTEGER DEFAULT 0,
        registered TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
''')
conn.commit()

# Хранилище клиентов
clients = {}
rooms = {'general': []}
lock = threading.Lock()

def log_message(msg):
    """Логирование с временем"""
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")

def send_to_client(client, data):
    """Отправка одному клиенту"""
    try:
        client.send((json.dumps(data) + '\n').encode('utf-8'))
        return True
    except Exception as e:
        log_message(f"Ошибка отправки: {e}")
        return False

def handle_client(client_socket, addr):
    """Обработка клиента"""
    log_message(f"Новый клиент: {addr}")
    
    with lock:
        clients[client_socket] = {
            'name': None,
            'room': 'general',
            'addr': addr
        }
        rooms['general'].append(client_socket)
    
    try:
        while True:
            try:
                data = client_socket.recv(4096)
                if not data:
                    break
                    
                # Декодируем и обрабатываем каждую строку
                message = data.decode('utf-8').strip()
                log_message(f"Получено: {message[:50]}")
                
                for line in message.split('\n'):
                    if line.strip():
                        try:
                            msg = json.loads(line)
                            
                            if msg['type'] == 'register':
                                log_message(f"Регистрация: {msg['username']}")
                                try:
                                    cursor.execute(
                                        "INSERT INTO users (username, password) VALUES (?, ?)",
                                        (msg['username'], msg['password'])
                                    )
                                    conn.commit()
                                    response = {
                                        'type': 'auth_result',
                                        'success': True,
                                        'message': 'Регистрация успешна'
                                    }
                                    send_to_client(client_socket, response)
                                    log_message(f"✅ Зарегистрирован: {msg['username']}")
                                except Exception as e:
                                    response = {
                                        'type': 'auth_result',
                                        'success': False,
                                        'message': 'Пользователь уже существует'
                                    }
                                    send_to_client(client_socket, response)
                                    
                            elif msg['type'] == 'login':
                                log_message(f"Вход: {msg['username']}")
                                cursor.execute(
                                    "SELECT * FROM users WHERE username = ? AND password = ?",
                                    (msg['username'], msg['password'])
                                )
                                if cursor.fetchone():
                                    with lock:
                                        clients[client_socket]['name'] = msg['username']
                                    response = {
                                        'type': 'auth_result',
                                        'success': True,
                                        'message': 'Вход выполнен'
                                    }
                                    send_to_client(client_socket, response)
                                    log_message(f"✅ Вошел: {msg['username']}")
                                else:
                                    response = {
                                        'type': 'auth_result',
                                        'success': False,
                                        'message': 'Неверный логин или пароль'
                                    }
                                    send_to_client(client_socket, response)
                                    
                            elif msg['type'] == 'join_room':
                                with lock:
                                    old_room = clients[client_socket]['room']
                                    if client_socket in rooms[old_room]:
                                        rooms[old_room].remove(client_socket)
                                    
                                    room = msg['room']
                                    if room not in rooms:
                                        rooms[room] = []
                                    rooms[room].append(client_socket)
                                    clients[client_socket]['room'] = room
                                    
                                send_to_client(client_socket, {
                                    'type': 'joined',
                                    'room': room
                                })
                                
                            elif msg['type'] == 'message':
                                with lock:
                                    username = clients[client_socket]['name']
                                    room = clients[client_socket]['room']
                                    if username and room:
                                        # Отправляем всем в комнате
                                        for client in rooms[room]:
                                            if client != client_socket:
                                                send_to_client(client, {
                                                    'type': 'message',
                                                    'username': username,
                                                    'message': msg['message']
                                                })
                                
                        except json.JSONDecodeError as e:
                            log_message(f"Ошибка JSON: {e}")
                            
            except socket.timeout:
                continue
            except Exception as e:
                log_message(f"Ошибка: {e}")
                break
                
    except Exception as e:
        log_message(f"Ошибка клиента {addr}: {e}")
    finally:
        # Удаляем клиента
        with lock:
            if client_socket in clients:
                name = clients[client_socket]['name']
                room = clients[client_socket]['room']
                if client_socket in rooms[room]:
                    rooms[room].remove(client_socket)
                del clients[client_socket]
                if name:
                    log_message(f"👋 {name} отключился")
        client_socket.close()

def main():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    port = 8888
    try:
        server.bind(('0.0.0.0', port))
        print(f"\n{'='*50}")
        print(f"✅ Сервер запущен на порту {port}")
        print(f"📱 Адрес: localhost:{port}")
        print(f"👥 Ожидание клиентов...")
        print(f"{'='*50}\n")
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return
        
    server.listen(5)
    server.settimeout(1)
    
    try:
        while True:
            try:
                client, addr = server.accept()
                thread = threading.Thread(target=handle_client, args=(client, addr))
                thread.daemon = True
                thread.start()
            except socket.timeout:
                continue
    except KeyboardInterrupt:
        print("\n🛑 Сервер остановлен")
    finally:
        server.close()

if __name__ == "__main__":
    main()