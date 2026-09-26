import os
import json
import time
import random
from yandex_music import Client

TOKEN_FILE = "token.txt"
DB_FILE = "tracks_db.json"

def load_token():
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, 'r') as f:
            token = f.read().strip()
        return token
    return None

def update_database(target=1000):
    print(f" Цель: собрать {target} уникальных треков")

    token = load_token()
    if not token:
        print(" Токен не найден! Запусти test_yandex.py сначала")
        return False

    try:
        client = Client(token).init()
        print(" Авторизация успешна")
    except Exception as e:
        print(f" Ошибка авторизации: {e}")
        return False

    existing_tracks = {}
    if os.path.exists(DB_FILE):
        with open(DB_FILE, 'r', encoding='utf-8') as f:
            for t in json.load(f):
                existing_tracks[str(t['id'])] = t
        print(f" Уже есть: {len(existing_tracks)} треков")

    all_track_ids = set(existing_tracks.keys())
    new_count = 0

    try:
        print(" Загружаем главный чарт...")
        chart = client.chart()
        for item in chart.chart.tracks[:100]:
            all_track_ids.add(str(item.track.id))
        time.sleep(0.5)
    except Exception as e:
        print(f"️ Ошибка главного чарта: {e}")

    # 2. Западные исполнители (кроме удалённых)
    western_artists = [
        'Моргенштерн', 'Баста', 'Скриптонит', 'Eminem', 'Imagine Dragons',
        'Rammstein', 'Linkin Park', 'Nirvana', 'Metallica',
        'Red Hot Chili Peppers', 'AC/DC',
        'Michael Jackson'
    ]

    # 3. Русские исполнители (расширенный список)
    russian_artists = [
        'Дима Билан', 'Юлия Савичева', 't.A.T.u.', 'Quest Pistols',
        'Градусы', 'Звери', 'Miyagi & Эндшпиль', 'ANNA ASTI',
        'ARTIK & ASTI', 'MACAN', 'СПЛИН', 'LAZZY2WICE',
        'КИНО', 'Виктор Цой', 'МакSим', 'Чичерина', '7Б',
        'Ария', 'Кипелов', 'Сектор Газа', 'Свидетельство о смерти',
        'Ленинград', 'Смысловые галлюцинации', 'Пилот', 'Король и Шут',
        'Наутилус Помпилиус', 'Агата Кристи', 'ДДТ', 'Аквариум',
        'Машина времени', 'Чайф', 'Би-2', 'Земфира', 'Мельница',
        'Танцы минус'
    ]

    all_artists = western_artists + russian_artists

    for artist_name in all_artists:
        if len(all_track_ids) >= target:
            break
        try:
            print(f" Поиск треков исполнителя: {artist_name}...")
            search_result = client.search(artist_name, type_='artist')
            if search_result and search_result.artists and search_result.artists.results:
                artist = search_result.artists.results[0]
                artist_id = artist.id
                try:
                    if hasattr(client, 'artists_tracks'):
                        artist_tracks = client.artists_tracks(artist_id)
                    elif hasattr(client, 'artist_tracks'):
                        artist_tracks = client.artist_tracks(artist_id)
                    else:
                        print(f" Метод для получения треков артиста не найден")
                        continue

                    if artist_tracks:
                        tracks_to_add = artist_tracks[:50]
                        for track in tracks_to_add:
                            all_track_ids.add(str(track.id))
                        print(f"  Добавлено {len(tracks_to_add)} треков")
                    else:
                        print(f"   Нет треков у {artist_name}")
                    time.sleep(0.3)
                except Exception as e:
                    print(f"  Ошибка получения треков для {artist_name}: {e}")
            else:
                print(f"  Исполнитель {artist_name} не найден")
        except Exception as e:
            print(f" Ошибка при поиске {artist_name}: {e}")

    #  Поиск по популярным песням
    popular_songs = [
        # Западные хиты
        'Shape of You', 'Blinding Lights', 'Dance Monkey', 'Rockstar',
        'Bad Guy', 'Old Town Road', 'Senorita', 'Havana', 'Despacito',
        'Uptown Funk', 'Happy', 'Get Lucky', 'Radioactive', 'Believer',
        'Thunder', 'Heathens', 'Stressed Out', 'Ride', 'The Scientist',
        'Viva La Vida', 'Clocks', 'Yellow', 'Fix You', 'Paradise',
        'Something Just Like This', 'Hymn for the Weekend', 'Adventure of a Lifetime',
        'Counting Stars', 'Demons', 'Radioactive', 'It\'s My Life',
        'Livin\' on a Prayer', 'Bohemian Rhapsody', 'Stairway to Heaven',
        'Smells Like Teen Spirit', 'Enter Sandman', 'Back in Black',
        # Русские хиты
        'Я просто люблю тебя', 'Солнце', 'Нас не догонят', 'Я твоя не первая',
        'Градусы - Я всегда рядом', 'Звери - Районы-кварталы', 'Miyagi - Я не знаю',
        'ANNA ASTI - Хобби', 'ARTIK & ASTI - Под гипнозом', 'MACAN - Пополам',
        'СПЛИН - Выхода нет', 'LAZZY2WICE - Неон', 'КИНО - Группа крови',
        'Виктор Цой - Звезда по имени Солнце', 'МакSим - Знаешь ли ты',
        'Чичерина - Ту-лу-ла', '7Б - Молодые ветра', 'Ария - Штиль',
        'Кипелов - Я свободен', 'Сектор Газа - Лирика', 'Свидетельство о смерти - Белая ночь',
        'Ленинград - WWW', 'Смысловые галлюцинации - Вечно молодой',
        'Пилот - Шнурок', 'Король и Шут - Лесник', 'Наутилус Помпилиус - Скованные одной цепью',
        'Агата Кристи - Сказочная тайга', 'ДДТ - Что такое осень', 'Аквариум - Город золотой',
        'Машина времени - Поворот', 'Чайф - Не спеши', 'Би-2 - Полковнику никто не пишет',
        'Земфира - Искала', 'Мельница - Дороги', 'Танцы минус - Половинка'
    ]

    for song in popular_songs:
        if len(all_track_ids) >= target:
            break
        try:
            print(f" Поиск песни: {song}...")
            search_result = client.search(song, type_='track')
            if search_result and search_result.tracks and search_result.tracks.results:
                for track in search_result.tracks.results[:10]:
                    all_track_ids.add(str(track.id))
                print(f"   Добавлено {len(search_result.tracks.results[:10])} треков")
            time.sleep(0.3)
        except Exception as e:
            print(f"   Ошибка при поиске {song}: {e}")

    print(f" Найдено уникальных ID: {len(all_track_ids)}")

    # Обрабатываем треки
    for track_id in all_track_ids:
        if len(existing_tracks) >= target:
            break
        if str(track_id) in existing_tracks:
            continue

        try:
            track = client.tracks([track_id])[0]
            title = track.title
            artist = track.artists[0].name if track.artists else "Unknown"

            try:
                full = client.tracks([track_id])[0]
                play_count = getattr(full, 'play_count', random.randint(1000, 1000000))
            except:
                play_count = random.randint(1000, 1000000)

            existing_tracks[str(track_id)] = {
                'id': str(track_id),
                'title': title,
                'artist': artist,
                'play_count': play_count
            }
            new_count += 1
            print(f"  + {artist} - {title}")
            time.sleep(0.2)

        except Exception as e:
            print(f"Ошибка загрузки трека {track_id}: {e}")

    # Сохраняем
    tracks_list = list(existing_tracks.values())
    with open(DB_FILE, 'w', encoding='utf-8') as f:
        json.dump(tracks_list, f, ensure_ascii=False, indent=2)

    print(f"\n База обновлена!")
    print(f"Всего треков: {len(tracks_list)}")
    print(f"Добавлено: {new_count}")
    return True

if __name__ == "__main__":
    update_database(target=1000)
