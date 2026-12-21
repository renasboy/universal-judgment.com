import json
import secrets
from collections import defaultdict
from datetime import timedelta
from statistics import mean

from django.conf import settings
from django.db import IntegrityError, models, transaction
from django.db.models import Count, F, Max, Q
from django.http import FileResponse, HttpResponse, JsonResponse
from django.middleware.csrf import get_token
from django.shortcuts import get_object_or_404, redirect
from django.utils.html import escape
from django.utils.text import slugify
from django.utils.timezone import now
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .auth import PROVIDERS, enabled
from .models import KINDS, Account, Report, Response, Review, Subject, Verdict


def path_for(s):
    return f"/profile/{s.pk}/{slugify(s.name) or 'profile'}"


def profile_page(request, pk, slug):
    s = get_object_or_404(Subject, pk=pk, hidden=False)
    if request.path != path_for(s):
        return redirect(path_for(s))
    html = (settings.ROOT / "site/dist/index.html").read_text()
    title = escape(s.name) + " · Universal Judgment"
    meta = f'<title>{title}</title><meta property="og:title" content="{title}"><meta name="description" content="{escape(s.description or s.name)}"><link rel="canonical" href="{settings.ORIGIN}{path_for(s)}">'
    return HttpResponse(html.replace("<title>Universal Judgment</title>", meta))


def sitemap(request):
    entries = "".join(
        f"<url><loc>{settings.ORIGIN}{path_for(s)}</loc></url>"
        for s in Subject.objects.filter(hidden=False).only("name").iterator()
    )
    return HttpResponse(
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{entries}</urlset>',
        content_type="application/xml",
    )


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
        .select_related("member")
        .annotate(
            up=Count("reviews", filter=valid & Q(reviews__score=1)),
            down=Count("reviews", filter=valid & Q(reviews__score=-1)),
            latest=Max("reviews__updated", filter=valid),
        )
        .annotate(net=F("up") - F("down"))
    )


def identity(s):
    return dict(
        name=s.name,
        path=path_for(s),
        photo=s.member.avatar if s.show_avatar and s.member_id else "",
    )


def summary(s):
    return identity(s) | {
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
    if mode == "recommended":
        lang = "it" if params.get("lang") == "it" else "en"
        qs = (
            qs.filter(audience__in=[lang, "ww"])
            .annotate(local=models.Case(models.When(audience=lang, then=1), default=0))
            .order_by("-local", F("latest").desc(nulls_last=True), "id")
        )
    elif mode == "popular":
        qs = qs.annotate(total=F("up") + F("down")).order_by("-total", "id")
    elif mode == "latest":
        qs = qs.filter(latest__isnull=False).order_by("-latest", "id")
    else:
        qs = qs.order_by("-created", "id")
    try:
        limit = max(5, min(500, int(params.get("limit", 10))))
    except ValueError:
        return bad()

    def rows(items):
        return [summary(s) for s in items[: limit + 1]]

    me = ranked().filter(member=user).first() if user else None
    data = {
        "me": summary(me) if me else None,
        "updates": list(
            me.reviews.filter(hidden=False)
            .exclude(account=user)
            .order_by("-updated")
            .values("score", "updated")[:5]
        )
        if me
        else [],
        "csrf": get_token(request),
        "providers": [k for k in PROVIDERS if enabled(k)],
        "provider": user.identity.split(":")[0] if user else "guest",
        "avatar": user.avatar if user else "",
    }
    if mode in ("saved", "latest", "all", "recommended", "popular") or query:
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
    personal = data.get("personal") is True
    if personal and (kind != "person" or user.identity.split(":")[0] not in PROVIDERS):
        return bad()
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
                name=name,
                kind=kind,
                description=desc,
                owner=user,
                audience=data.get("audience")
                if data.get("audience") in ("en", "it")
                else "ww",
                member=user if personal else None,
                show_avatar=personal and data.get("photo") is True,
            )
    except IntegrityError:
        return JsonResponse({"error": "duplicate"}, status=409)
    return JsonResponse({"id": s.pk, "path": path_for(s)}, status=201)


