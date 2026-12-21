"""Testy API z Etapu 3: CRUD, wyszukiwanie i filtrowanie, rankingi, walidacja i kody błędów.

Jak uruchomić:
  1. W pierwszym terminalu: python manage.py runserver
  2. W drugim terminalu (w folderze projektu): python scripts/test_api_etap3.py

Wymaga wczytanych danych: python manage.py load_movielens oraz python manage.py load_movielens_ratings.
Oprócz kodu HTTP skrypt sprawdza też treść odpowiedzi (np. czy filtr zwrócił tylko pasujące filmy).
Raport zapisuje do data/wyniki_testow_etap3.md. Gatunek i film dodane w testach są na końcu usuwane.
"""
import getpass
import json
from datetime import datetime
from pathlib import Path

import requests

BASE_URL = "http://127.0.0.1:8000"
REPORT_PATH = Path(__file__).resolve().parent.parent / "data" / "wyniki_testow_etap3.md"
TEST_TMDB_ID = 999999999  # tmdb_id, którego nie ma w MovieLens

results = []


def login(session, username, password):
    """Logowanie przez panel admina: tak samo jak w przeglądarce (sesja + token CSRF)."""
    session.get(f"{BASE_URL}/admin/login/")
    session.post(
        f"{BASE_URL}/admin/login/?next=/admin/",
        data={
            "username": username,
            "password": password,
            "csrfmiddlewaretoken": session.cookies.get("csrftoken", ""),
        },
        headers={"Referer": f"{BASE_URL}/admin/login/"},
    )
    return "sessionid" in session.cookies


def items(data):
    """Lista filmów z odpowiedzi ze stronicowaniem."""
    return data.get("results", []) if isinstance(data, dict) else []


def run(nr, section, description, session, method, path, expected, body=None, logged_in=True,
        check=None, check_text=None):
    """Wysyła zapytanie, porównuje kod HTTP i (opcjonalnie) sprawdza treść odpowiedzi.

    check: funkcja dostająca JSON odpowiedzi; zwraca None, gdy wszystko się zgadza, albo opis problemu.
    """
    headers = {}
    if method != "GET":
        headers["X-CSRFToken"] = session.cookies.get("csrftoken", "")
    response = session.request(method, BASE_URL + path, json=body, headers=headers)
    try:
        data = response.json()
    except ValueError:
        data = None
    problem = None
    if response.status_code != expected:
        problem = f"kod {response.status_code} zamiast {expected}"
    elif check is not None:
        problem = check(data)
    results.append({
        "nr": nr, "section": section, "description": description, "method": method, "path": path,
        "body": body, "expected": expected, "status": response.status_code, "passed": problem is None,
        "problem": problem, "check_text": check_text, "data": data, "logged_in": logged_in,
    })
    mark = "OK  " if problem is None else "BŁĄD"
    extra = f" – {problem}" if problem else ""
    print(f"[{mark}] {nr:>2}. {description}: {method} {path} -> {response.status_code}{extra}")
    return data


def shorten(data):
    """Skraca długie listy, żeby raport był czytelny."""
    if isinstance(data, list) and len(data) > 3:
        return data[:3], f"pokazano 3 z {len(data)} elementów"
    if isinstance(data, dict) and isinstance(data.get("results"), list) and len(data["results"]) > 2:
        short = dict(data)
        short["results"] = data["results"][:2]
        return short, f"pokazano 2 z {len(data['results'])} wyników na stronie"
    return data, None


