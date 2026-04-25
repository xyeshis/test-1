#!/usr/bin/env python3
"""
Тест подключения к серверу
"""

import socket
import json
import time

def test_server():
    """Тестируем подключение к серверу"""
    
    # Данные для подключения
    host = "localhost"
    port = 8888
    
    print(f"🔌 Тестируем подключение к {host}:{port}...")
    
    try:
        # Создаем сокет
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(3)
        
        # Подключаемся
        print("🟡 Подключение...")
        sock.connect((host, port))
        print("✅ Подключено к серверу!")
        
        # Пробуем зарегистрироваться
        test_user = {
            'type': 'register',
            'username': 'test_user',
            'password': 'test_pass'
        }
        
        print("📤 Отправка регистрации...")
        sock.send((json.dumps(test_user) + '\n').encode())
        
        # Ждем ответ
        print("📥 Ожидание ответа...")
        data = sock.recv(4096)
        
        if data:
            response = json.loads(data.decode())
            print(f"✅ Получен ответ: {response}")
        else:
            print("❌ Нет ответа от сервера")
            
        sock.close()
        
    except ConnectionRefusedError:
        print("❌ Сервер не запущен или порт неверный!")
    except socket.timeout:
        print("❌ Таймаут - сервер не отвечает")
    except Exception as e:
        print(f"❌ Ошибка: {e}")

if __name__ == "__main__":
    test_server()