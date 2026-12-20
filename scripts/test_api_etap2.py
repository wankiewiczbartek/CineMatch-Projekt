"""Testy API z Etapu 2: gatunki i filmy.

Jak uruchomić:
  1. W pierwszym terminalu: python manage.py runserver
  2. W drugim terminalu (w folderze projektu): python scripts/test_api_etap2.py

Skrypt loguje się kontem administratora, wysyła prawdziwe zapytania HTTP do API,
porównuje kody odpowiedzi z oczekiwanymi i zapisuje raport do data/wyniki_testow_etap2.md.
Gatunek i film dodane w trakcie testów są na końcu usuwane.
"""
import getpass
import json
from datetime import datetime
from pathlib import Path

import requests

BASE_URL = "http://127.0.0.1:8000"
REPORT_PATH = Path(__file__).resolve().parent.parent / "data" / "wyniki_testow_etap2.md"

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


def shorten(data):
    """Skraca długie listy, żeby raport był czytelny."""
    if isinstance(data, list) and len(data) > 3:
        return data[:3], f"pokazano 3 z {len(data)} elementów"
    if isinstance(data, dict) and isinstance(data.get("results"), list) and len(data["results"]) > 2:
        short = dict(data)
        short["results"] = data["results"][:2]
        return short, f"pokazano 2 z {len(data['results'])} wyników na stronie"
    return data, None


def run(nr, description, session, method, path, expected, body=None, logged_in=True):
    headers = {}
    if method != "GET":
        headers["X-CSRFToken"] = session.cookies.get("csrftoken", "")
    response = session.request(method, BASE_URL + path, json=body, headers=headers)
    try:
        data = response.json()
    except ValueError:
        data = None
    passed = response.status_code == expected
    results.append({
        "nr": nr, "description": description, "method": method, "path": path,
        "body": body, "expected": expected, "status": response.status_code,
        "passed": passed, "data": data, "logged_in": logged_in,
    })
    mark = "OK  " if passed else "BŁĄD"
    print(f"[{mark}] {nr:>2}. {description}: {method} {path} -> {response.status_code} (oczekiwano {expected})")
    return data


