import csv
import math
from pathlib import Path

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from activity.models import Rating
from movies.models import Movie

USERNAME_PREFIX = "movielens_"


class Command(BaseCommand):
    help = "Wczytuje oceny ze zbioru MovieLens (ratings.csv) do tabeli ocen."

    def add_arguments(self, parser):
        parser.add_argument(
            "folder", nargs="?", default="data/ml-latest-small",
            help="Folder z plikami ratings.csv i links.csv",
        )

    @transaction.atomic
    def handle(self, *args, folder, **options):
        folder = Path(folder)
        ratings_csv = folder / "ratings.csv"
        links_csv = folder / "links.csv"
        for path in (ratings_csv, links_csv):
            if not path.exists():
                raise CommandError(f"Nie znaleziono pliku {path}")

        # ID filmu w MovieLens -> ID filmu w naszej bazie (przez tmdb_id z links.csv).
        movie_by_tmdb = dict(Movie.objects.exclude(tmdb_id=None).values_list("tmdb_id", "id"))
        movie_ids = {}
        with open(links_csv, encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                if row["tmdbId"] and int(row["tmdbId"]) in movie_by_tmdb:
                    movie_ids[row["movieId"]] = movie_by_tmdb[int(row["tmdbId"])]

        users = {}
        ratings = []
        skipped = 0
        with open(ratings_csv, encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                movie_id = movie_ids.get(row["movieId"])
                if movie_id is None:
                    skipped += 1
                    continue
                user = users.get(row["userId"])
                if user is None:
                    user, created = User.objects.get_or_create(username=f"{USERNAME_PREFIX}{row['userId']}")
                    if created:
                        user.set_unusable_password()
                        user.save()
                    users[row["userId"]] = user
                # MovieLens ocenia w skali 0,5–5 co pół gwiazdki, a my w skali 1–5: zaokrąglamy w górę.
                score = math.ceil(float(row["rating"]))
                ratings.append(Rating(user=user, movie_id=movie_id, score=score))

        before = Rating.objects.count()
        Rating.objects.bulk_create(ratings, batch_size=5000, ignore_conflicts=True)
        added = Rating.objects.count() - before

        self.stdout.write(self.style.SUCCESS(
            f"Dodano ocen: {added}, użytkowników MovieLens: {len(users)}, "
            f"pominięto ocen filmów spoza bazy: {skipped}"
        ))