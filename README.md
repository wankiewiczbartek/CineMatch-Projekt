# CineMatch

Aplikacja webowa do katalogowania i rekomendowania filmów (Django + Django REST Framework + Bootstrap).

## Instalacja i uruchomienie

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py makemigrations movies
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Po uruchomieniu dostępne są:

- aplikacja: http://127.0.0.1:8000/
- dokumentacja API (Swagger UI): http://127.0.0.1:8000/api/docs/
- panel administratora: http://127.0.0.1:8000/admin/