def discussion(r, user):
    responses = list(r.responses.all())
    mine = next(
        (x for x in responses if x.account_id == getattr(user, "pk", None)), None
    )
    return dict(
        **serialize(r),
        likes=sum(x.reaction == 1 for x in responses),
        dislikes=sum(x.reaction == -1 for x in responses),
        reaction=mine.reaction if mine else 0,
        replies=[
            dict(body=x.body, mine=x == mine, updated=x.updated)
            for x in responses
            if x.body
        ],
    )


def serialize(r):
    profile = getattr(r.account, "profile", None) if r.signed else None
    return dict(
        signed=r.signed,
        author=identity(profile) if profile and not profile.hidden else None,
        id=r.id,
        score=r.score,
        body=r.body,
        qualities=r.qualities,
        updated=r.updated,
    )


@never_cache
@require_http_methods(["GET", "POST"])
def detail(request, pk):
    s = get_object_or_404(ranked(), pk=pk)
    user = actor(request, request.method == "POST")
    if request.method == "POST":
        data = payload(request)
        action = data.get("action")
        if action in ("reply", "react"):
            rid = data.get("review")
            if type(rid) != int:
                return bad()
            review = get_object_or_404(s.reviews, pk=rid, hidden=False)
            if action == "reply":
                body = field(data, "body")
                if not isinstance(data.get("body"), str) or len(body) > 400:
                    return bad()
                defaults = {"body": body}
            else:
                value = data.get("value")
                if type(value) != int or value not in (-1, 0, 1):
                    return bad()
                defaults = {"reaction": value}
            Response.objects.update_or_create(
                account=user, review=review, defaults=defaults
            )
        elif action == "save":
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
                    k
                    not in (
                        "quality",
                        "trust",
                        "value",
                        "service",
                        "respect",
                        "appearance",
                        "intelligence",
                        "honesty",
                        "professionalism",
                        "sensitivity",
                    )
                    or type(v) != int
                    or v not in range(1, 6)
                    for k, v in qualities.items()
                )
            ):
                return bad()
            Review.objects.update_or_create(
                subject=s,
                account=user,
                defaults=dict(
                    score=score,
                    body=body,
                    qualities=qualities,
                    signed=data.get("signed") is True
                    and Subject.objects.filter(member=user, hidden=False).exists(),
                ),
            )
        else:
            return bad()
        before = s.net
        s = ranked().get(pk=pk)
        if action in ("vote", "remove") and before != s.net:
            Verdict.objects.create(subject=s, net=s.net)
    reviews = s.reviews.filter(hidden=False).select_related("account__profile__member")
    values = defaultdict(list)
    totals = []
    for ratings in (
        reviews.exclude(qualities={}).values_list("qualities", flat=True).iterator()
    ):
        for key, value in ratings.items():
            values[key].append(value)
        totals.append(mean(ratings.values()))
    # Stored stars are 1–5. The legacy scale starts at zero.
    rating = round(mean(totals) - 1, 2) if totals else None
    mine = reviews.filter(account=user).first() if user else None
    return JsonResponse(
        dict(
            **summary(s),
            averages={k: round(mean(v) - 1, 2) for k, v in values.items()},
            rating=rating,
            detailed=len(totals),
            saved=bool(user and user.saved.filter(pk=pk).exists()),
            mine=serialize(mine) if mine else None,
            history=list(s.history.order_by("-pk").values("net", "created")[:12]),
            reviews=[
                discussion(r, user)
                for r in reviews.exclude(body="", qualities={})
                .prefetch_related("responses")
                .order_by("-updated")[:50]
            ],
        )
    )


@require_POST
def unpublish(request):
    user = actor(request)
    if not user:
        return bad()
    with transaction.atomic():
        Subject.objects.filter(member=user).update(
            hidden=True, member=None, show_avatar=False
        )
        user.review_set.update(signed=False)
    return JsonResponse({"ok": True})


@require_POST
def logout(request):
    request.session.flush()
    return JsonResponse({"ok": True})
