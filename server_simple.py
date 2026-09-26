from flask import Flask, send_from_directory, send_file, jsonify
import os

app = Flask(__name__)


@app.route('/')
def index():
    return "Сервер работает <a href='/game'>Перейти к игре</a>"

@app.route('/game')
def game():

    try:
        return send_from_directory('static', 'index.html')
    except:

        try:
            return send_file('index.html')
        except:
            return "Ошибка: index.html не найден"

@app.route('/api/test')
def test():
    return jsonify({'status': 'ok', 'message': 'API работает!'})

if __name__ == '__main__':
    print("=" * 50)
    print(" ЗАПУСК ПРОСТОГО СЕРВЕРА")
    print(" http://localhost:5000")
    print("=" * 50)


    app.run(debug=True, host='127.0.0.1', port=5000, use_reloader=False)
