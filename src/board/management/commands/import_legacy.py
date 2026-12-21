"""Opt-in import of a reviewed export. Never connect to the legacy database."""

import csv

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.dateparse import parse_datetime

from board.models import KINDS, Account, Review, Subject


class Command(BaseCommand):
    help = "Validate reviewed CSV files. Use --apply to import into an empty database."

    def add_arguments(self, parser):
        parser.add_argument("subjects")
        parser.add_argument("reviews")
        parser.add_argument("--apply", action="store_true")

    @transaction.atomic
    def handle(self, subjects, reviews, apply=False, **kwargs):
        if Subject.objects.exists() or Account.objects.exists():
            raise CommandError("Use an empty target database")
        ids = {}
        with open(subjects, encoding="utf-8-sig", newline="") as f:
            for i, row in enumerate(csv.DictReader(f), 2):
                key = row["id"]
                name = " ".join(row["name"].split())
                if (
                    not key.isdecimal()
                    or int(key) <= 0
                    or key in ids
                    or row["kind"] not in KINDS
                    or not 2 <= len(name) <= 90
                ):
                    raise CommandError(f"Check subject row {i}")
                ids[key] = Subject.objects.create(name=name, kind=row["kind"])
        skipped = 0
        with open(reviews, encoding="utf-8-sig", newline="") as f:
            for i, row in enumerate(csv.DictReader(f), 2):
                judge = row["judge_id"]
                target = ids.get(row["judged_id"])
                score = float(row["score"])
                if (
                    not judge.isdecimal()
                    or not target
                    or not 0 <= score <= 4
                    or len(row["why"]) > 800
                ):
                    raise CommandError(f"Check review row {i}")
                if 1.5 <= score <= 2.5:
                    skipped += 1
                    continue
                # Anonymous legacy judgments shared ID 0. Keep them separate.
                identity = f"legacy:{int(judge)}" if int(judge) else f"legacy-anon:{i}"
                account, _ = Account.objects.get_or_create(identity=identity)
                review, created = Review.objects.get_or_create(
                    account=account,
                    subject=target,
                    defaults=dict(score=1 if score > 2.5 else -1, body=row["why"]),
                )
                if not created:
                    raise CommandError(
                        "Export only the latest judgment per registered judge and subject"
                    )
                date = parse_datetime(row["created"])
                if not date or date.utcoffset() is None:
                    raise CommandError(f"Include timezone for review row {i}")
                Review.objects.filter(pk=review.pk).update(updated=date)
        self.stdout.write(
            f"{len(ids)} subjects, {Review.objects.count()} votes, {skipped} neutral reviews skipped"
        )
        if not apply:
            transaction.set_rollback(True)
            self.stdout.write("Dry run. No rows committed.")
