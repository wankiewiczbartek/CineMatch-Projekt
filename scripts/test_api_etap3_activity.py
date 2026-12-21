"""Testy API z Etapu 3: oceny i listy filmów (obejrzane / do obejrzenia).

Jak uruchomić:
  1. W pierwszym terminalu: python manage.py runserver
  2. W drugim terminalu: python scripts/test_api_etap3_activity.py

Skrypt zakłada dwa konta testowe o losowych nazwach, wysyła prawdziwe zapytania HTTP do API,
porównuje kody odpowiedzi z oczekiwanymi i zapisuje raport do data/wyniki_testow_etap3_activity.md.
Oceny i wpisy na listach dodane w trakcie testów są na końcu usuwane.
"""
import json
import uuid
from datetime import datetime
from pathlib import Path

import requests

BASE_URL = "http://127.0.0.1:8000"
REPORT_PATH = Path(__file__).resolve().parent.parent / "data" / "wyniki_testow_etap3_activity.md"
PASSWORD = "FilmyTest2026!"

results = []


def send(session, method, path, body=None):
    headers = {}
    if method != "GET":
        headers["X-CSRFToken"] = session.cookies.get("csrftoken", "")
    return session.request(method, BASE_URL + path, json=body, headers=headers)


def run(nr, description, session, method, path, expected, body=None, who="A"):
    response = send(session, method, path, body)
    try:
        data = response.json()
    except ValueError:
        data = None
    passed = response.status_code == expected
    results.append({
        "nr": nr, "description": description, "method": method, "path": path,
        "body": body, "expected": expected, "status": response.status_code,
        "passed": passed, "data": data, "who": who,
    })
    mark = "OK  " if passed else "BŁĄD"
    print(f"[{mark}] {nr:>2}. {description}: {method} {path} -> {response.status_code} (oczekiwano {expected})")
    return data


def register(session):
    username = f"tester_{uuid.uuid4().hex[:6]}"
    response = send(session, "POST", "/api/auth/register/",
                    {"username": username, "email": "tester@example.com", "password": PASSWORD})
    return response.status_code == 201


def shorten(data):
    if isinstance(data, dict) and isinstance(data.get("results"), list) and len(data["results"]) > 2:
        short = dict(data)
        short["results"] = data["results"][:2]
        return short, f"pokazano 2 z {len(data['results'])} wyników na stronie"
    return data, None


def write_report():
    passed = sum(r["passed"] for r in results)
    lines = [
        "# Wyniki testów API – Etap 3 (oceny i listy filmów)",
        "",
        f"Data: {datetime.now():%d.%m.%Y %H:%M}  ",
        f"Serwer: {BASE_URL}  ",
        f"Zaliczone: {passed} z {len(results)}",
        "",
        "Użytkownik A wystawia oceny i prowadzi listę, użytkownik B próbuje dostać się do wpisów A.",
        "",
        "| Nr | Test | Metoda | Adres | Kto | Oczekiwany kod | Otrzymany kod | Wynik |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in results:
        lines.append(
            f"| {r['nr']} | {r['description']} | {r['method']} | `{r['path']}` | {r['who']} | "
            f"{r['expected']} | {r['status']} | {'OK' if r['passed'] else 'BŁĄD'} |"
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
    guest = requests.Session()
    user_a = requests.Session()
    user_b = requests.Session()
    if not (register(user_a) and register(user_b)):
        print("Nie udało się założyć kont testowych. Sprawdź, czy serwer działa.")
        return

    movies = send(guest, "GET", "/api/movies/").json()["results"]
    movie_1, movie_2 = movies[0]["id"], movies[1]["id"]
    rating_path = f"/api/movies/{movie_1}/rating/"
    entry_1 = entry_2 = None

    try:
        # Bez logowania
        run(1, "Moje oceny bez logowania", guest, "GET", "/api/me/ratings/", 403, who="gość")
        run(2, "Ocena filmu bez logowania", guest, "PUT", rating_path, 403, {"score": 4}, who="gość")
        run(3, "Moja lista bez logowania", guest, "GET", "/api/me/watchlist/", 403, who="gość")

        # Oceny
        run(4, "Wystawienie oceny", user_a, "PUT", rating_path, 201, {"score": 4})
        run(5, "Zmiana oceny (ten sam film)", user_a, "PUT", rating_path, 200, {"score": 5})
        run(6, "Ocena 6 (poza skalą 1–5)", user_a, "PUT", rating_path, 400, {"score": 6})
        run(7, "Ocena 0 (poza skalą 1–5)", user_a, "PUT", rating_path, 400, {"score": 0})
        run(8, "Ocena bez wartości", user_a, "PUT", rating_path, 400, {})
        run(9, "Ocena nieistniejącego filmu", user_a, "PUT", "/api/movies/999999/rating/", 404, {"score": 3})
        run(10, "Średnia ocen w szczegółach filmu", guest, "GET", f"/api/movies/{movie_1}/", 200, who="gość")
        run(11, "Moje oceny", user_a, "GET", "/api/me/ratings/", 200)
        run(12, "Moje oceny od najwyższej", user_a, "GET", "/api/me/ratings/?ordering=-score", 200)

        # Lista filmów
        created = run(13, "Dodanie filmu do listy (do obejrzenia)", user_a, "POST", "/api/me/watchlist/", 201,
                      {"movie": movie_1, "status": "planned"})
        entry_1 = created.get("id") if isinstance(created, dict) else None
        run(14, "Ponowne dodanie tego samego filmu", user_a, "POST", "/api/me/watchlist/", 409,
            {"movie": movie_1, "status": "planned"})
        run(15, "Dodanie z niepoprawnym statusem", user_a, "POST", "/api/me/watchlist/", 400,
            {"movie": movie_2, "status": "abc"})
        run(16, "Dodanie nieistniejącego filmu", user_a, "POST", "/api/me/watchlist/", 400,
            {"movie": 999999, "status": "planned"})
        created = run(17, "Dodanie drugiego filmu (obejrzany)", user_a, "POST", "/api/me/watchlist/", 201,
                      {"movie": movie_2, "status": "watched"})
        entry_2 = created.get("id") if isinstance(created, dict) else None
        run(18, "Moja lista", user_a, "GET", "/api/me/watchlist/", 200)
        run(19, "Moja lista – tylko do obejrzenia", user_a, "GET", "/api/me/watchlist/?status=planned", 200)
        if entry_1:
            path = f"/api/me/watchlist/{entry_1}/"
            run(20, "Zmiana statusu na obejrzany", user_a, "PATCH", path, 200, {"status": "watched"})
            run(21, "Podgląd cudzego wpisu", user_b, "GET", path, 404, who="B")
            run(22, "Usunięcie cudzego wpisu", user_b, "DELETE", path, 404, who="B")
            run(23, "Lista innego użytkownika jest pusta", user_b, "GET", "/api/me/watchlist/", 200, who="B")
            run(24, "Usunięcie wpisu z listy", user_a, "DELETE", path, 204)
            entry_1 = None

        # Usuwanie oceny
        run(25, "Usunięcie oceny", user_a, "DELETE", rating_path, 204)
        run(26, "Ponowne usunięcie oceny", user_a, "DELETE", rating_path, 404)
    finally:
        for entry in (entry_1, entry_2):
            if entry:
                send(user_a, "DELETE", f"/api/me/watchlist/{entry}/")
        send(user_a, "DELETE", rating_path)
        write_report()


if __name__ == "__main__":
    main()
