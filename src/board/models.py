from django.db import models
from django.db.models.functions import Lower

KINDS = ("person", "business", "product", "place", "food", "culture", "other")


class Account(models.Model):
    identity = models.CharField(max_length=180, unique=True)
    email = models.EmailField(blank=True)
    avatar = models.URLField(max_length=2048, blank=True)
    saved = models.ManyToManyField("Subject")


class Subject(models.Model):
    name = models.CharField(max_length=90)
    member = models.OneToOneField(
        Account, on_delete=models.SET_NULL, null=True, related_name="profile"
    )
    show_avatar = models.BooleanField(default=False)
    audience = models.CharField(max_length=2, default="ww")
    italian = models.CharField(max_length=90, blank=True)
    kind = models.CharField(max_length=12)
    description = models.CharField(max_length=300, blank=True)
    icon = models.CharField(max_length=20, blank=True)
    created = models.DateTimeField(auto_now_add=True)
    owner = models.ForeignKey(Account, on_delete=models.SET_NULL, null=True)
    hidden = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(Lower("name"), "kind", name="unique_subject")
        ]


class Review(models.Model):
    account = models.ForeignKey(Account, on_delete=models.CASCADE)
    subject = models.ForeignKey(
        Subject, on_delete=models.CASCADE, related_name="reviews"
    )
    score = models.SmallIntegerField()
    body = models.CharField(max_length=800, blank=True)
    qualities = models.JSONField(default=dict)
    signed = models.BooleanField(default=False)
    updated = models.DateTimeField(auto_now=True)
    hidden = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["account", "subject"], name="single_vote"),
            models.CheckConstraint(
                condition=models.Q(score__in=[-1, 1]), name="binary_vote"
            ),
        ]


class Report(models.Model):
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    review = models.ForeignKey(Review, on_delete=models.CASCADE, null=True)
    reporter = models.ForeignKey(Account, on_delete=models.CASCADE)
    created = models.DateTimeField(auto_now_add=True)


class Response(models.Model):
    review = models.ForeignKey(
        Review, on_delete=models.CASCADE, related_name="responses"
    )
    account = models.ForeignKey(Account, on_delete=models.CASCADE)
    body = models.CharField(max_length=400, blank=True)
    reaction = models.SmallIntegerField(default=0)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["review", "account"], name="single_response"
            )
        ]


class Verdict(models.Model):
    subject = models.ForeignKey(
        Subject, on_delete=models.CASCADE, related_name="history"
    )
    created = models.DateTimeField(auto_now_add=True)
    net = models.IntegerField()
