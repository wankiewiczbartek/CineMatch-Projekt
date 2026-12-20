"""Testy API z Etapu 2: rejestracja, logowanie i uprawnienia.

Jak uruchomić:
  1. W pierwszym terminalu: python manage.py runserver
  2. W drugim terminalu, w folderze projektu: python scripts/test_api_etap2_auth.py

Skrypt wysyła prawdziwe zapytania HTTP do API, porównuje kody odpowiedzi z oczekiwanymi
i zapisuje raport do data/wyniki_testow_etap2_auth.md.
Na czas testów zakłada konto testowe o losowej nazwie (zostaje w bazie, można je usunąć w panelu admina).
"""
import json
import uuid
from datetime import datetime
from pathlib import Path

import requests

BASE_URL = "http://127.0.0.1:8000"
REPORT_PATH = Path(__file__).resolve().parent.parent / "data" / "wyniki_testow_etap2_auth.md"
PASSWORD = "FilmyTest2026!"

results = []


def run(nr, description, session, method, path, expected, body=None, logged_in=False):
    headers = {}
    if method != "GET":
        headers["X-CSRFToken"] = session.cookies.get("csrftoken", "")
    response = session.request(method, BASE_URL + path, json=body, headers=headers)
    try:
        data = response.json()
    except ValueError:
        data = None
    passed = response.status_code == expected
    shown_body = {**body, "password": "***"} if body and "password" in body else body
    results.append({
        "nr": nr, "description": description, "method": method, "path": path,
        "body": shown_body, "expected": expected, "status": response.status_code,
        "passed": passed, "data": data, "logged_in": logged_in,
    })
    mark = "OK  " if passed else "BŁĄD"
    print(f"[{mark}] {nr:>2}. {description}: {method} {path} -> {response.status_code} (oczekiwano {expected})")
    return data


def write_report():
    passed = sum(r["passed"] for r in results)
    lines = [
        "# Wyniki testów API – Etap 2 (rejestracja, logowanie, uprawnienia)",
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
            f"{'tak' if r['logged_in'] else 'nie'} | {r['expected']} | {r['status']} | "
            f"{'OK' if r['passed'] else 'BŁĄD'} |"
        )
    lines.append("")
    for r in results:
        lines += ["", f"## {r['nr']}. {r['description']}", "", f"`{r['method']} {r['path']}` → **{r['status']}**", ""]
        if r["body"] is not None:
            lines += ["Żądanie:", "```json", json.dumps(r["body"], ensure_ascii=False, indent=2), "```"]
        if r["data"] is None:
            lines.append("Odpowiedź: pusta (brak treści)")
        else:
            lines += ["Odpowiedź:", "```json", json.dumps(r["data"], ensure_ascii=False, indent=2), "```"]
    REPORT_PATH.parent.mkdir(exist_ok=True)
    REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nZaliczone: {passed} z {len(results)}. Raport zapisany w: {REPORT_PATH}")


def main():
    username = f"tester_{uuid.uuid4().hex[:6]}"
    user = requests.Session()
    guest = requests.Session()
    try:
        # Bez logowania
        run(1, "Dane zalogowanego bez logowania", guest, "GET", "/api/auth/me/", 403)
        run(2, "Wylogowanie bez logowania", guest, "POST", "/api/auth/logout/", 403)

        # Rejestracja
        run(3, "Rejestracja ze słabym hasłem", guest, "POST", "/api/auth/register/", 400,
            {"username": username, "email": "tester@example.com", "password": "123"})
        run(4, "Rejestracja z niepoprawnym e-mailem", guest, "POST", "/api/auth/register/", 400,
            {"username": username, "email": "abc", "password": PASSWORD})
        run(5, "Rejestracja bez nazwy użytkownika", guest, "POST", "/api/auth/register/", 400,
            {"email": "tester@example.com", "password": PASSWORD})
        run(6, "Rejestracja", user, "POST", "/api/auth/register/", 201,
            {"username": username, "email": "tester@example.com", "password": PASSWORD})
        run(7, "Dane zalogowanego po rejestracji", user, "GET", "/api/auth/me/", 200, logged_in=True)
        run(8, "Rejestracja z zajętą nazwą", guest, "POST", "/api/auth/register/", 400,
            {"username": username, "email": "inny@example.com", "password": PASSWORD})

        # Uprawnienia użytkownika
        run(9, "Dodanie gatunku przez zwykłego użytkownika", user, "POST", "/api/genres/", 403,
            {"name": "Test"}, logged_in=True)
        run(10, "Wylogowanie", user, "POST", "/api/auth/logout/", 204, logged_in=True)
        run(11, "Dane zalogowanego po wylogowaniu", user, "GET", "/api/auth/me/", 403)

        # Logowanie
        run(12, "Logowanie ze złym hasłem", guest, "POST", "/api/auth/login/", 400,
            {"username": username, "password": "zlehaslo"})
        run(13, "Logowanie bez hasła", guest, "POST", "/api/auth/login/", 400, {"username": username})
        run(14, "Logowanie", user, "POST", "/api/auth/login/", 200,
            {"username": username, "password": PASSWORD})
        run(15, "Dane zalogowanego po logowaniu", user, "GET", "/api/auth/me/", 200, logged_in=True)
    finally:
        write_report()


if __name__ == "__main__":
    main()