def write_report():
    passed = sum(r["passed"] for r in results)
    lines = [
        "# Wyniki testów API – Etap 3 (gatunki i filmy)",
        "",
        f"Data: {datetime.now():%d.%m.%Y %H:%M}  ",
        f"Serwer: {BASE_URL}  ",
        f"Zaliczone: {passed} z {len(results)}",
        "",
        "| Nr | Część | Test | Metoda | Adres | Zalogowany | Oczekiwany kod | Otrzymany kod | Sprawdzenie treści | Wynik |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in results:
        lines.append(
            f"| {r['nr']} | {r['section']} | {r['description']} | {r['method']} | `{r['path']}` | "
            f"{'admin' if r['logged_in'] else 'nie'} | {r['expected']} | {r['status']} | "
            f"{r['check_text'] or '–'} | {'OK' if r['passed'] else 'BŁĄD: ' + r['problem']} |"
        )
    lines.append("")
    for r in results:
        lines += ["", f"## {r['nr']}. {r['description']}", "", f"`{r['method']} {r['path']}` → **{r['status']}**", ""]
        if r["check_text"]:
            lines += [f"Sprawdzenie treści: {r['check_text']}", ""]
        if r["body"] is not None:
            lines += ["Żądanie:", "```json", json.dumps(r["body"], ensure_ascii=False, indent=2), "```"]
        data, note = shorten(r["data"])
        if r["data"] is None:
            lines.append("Odpowiedź: pusta (brak treści)")
        else:
            lines += [f"Odpowiedź{f' ({note})' if note else ''}:", "```json",
                      json.dumps(data, ensure_ascii=False, indent=2), "```"]
    REPORT_PATH.parent.mkdir(exist_ok=True)
    REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nZaliczone: {passed} z {len(results)}. Raport zapisany w: {REPORT_PATH}")


# --- Funkcje sprawdzające treść odpowiedzi -------------------------------------------------------

def all_movies(condition, text):
    def check(data):
        movies = items(data)
        if not movies:
            return "pusta lista wyników"
        wrong = [m["title"] for m in movies if not condition(m)]
        return f"{text}: {wrong[:3]}" if wrong else None
    return check


def sorted_by(key, descending=True):
    def check(data):
        values = [m[key] for m in items(data)]
        if not values:
            return "pusta lista wyników"
        ok = values == sorted(values, reverse=descending)
        return None if ok else f"wyniki nie są posortowane po {key}"
    return check


def both(*checks):
    def check(data):
        for single in checks:
            problem = single(data)
            if problem:
                return problem
        return None
    return check


def main():
    admin = requests.Session()
    guest = requests.Session()
    username = input("Login administratora: ")
    password = getpass.getpass("Hasło (nie będzie widoczne podczas wpisywania): ")
    if not login(admin, username, password):
        print("Nie udało się zalogować. Sprawdź login i hasło oraz czy serwer działa.")
        return

    genres = requests.get(f"{BASE_URL}/api/genres/").json()
    drama_id = next(g["id"] for g in genres if g["name"] == "Drama")
    toy_story = requests.get(f"{BASE_URL}/api/movies/?search=toy story&ordering=year").json()["results"][0]

    new_movie_id = new_genre_id = None
    try:
        # --- CRUD filmów ---
        crud = "CRUD"
        movie = {
            "title": "Film testowy",
            "year": 2024,
            "description": "Film dodany podczas testów API.",
            "poster_url": "",
            "tmdb_id": TEST_TMDB_ID,
            "genre_ids": [drama_id],
        }
        created = run(1, crud, "Dodanie filmu", admin, "POST", "/api/movies/", 201, movie,
                      check=lambda d: None if d.get("title") == "Film testowy" else "inny tytuł w odpowiedzi",
                      check_text="odpowiedź zawiera dodany film")
        new_movie_id = created.get("id") if isinstance(created, dict) else None
        path = f"/api/movies/{new_movie_id}/"
        run(2, crud, "Pobranie filmu", admin, "GET", path, 200,
            check=lambda d: None if d.get("year") == 2024 else "inne dane filmu",
            check_text="dane zgodne z dodanym filmem")
        run(3, crud, "Pełna edycja filmu (PUT)", admin, "PUT", path, 200,
            {**movie, "title": "Film testowy – po edycji"},
            check=lambda d: None if d.get("title") == "Film testowy – po edycji" else "tytuł się nie zmienił",
            check_text="tytuł zmieniony")
        run(4, crud, "Częściowa edycja filmu (PATCH)", admin, "PATCH", path, 200, {"year": 2025},
            check=lambda d: None if d.get("year") == 2025 and d.get("title") == "Film testowy – po edycji"
            else "rok się nie zmienił albo zmieniło się inne pole",
            check_text="zmieniony tylko rok")
        run(5, crud, "Edycja filmu z jego własnym tmdb_id", admin, "PATCH", path, 200, {"tmdb_id": TEST_TMDB_ID},
            check_text="film nie koliduje sam ze sobą")
        run(6, crud, "Usunięcie filmu", admin, "DELETE", path, 204)
        run(7, crud, "Pobranie usuniętego filmu", admin, "GET", path, 404)
        new_movie_id = None

        # --- CRUD gatunków (w tym PATCH) ---
        created = run(8, crud, "Dodanie gatunku", admin, "POST", "/api/genres/", 201, {"name": "Biograficzny"})
        new_genre_id = created.get("id") if isinstance(created, dict) else None
        genre_path = f"/api/genres/{new_genre_id}/"
        run(9, crud, "Zmiana nazwy gatunku (PUT)", admin, "PUT", genre_path, 200, {"name": "Biografia"})
        run(10, crud, "Częściowa zmiana gatunku (PATCH)", admin, "PATCH", genre_path, 200, {"name": "Biografie"},
            check=lambda d: None if d.get("name") == "Biografie" else "nazwa się nie zmieniła",
            check_text="nazwa zmieniona")
        run(11, crud, "Usunięcie gatunku", admin, "DELETE", genre_path, 204)
        new_genre_id = None

        # --- Wyszukiwanie, filtrowanie i sortowanie ---
        search = "Wyszukiwanie"
        run(12, search, "Wyszukiwanie po tytule", guest, "GET", "/api/movies/?search=toy story", 200,
            logged_in=False,
            check=all_movies(lambda m: "toy story" in m["title"].lower(), "tytuły bez szukanej frazy"),
            check_text="każdy tytuł zawiera „toy story”")
        run(13, search, "Filtr po gatunku", guest, "GET", f"/api/movies/?genre={drama_id}", 200, logged_in=False,
            check=all_movies(lambda m: any(g["id"] == drama_id for g in m["genres"]), "filmy bez gatunku Drama"),
            check_text="każdy film ma gatunek Drama")
        run(14, search, "Filtr po roku", guest, "GET", "/api/movies/?year=1995", 200, logged_in=False,
            check=all_movies(lambda m: m["year"] == 1995, "filmy z innego roku"),
            check_text="każdy film jest z 1995 roku")
        run(15, search, "Filtr po zakresie lat", guest, "GET", "/api/movies/?year__gte=2010&year__lte=2012", 200,
            logged_in=False,
            check=all_movies(lambda m: 2010 <= m["year"] <= 2012, "filmy spoza zakresu"),
            check_text="każdy film jest z lat 2010–2012")
        run(16, search, "Sortowanie od najnowszych", guest, "GET", "/api/movies/?ordering=-year", 200,
            logged_in=False, check=sorted_by("year"), check_text="lata malejąco")
        run(17, search, "Wyszukiwanie, filtr i sortowanie razem", guest, "GET",
            f"/api/movies/?search=story&genre={drama_id}&ordering=-year", 200, logged_in=False,
            check=both(all_movies(lambda m: "story" in m["title"].lower()
                                  and any(g["id"] == drama_id for g in m["genres"]), "filmy niepasujące"),
                       sorted_by("year")),
            check_text="tytuł zawiera „story”, gatunek Drama, lata malejąco")

        # --- Logika biznesowa: rankingi ---
        ranking = "Rankingi"
        run(18, ranking, "Najwyżej oceniane", guest, "GET", "/api/movies/top-rated/", 200, logged_in=False,
            check=both(all_movies(lambda m: m["ratings_count"] >= 10, "filmy z mniej niż 10 ocenami"),
                       sorted_by("avg_rating")),
            check_text="co najmniej 10 ocen, średnia malejąco")
        run(19, ranking, "Najwyżej oceniane, co najmniej 100 ocen", guest, "GET",
            "/api/movies/top-rated/?min_ratings=100", 200, logged_in=False,
            check=both(all_movies(lambda m: m["ratings_count"] >= 100, "filmy z mniej niż 100 ocenami"),
                       sorted_by("avg_rating")),
            check_text="co najmniej 100 ocen, średnia malejąco")
        run(20, ranking, "Najwyżej oceniane dramaty", guest, "GET", f"/api/movies/top-rated/?genre={drama_id}", 200,
            logged_in=False,
            check=both(all_movies(lambda m: any(g["id"] == drama_id for g in m["genres"])
                                  and m["ratings_count"] >= 10, "filmy niepasujące"),
                       sorted_by("avg_rating")),
            check_text="tylko dramaty, co najmniej 10 ocen, średnia malejąco")
        run(21, ranking, "Najpopularniejsze", guest, "GET", "/api/movies/popular/", 200, logged_in=False,
            check=both(all_movies(lambda m: m["ratings_count"] >= 1, "filmy bez ocen"), sorted_by("ratings_count")),
            check_text="liczba ocen malejąco")

        # --- Walidacja i kody błędów ---
        errors = "Błędy"
        run(22, errors, "Nieprawidłowy parametr min_ratings", guest, "GET", "/api/movies/top-rated/?min_ratings=0",
            400, logged_in=False)
        run(23, errors, "Nieprawidłowy filtr gatunku", guest, "GET", "/api/movies/?genre=abc", 400, logged_in=False)
        run(24, errors, "Dodanie filmu z rokiem 1500", admin, "POST", "/api/movies/", 400,
            {**movie, "year": 1500, "tmdb_id": None})
        run(25, errors, "Dodanie gatunku o istniejącej nazwie", admin, "POST", "/api/genres/", 409, {"name": "Drama"})
        run(26, errors, "Dodanie gatunku o tej samej nazwie małymi literami", admin, "POST", "/api/genres/", 409,
            {"name": "drama"})
        run(27, errors, "Dodanie filmu z zajętym tmdb_id", admin, "POST", "/api/movies/", 409,
            {**movie, "tmdb_id": toy_story["tmdb_id"]})
        run(28, errors, "Dodanie filmu bez logowania", guest, "POST", "/api/movies/", 403, movie, logged_in=False)
        run(29, errors, "Nieistniejący film", guest, "GET", "/api/movies/999999/", 404, logged_in=False)
    finally:
        # Sprzątanie, gdyby któryś test przerwał się w połowie.
        headers = {"X-CSRFToken": admin.cookies.get("csrftoken", "")}
        if new_movie_id:
            admin.delete(f"{BASE_URL}/api/movies/{new_movie_id}/", headers=headers)
        if new_genre_id:
            admin.delete(f"{BASE_URL}/api/genres/{new_genre_id}/", headers=headers)
        write_report()


if __name__ == "__main__":
    main()
