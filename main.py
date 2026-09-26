import os
import json
from yandex_music import Client

TOKEN_FILE = "token.txt"

def get_token():
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, 'r') as f:
            token = f.read().strip()
        try:
            client = Client(token).init()
            print(" Токен загружен из файла")
            return token, client
        except Exception as e:
            print(f"️Токен не работает: {e}")
            os.remove(TOKEN_FILE)

    print(" Получаем новый токен...")
    temp_client = Client()

    def show_code(code):
        print("\n" + "="*60)
        print(f" Откройте ссылку: {code.verification_url}")
        print(f" Введите код: {code.user_code}")
        print("="*60 + "\n")
        input(" После подтверждения нажмите Enter...")

    token = temp_client.device_auth(on_code=show_code).access_token

    with open(TOKEN_FILE, 'w') as f:
        f.write(token)

    client = Client(token).init()
    print(" Новый токен получен и сохранен!")
    return token, client

def get_chart_tracks(client, limit=20):
    print(f"\n Загружаем топ-{limit} треков из чарта...")

    chart = client.chart()
    tracks_data = chart.chart.tracks[:limit]

    tracks = []
    for item in tracks_data:
        track = item.track
        track_id = track.id
        title = track.title
        artist = track.artists[0].name if track.artists else "Unknown"

        try:
            full_track = client.tracks([track_id])[0]
            play_count = getattr(full_track, 'play_count', 0)
        except:
            play_count = 0

        tracks.append({
            'id': track_id,
            'title': title,
            'artist': artist,
            'play_count': play_count
        })

        print(f"  {artist} — {title} (прослушиваний: {play_count})")

    return tracks

def get_track_download_info(client, track_id):

    try:
        info = client.tracks_download_info(track_id)

        if info and len(info) > 0:
            download_info = info[0]
            direct_link = download_info.get('downloadInfoUrl')
            return direct_link
        else:
            print(" Нет доступных форматов для скачивания")
            return None
    except Exception as e:
        print(f" Ошибка получения ссылки: {e}")
        return None

def test_download(client, track_id):

    print(f"\n Получаем ссылку для трека {track_id}...")


    try:
        info = client.tracks_download_info(track_id)
        if info:
            track = client.tracks([track_id])[0]
            temp_file = f"temp_{track_id}.mp3"
            track.download(temp_file, codec='mp3', bitrate_in_kbps=192)

            if os.path.exists(temp_file) and os.path.getsize(temp_file) > 0:
                print(f" Успешно скачан фрагмент! Размер: {os.path.getsize(temp_file)} байт")
                print(f" Файл сохранен как {temp_file}")

                with open(temp_file, 'rb') as f:
                    header = f.read(3)
                    if header == b'ID3' or header.startswith(b'\xff\xfb'):
                        print(" Файл похож на MP3")
                    else:
                        print(f"Заголовок файла: {header.hex()}")

                return True
            else:
                print(" Файл не скачался или пустой")
                return False
    except Exception as e:
        print(f"Ошибка тестового скачивания: {e}")
        import traceback
        traceback.print_exc()
        return False



def main():
    print(" Тестирование доступа к Яндекс Музыке")
    print("-" * 40)
    token, client = get_token()
    tracks = get_chart_tracks(client, limit=10)
    if not tracks:
        print(" Не удалось получить треки")
        return
    with open('tracks_info.json', 'w', encoding='utf-8') as f:
        json.dump(tracks, f, ensure_ascii=False, indent=2)
    print(f"\n Информация о треках сохранена в tracks_info.json")

    first_track = tracks[0]
    print(f"\n Тестируем скачивание: {first_track['artist']} — {first_track['title']}")

    success = test_download(client, first_track['id'])

    if success:
        print("\n Всё работает! Трек можно получать по ссылке.")
    else:
        print("\n Что-то пошло не так. Давайте проверим альтернативные способы.")

        try:
            print("\n Пробуем альтернативный метод...")
            info = client.tracks_download_info(first_track['id'])
            if info:
                print(f" Доступная информация: {info[0].keys()}")
                for item in info:
                    print(f"  Формат: {item.get('codec')} - Битрейт: {item.get('bitrate_in_kbps')}")
                    if 'downloadInfoUrl' in item:
                        print(f"  Ссылка: {item['downloadInfoUrl']}")
        except Exception as e:
            print(f"❌ Ошибка: {e}")

if __name__ == "__main__":
    main()
