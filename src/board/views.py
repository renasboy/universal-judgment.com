import json
import secrets
from datetime import timedelta

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Count, F, Max, Q
from django.http import FileResponse, JsonResponse
from django.middleware.csrf import get_token
from django.shortcuts import get_object_or_404
from django.utils.timezone import now
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .auth import PROVIDERS, enabled
from .models import KINDS, Account, Report, Review, Subject


def index(request):
    return FileResponse(
        open(settings.ROOT / "site/dist/index.html", "rb"), content_type="text/html"
    )


def actor(request, create=False):
    user = Account.objects.filter(pk=request.session.get("account")).first()
    if not user and create:
        user = Account.objects.create(identity="guest:" + secrets.token_hex(24))
        request.session["account"] = user.pk
    return user


def payload(request):
    try:
        data = json.loads(request.body)
        if isinstance(data, dict):
            return data
    except ValueError:
        pass
    return {}


def field(data, key):
    value = data.get(key)
    return value.strip() if isinstance(value, str) and "\x00" not in value else ""


def bad():
    return JsonResponse({"error": "invalid"}, status=400)


def ranked(days=None):
    valid = Q(reviews__hidden=False)
    if days:
        valid &= Q(reviews__updated__gte=now() - timedelta(days=days))
    return (
        Subject.objects.filter(hidden=False)
        .annotate(
            up=Count("reviews", filter=valid & Q(reviews__score=1)),
            down=Count("reviews", filter=valid & Q(reviews__score=-1)),
            latest=Max("reviews__updated", filter=valid),
        )
        .annotate(net=F("up") - F("down"))
    )


def summary(s):
    return {
        k: getattr(s, k)
        for k in (
            "id",
            "name",
            "italian",
            "kind",
            "icon",
            "description",
            "up",
            "down",
            "net",
        )
    }


@never_cache
@require_GET
def board(request):
    user = actor(request)
    params = request.GET
    days = {"week": 7, "month": 30}.get(params.get("period"))
    qs = ranked(days)
    if days:
        qs = qs.filter(latest__isnull=False)
    if kind := params.get("kind"):
        qs = qs.filter(kind=kind)
    if query := params.get("q", "").strip()[:90]:
        qs = qs.filter(
            Q(name__icontains=query)
            | Q(italian__icontains=query)
            | Q(description__icontains=query)
        )
    mode = params.get("mode")
    if mode == "saved":
        qs = qs.filter(pk__in=user.saved.all()) if user else qs.none()
    if mode == "latest":
        qs = qs.filter(latest__isnull=False).order_by("-latest", "id")
    else:
        qs = qs.order_by("-created", "id")
    try:
        limit = max(5, min(500, int(params.get("limit", 10))))
    except ValueError:
        return bad()

    def rows(items):
        return [summary(s) for s in items[: limit + 1]]

    data = {
        "csrf": get_token(request),
        "providers": [k for k in PROVIDERS if enabled(k)],
        "provider": user.identity.split(":")[0] if user else "guest",
        "avatar": user.avatar if user else "",
    }
    if mode in ("saved", "latest", "all") or query:
        data["items"] = rows(qs)
    else:
        data["good"] = rows(qs.filter(net__gt=0).order_by("-net", "-up", "id"))
        data["bad"] = rows(qs.filter(net__lt=0).order_by("net", "-down", "id"))
        data["neutral"] = rows(qs.filter(net=0))
    return JsonResponse(data)


@require_POST
def create(request):
    data = payload(request)
    name, kind, desc = [field(data, k) for k in ("name", "kind", "description")]
    name = " ".join(name.split())
    if not 2 <= len(name) <= 90 or kind not in KINDS or len(desc) > 300:
        return bad()
    user = actor(request, True)
    if (
        Subject.objects.filter(
            owner=user, created__gte=now() - timedelta(hours=1)
        ).count()
        >= 10
    ):
        return JsonResponse({"error": "limit"}, status=429)
    try:
        with transaction.atomic():
            s = Subject.objects.create(
                name=name, kind=kind, description=desc, owner=user
            )
    except IntegrityError:
        return JsonResponse({"error": "duplicate"}, status=409)
    return JsonResponse({"id": s.pk}, status=201)


def serialize(r):
    return dict(
        id=r.id, score=r.score, body=r.body, qualities=r.qualities, updated=r.updated
    )


@never_cache
@require_http_methods(["GET", "POST"])
def detail(request, pk):
    s = get_object_or_404(ranked(), pk=pk)
    user = actor(request, request.method == "POST")
    if request.method == "POST":
        data = payload(request)
        action = data.get("action")
        if action == "save":
            if type(data.get("value")) != bool:
                return bad()
            (user.saved.add if data["value"] else user.saved.remove)(s)
        elif action == "report":
            rid = data.get("review")
            if rid is not None and type(rid) != int:
                return bad()
            review = get_object_or_404(s.reviews, pk=rid) if rid is not None else None
            Report.objects.get_or_create(subject=s, review=review, reporter=user)
        elif action == "remove":
            s.reviews.filter(account=user, hidden=False).delete()
        elif action == "vote":
            score = data.get("score")
            qualities = data.get("qualities", {})
            body = field(data, "body")
            if (
                type(score) != int
                or score not in (-1, 1)
                or len(body) > 800
                or not isinstance(qualities, dict)
                or any(
                    k not in ("quality", "trust", "value", "service", "respect")
                    or type(v) != int
                    or v not in range(1, 6)
                    for k, v in qualities.items()
                )
            ):
                return bad()
            Review.objects.update_or_create(
                subject=s,
                account=user,
                defaults=dict(score=score, body=body, qualities=qualities),
            )
        else:
            return bad()
        s = ranked().get(pk=pk)
    reviews = s.reviews.filter(hidden=False)
    mine = reviews.filter(account=user).first() if user else None
    return JsonResponse(
        dict(
            **summary(s),
            saved=bool(user and user.saved.filter(pk=pk).exists()),
            mine=serialize(mine) if mine else None,
            reviews=[
                serialize(r)
                for r in reviews.exclude(body="", qualities={}).order_by("-updated")[
                    :50
                ]
            ],
        )
    )


@require_POST
def logout(request):
    request.session.flush()
    return JsonResponse({"ok": True})