def write_report():
    passed = sum(r["passed"] for r in results)
    lines = [
        "# Wyniki testów API – Etap 2 (gatunki i filmy)",
        "",
        f"Data: {datetime.now():%d.%m.%Y %H:%M}  ",
        f"Serwer: {BASE_URL}  ",
        f"Zaliczone: {passed} z {len(results)}",
        "",
        "| Nr | Test | Metoda | Adres | Zalogowany | Oczekiwany kod | Otrzymany kod | Wynik |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in results:
        lines.append(
            f"| {r['nr']} | {r['description']} | {r['method']} | `{r['path']}` | "
            f"{'admin' if r['logged_in'] else 'nie'} | {r['expected']} | {r['status']} | "
            f"{'OK' if r['passed'] else 'BŁĄD'} |"
        )
    lines.append("")
    for r in results:
        lines += ["", f"## {r['nr']}. {r['description']}", "", f"`{r['method']} {r['path']}` → **{r['status']}**", ""]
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


def main():
    admin = requests.Session()
    guest = requests.Session()
    username = input("Login administratora: ")
    password = getpass.getpass("Hasło (nie będzie widoczne podczas wpisywania): ")
    if not login(admin, username, password):
        print("Nie udało się zalogować. Sprawdź login i hasło oraz czy serwer działa.")
        return

    new_genre_id = new_movie_id = None
    try:
        # --- Gatunki ---
        genres = run(1, "Lista gatunków", admin, "GET", "/api/genres/", 200)
        drama_id = next(g["id"] for g in genres if g["name"] == "Drama")
        run(2, "Szczegóły gatunku", admin, "GET", f"/api/genres/{drama_id}/", 200)
        run(3, "Nieistniejący gatunek", admin, "GET", "/api/genres/999999/", 404)
        created = run(4, "Dodanie gatunku", admin, "POST", "/api/genres/", 201, {"name": "Biograficzny"})
        new_genre_id = created.get("id") if isinstance(created, dict) else None
        run(5, "Dodanie gatunku o istniejącej nazwie", admin, "POST", "/api/genres/", 400, {"name": "Drama"})
        run(6, "Dodanie gatunku bez nazwy", admin, "POST", "/api/genres/", 400, {"name": ""})
        run(7, "Dodanie gatunku bez logowania", guest, "POST", "/api/genres/", 403,
            {"name": "Test"}, logged_in=False)
        if new_genre_id:
            run(8, "Zmiana nazwy gatunku", admin, "PUT", f"/api/genres/{new_genre_id}/", 200, {"name": "Biografia"})
            run(9, "Usunięcie gatunku", admin, "DELETE", f"/api/genres/{new_genre_id}/", 204)
            new_genre_id = None

        # --- Filmy ---
        page = run(10, "Lista filmów (strona 1)", admin, "GET", "/api/movies/", 200)
        run(11, "Lista filmów (strona 2)", admin, "GET", "/api/movies/?page=2", 200)
        first = page["results"][0]
        run(12, "Szczegóły filmu", admin, "GET", f"/api/movies/{first['id']}/", 200)
        run(13, "Nieistniejący film", admin, "GET", "/api/movies/999999/", 404)

        movie = {
            "title": "Film testowy",
            "year": 2024,
            "description": "Film dodany podczas testów API.",
            "poster_url": "",
            "genre_ids": [drama_id],
        }
        created = run(14, "Dodanie filmu", admin, "POST", "/api/movies/", 201, movie)
        new_movie_id = created.get("id") if isinstance(created, dict) else None
        run(15, "Dodanie filmu z rokiem 1500", admin, "POST", "/api/movies/", 400, {**movie, "year": 1500})
        run(16, "Dodanie filmu z nieistniejącym gatunkiem", admin, "POST", "/api/movies/", 400,
            {**movie, "genre_ids": [999999]})
        run(17, "Dodanie filmu bez tytułu", admin, "POST", "/api/movies/", 400,
            {k: v for k, v in movie.items() if k != "title"})
        run(18, "Dodanie filmu z niepoprawnym adresem plakatu", admin, "POST", "/api/movies/", 400,
            {**movie, "poster_url": "abc"})
        taken_tmdb_id = next(m["tmdb_id"] for m in page["results"] if m["tmdb_id"])
        run(19, "Dodanie filmu z zajętym tmdb_id", admin, "POST", "/api/movies/", 400,
            {**movie, "tmdb_id": taken_tmdb_id})
        run(20, "Dodanie filmu bez logowania", guest, "POST", "/api/movies/", 403, movie, logged_in=False)
        if new_movie_id:
            path = f"/api/movies/{new_movie_id}/"
            run(21, "Pełna edycja filmu (PUT)", admin, "PUT", path, 200,
                {**movie, "title": "Film testowy – po edycji"})
            run(22, "Częściowa edycja filmu (PATCH)", admin, "PATCH", path, 200, {"year": 2025})
            run(23, "Usunięcie filmu bez logowania", guest, "DELETE", path, 403, logged_in=False)
            run(24, "Usunięcie filmu", admin, "DELETE", path, 204)
            run(25, "Odczyt usuniętego filmu", admin, "GET", path, 404)
            new_movie_id = None
    finally:
        # Sprzątanie, gdyby któryś test przerwał się w połowie.
        headers = {"X-CSRFToken": admin.cookies.get("csrftoken", "")}
        if new_genre_id:
            admin.delete(f"{BASE_URL}/api/genres/{new_genre_id}/", headers=headers)
        if new_movie_id:
            admin.delete(f"{BASE_URL}/api/movies/{new_movie_id}/", headers=headers)
        write_report()


if __name__ == "__main__":
    main()