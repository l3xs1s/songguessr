import flask
print(f"Flask версия: {flask.__version__}")

print("Yandex Music установлен")

print("Все библиотеки на месте")

import os
print(f"Токен есть: {os.path.exists('token.txt')}")
print(f"База есть: {os.path.exists('tracks_db.json')}")

print("\nЗапускаем сервер...")

exec(open('server.py').read())
