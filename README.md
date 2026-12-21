# Universal Judgment

Review anything in English or Italian. Each subject has a public profile. Positive net votes enter **The Good**, negative scores enter **The Bad**, and new or tied subjects stay **Undecided**.

![Desktop rankings with fictional demo votes](preview/desktop.png)

[Portrait in Italian](preview/mobile-it.png) · [Landscape](preview/landscape.png)

## Run a local demo

Use Python 3.11 or 3.13 in a virtual environment and Node 24 with npm. Debian's system interpreter can stay in place. If venv is missing, install the matching Debian python3-venv package. Build the client once and serve it alongside the API.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
(cd site && npm ci && npm run build)
export UJ_DEV=1 SQLITE=1
python src/manage.py migrate
python src/manage.py seed_demo
python src/manage.py runserver
```

Open [localhost:8000](http://localhost:8000). The optional seed command creates fictional votes and reviews in an empty database. Omit it for a clean start. For live editing run npm run dev in site/ in a second terminal and visit localhost:5173. For OAuth use the built site on the configured origin.

## Architecture and scoring

* Django 5.2 serves a same-origin JSON API, database sessions, CSRF protection and a Vite build through WhiteNoise. React 19 and TypeScript replace Angular, Bower and Gulp. Fonts, icons and graphics ship locally.
* Accounts and subjects have separate identities. A profile about a person or business does not give anyone access to a login. Public reviews omit author identity. A browser guest uses a session account, lost on sign-in or cookie expiry. Guest votes remain public and do not transfer. Each account can change or withdraw one vote per subject. Resetting cookies can bypass guest limits.
* Score equals upvotes minus downvotes. Ties within each ranking use the larger matching vote count, then the lower subject ID. Periods count votes last updated in the rolling 7 or 30 days. Stars describe qualities and do not influence ranking. Subject details show lifetime counts and the 50 newest written or star reviews. Search covers both display names and the description. User content stays in its original language.
* GET /api/board accepts mode (rank, saved, latest, all), kind, period (week, month), q and limit (5–500 plus one lookahead). Send its csrf value as X-CSRFToken on JSON writes. POST /api/subjects takes name, kind and optional description. GET /api/subjects/1 returns a profile. POST there with action vote (score ±1, optional body and qualities), remove, save (boolean value) or report (optional review ID). POST /api/logout ends the session.

## PostgreSQL 15 and deployment

Confirm the server itself with `SHOW server_version;` in psql. Use a fresh database and dedicated role. Keep existing production tables and a tested backup until the new installation has been verified. In a clean service environment leave UJ_DEV and SQLITE unset. Supply these variables via your service manager, keeping secrets out of Git.

| Variable | Value |
|---|---|
| SECRET_KEY | Unique random Django secret |
| PUBLIC_ORIGIN | Exact HTTPS origin without a trailing slash |
| POSTGRES_DB, POSTGRES_USER, POSTGRES_PASSWORD | Database credentials |
| PGHOST, PGPORT | Default localhost and 5432 |
| FACEBOOK_ID, FACEBOOK_SECRET | Optional Facebook app credentials |
| INSTAGRAM_ID, INSTAGRAM_SECRET | Optional Instagram app credentials |
| META_VERSION | Graph version, defaults to v25.0 |

After building the frontend and installing Python dependencies, run the following from the repository root.

```sh
python src/manage.py migrate
python src/manage.py check --deploy
gunicorn --chdir src board.wsgi:application --bind 127.0.0.1:8000
```

Use a TLS reverse proxy preserving Host and forwarding the original HTTPS scheme to Gunicorn from a trusted address. Enforce HTTPS and HSTS at the edge, cap request sizes and rate-limit writes and login requests. Schedule clearsessions. Before public launch, configure abuse controls, staff the report queue, and establish consent, privacy, deletion, takedown and appeals procedures for personal profiles. The UI warns against private data and minors. It cannot verify consent or age.

Run `python src/manage.py moderate` to list reports. Inspect the content before using `moderate --hide ID` to hide a subject or review, or `moderate --dismiss ID` to clear reports for that target.

## Social login

Register the exact PUBLIC_ORIGIN plus /auth/facebook/callback and /auth/instagram/callback with Meta. Enable Facebook Login and Instagram API with Instagram Login respectively. Configure the relevant product IDs and secrets separately, complete applicable app review, register privacy and data deletion information, and test with approved accounts before opening access.

Facebook requests public_profile and email, reading ID, picture and email when available. Instagram uses instagram_business_basic for professional Business and Creator accounts. It reads ID and profile picture, without email. Accounts are keyed by provider and ID. Tokens are discarded after profile lookup. Unconfigured providers are disabled. The test suite mocks Meta and checks callback state and replay handling.

## Legacy data

The original code is available at [bd5880b](https://github.com/renasboy/universal-judgment/tree/bd5880b29c0c6094e7caf9b1cc24877135e16daf). The reference material remains in the original repository. Review legacy data before transfer. Use a separate target database. Export two UTF-8 CSVs with headers from a copy of the old database.

* subjects.csv from api_person with id,name,kind. Exclude ID 0, assign person, business, product, food, place, culture or other, and disambiguate duplicate names per category.
* reviews.csv from api_judgement with judge_id,judged_id,score,why,created. Use ISO timestamps with offsets, keep the latest vote per registered judge and subject, and include only reviewed targets. Judge 0 is treated as anonymous.

```sh
python src/manage.py import_legacy subjects.csv reviews.csv
# After checking counts, repeat against an empty target with --apply
```

The dry run rolls back rows. Old scores above 2.5 become positive and below 1.5 become negative. Neutral reviews, including their text, are skipped and counted. Keep the source archive. Old quality scores, Facebook identities, photos, slugs and credentials are excluded. Imported reviews are historical and cannot be claimed by signing in.

## Verification

Run `(cd src && python manage.py test)` with UJ_DEV=1 and a disposable PostgreSQL role allowed to create test databases. With both interpreters available, install tox 4 and run `tox` from the root to exercise the 3.11 and 3.13 matrix. Run `npm run build` inside site/ for strict type checking and production bundling.

The hand illustrations are original SVG components. Subject icons include [Twemoji](https://github.com/jdecked/twemoji) by Twitter and contributors under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Fonts are Anton and Manrope. Interface icons are Lucide.
