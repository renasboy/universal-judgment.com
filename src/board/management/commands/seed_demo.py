from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from board.models import Account, Review, Subject

DATA = [
    (
        "Neapolitan pizza",
        "Pizza napoletana",
        "food",
        "pizza",
        1248,
        93,
        "A blistered crust and just enough basil.",
    ),
    (
        "Slow Wi-Fi",
        "Wi-Fi lento",
        "other",
        "wifi",
        72,
        1130,
        "Even a short video keeps buffering.",
    ),
    (
        "The northern lights",
        "Aurora boreale",
        "place",
        "sky",
        1032,
        52,
        "Worth the cold and the late night.",
    ),
    (
        "Monday mornings",
        "Lunedì mattina",
        "other",
        "clock",
        153,
        1071,
        "I need a weekend after the weekend.",
    ),
    ("Espresso", "", "food", "coffee", 985, 109, "Small cup, big flavor."),
    ("Traffic jams", "Ingorghi", "other", "car", 32, 900, "An hour to go two blocks."),
    (
        "Studio Ghibli",
        "",
        "business",
        "film",
        815,
        31,
        "Beautiful stories to grow up with.",
    ),
    (
        "Unskippable ads",
        "Pubblicità non saltabili",
        "other",
        "ad",
        84,
        828,
        "Too many interruptions.",
    ),
    (
        "Vinyl records",
        "Dischi in vinile",
        "product",
        "disc",
        768,
        97,
        "I love reading the liner notes.",
    ),
    (
        "Lost luggage",
        "Bagagli smarriti",
        "other",
        "bag",
        12,
        608,
        "Three days without a suitcase.",
    ),
    (
        "Leonardo da Vinci",
        "",
        "person",
        "brush",
        602,
        23,
        "The sketches are extraordinary.",
    ),
    ("Cold fries", "Patatine fredde", "food", "fries", 56, 542, "No crunch left."),
    (
        "Live concerts",
        "Concerti dal vivo",
        "culture",
        "mic",
        492,
        30,
        "Nothing beats a live band.",
    ),
    (
        "Rainy days",
        "Giornate di pioggia",
        "other",
        "rain",
        210,
        210,
        "Perfect weather for a book.",
    ),
]


class Command(BaseCommand):
    help = "Populate a fresh development database with fictional votes."

    @transaction.atomic
    def handle(self, *args, **kwargs):
        if Subject.objects.exists() or Account.objects.exists():
            raise CommandError("Use an empty demo database.")
        users = Account.objects.bulk_create(
            [Account(identity=f"demo:{i}") for i in range(1400)]
        )
        for name, it, kind, icon, up, down, body in DATA:
            subject = Subject.objects.create(
                name=name,
                italian=it,
                kind=kind,
                icon=icon,
                audience="it" if icon in ("pizza", "coffee", "brush") else "ww",
            )
            Review.objects.bulk_create(
                [
                    Review(
                        subject=subject,
                        account=users[i],
                        score=1 if i < up else -1,
                        qualities={"intelligence": 5, "professionalism": 4}
                        if kind == "person" and i < 5
                        else {},
                        body=body if i == (0 if up >= down else up) else "",
                    )
                    for i in range(up + down)
                ]
            )
