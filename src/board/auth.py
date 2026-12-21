import os
import secrets
import time
from urllib.parse import urlencode

import httpx
from django.conf import settings
from django.shortcuts import redirect
from django.views.decorators.http import require_GET

from .models import Account

VERSION = os.getenv("META_VERSION", "v25.0")
PROVIDERS = {
    "facebook": (
        f"https://www.facebook.com/{VERSION}/dialog/oauth",
        f"https://graph.facebook.com/{VERSION}/oauth/access_token",
        "public_profile,email",
        "id,email,picture",
    ),
    "instagram": (
        "https://www.instagram.com/oauth/authorize",
        "https://api.instagram.com/oauth/access_token",
        "instagram_business_basic",
        "id,profile_picture_url",
    ),
}


def enabled(provider):
    return provider in PROVIDERS and all(
        os.getenv(provider.upper() + key) for key in ("_ID", "_SECRET")
    )


@require_GET
def oauth(request, provider, callback=False):
    if not enabled(provider):
        return redirect("/?login=failed")
    authorize, token, scope, fields = PROVIDERS[provider]
    params = dict(
        client_id=os.environ[provider.upper() + "_ID"],
        redirect_uri=f"{settings.ORIGIN}/auth/{provider}/callback",
    )
    if not callback:
        state = secrets.token_urlsafe(32)
        request.session["oauth"] = [provider, state, time.time()]
        return redirect(
            authorize
            + "?"
            + urlencode(dict(**params, state=state, response_type="code", scope=scope))
        )
    saved = request.session.pop("oauth", None)
    if (
        not saved
        or saved[0] != provider
        or saved[1] != request.GET.get("state")
        or time.time() - saved[2] > 600
        or not request.GET.get("code")
    ):
        return redirect("/?login=failed")
    params.update(
        code=request.GET["code"],
        client_secret=os.environ[provider.upper() + "_SECRET"],
        grant_type="authorization_code",
    )
    try:
        with httpx.Client(timeout=10) as client:
            response = (
                client.post(token, files={k: (None, v) for k, v in params.items()})
                if provider == "instagram"
                else client.post(token, data=params)
            )
            access = response.raise_for_status().json()["access_token"]
            profile = (
                client.get(
                    f"https://graph.{provider}.com/{VERSION}/me",
                    params={"fields": fields},
                    headers={"Authorization": "Bearer " + access},
                )
                .raise_for_status()
                .json()
            )
            avatar = profile.get("profile_picture_url") or profile.get(
                "picture", {}
            ).get("data", {}).get("url", "")
            identity = f"{provider}:{profile['id']}"
    except (httpx.HTTPError, ValueError, TypeError, KeyError, AttributeError):
        return redirect("/?login=failed")
    user, _ = Account.objects.update_or_create(
        identity=identity,
        defaults={
            "email": profile.get("email") or "",
            "avatar": avatar if avatar.startswith("https://") else "",
        },
    )
    request.session.flush()
    request.session["account"] = user.id
    return redirect("/")
