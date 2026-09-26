import sys
import os

sys.stdout.reconfigure(encoding='utf-8')

with open('server.py', 'r', encoding='utf-8') as f:
    code = f.read()

# Выполняем код
exec(code)
