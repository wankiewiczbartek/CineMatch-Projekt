import csv
import re
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from movies.models import Genre, Movie

TITLE_WITH_YEAR = re.compile(r"^(?P<title>.+?)\s*\((?P<year>\d{4})\)\s*$")
TRAILING_ARTICLE = re.compile(r"^(?P<rest>.+), (?P<article>The|A|An)$")
NO_GENRES = "(no genres listed)"


def clean_title(raw_title):
    """'American President, The (1995)' -> ('The American President', 1995)."""
    match = TITLE_WITH_YEAR.match(raw_title.strip())
    if not match:
        return None, None
    title = match.group("title")
    article = TRAILING_ARTICLE.match(title)
    if article:
        title = f"{article.group('article')} {article.group('rest')}"
    return title[:200], int(match.group("year"))


class Command(BaseCommand):
    help = "Wczytuje filmy i gatunki ze zbioru MovieLens (movies.csv i links.csv)."

    def add_arguments(self, parser):
        parser.add_argument(
            "folder", nargs="?", default="data/ml-latest-small",
            help="Folder z plikami movies.csv i links.csv",
        )
        parser.add_argument("--limit", type=int, help="Wczytaj tylko tyle filmów (do testów)")

    @transaction.atomic
    def handle(self, *args, folder, limit=None, **options):
        folder = Path(folder)
        movies_csv = folder / "movies.csv"
        links_csv = folder / "links.csv"
        if not movies_csv.exists():
            raise CommandError(f"Nie znaleziono pliku {movies_csv}")

        tmdb_ids = {}
        if links_csv.exists():
            with open(links_csv, encoding="utf-8", newline="") as f:
                for row in csv.DictReader(f):
                    if row["tmdbId"]:
                        tmdb_ids[row["movieId"]] = int(row["tmdbId"])

        genres = {genre.name: genre for genre in Genre.objects.all()}
        created = skipped = 0

        with open(movies_csv, encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                if limit and created >= limit:
                    break
                title, year = clean_title(row["title"])
                if title is None:
                    skipped += 1
                    continue

                tmdb_id = tmdb_ids.get(row["movieId"])
                if tmdb_id:
                    movie, was_created = Movie.objects.get_or_create(
                        tmdb_id=tmdb_id, defaults={"title": title, "year": year}
                    )
                else:
                    movie, was_created = Movie.objects.get_or_create(
                        title=title, year=year, tmdb_id=None
                    )
                if not was_created:
                    continue

                movie_genres = []
                for name in row["genres"].split("|"):
                    if not name or name == NO_GENRES:
                        continue
                    if name not in genres:
                        genres[name] = Genre.objects.create(name=name)
                    movie_genres.append(genres[name])
                movie.genres.set(movie_genres)
                created += 1

        self.stdout.write(self.style.SUCCESS(
            f"Dodano filmów: {created}, pominięto (brak roku w tytule): {skipped}, "
            f"gatunków w bazie: {Genre.objects.count()}"
        ))