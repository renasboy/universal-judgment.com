# Apache 2.4 on Debian

Keep Apache on 80/443. It serves the compiled assets and sends remaining requests to Gunicorn on loopback. Django handles the homepage, profile metadata, sitemap, API and OAuth callbacks. This setup uses neither mod_wsgi nor a Node server. Other Apache virtual hosts can stay in place.

## Prepare the service

Use a dedicated hostname and existing TLS certificate. Substitute your domain for judgment.example.org in the configuration, certificate paths and PUBLIC_ORIGIN. If the hostname is already configured, merge the proxy and asset directives into its existing HTTPS virtual host. Keep your existing certificate renewal rules. Avoid duplicate virtual hosts and remove conflicting catch-all redirects, rewrites or WSGIScriptAlias directives only from this site.

Check current bindings and modules. If port 8000 is occupied, change the port in the service, both Apache proxy directives and the checks below.

```bash
sudo apache2ctl -S
sudo ss -ltnp
sudo a2enmod proxy proxy_http headers ssl
```

Use a dedicated system user named judgment. Place the checkout under /srv/universal-judgment and keep it owned by a deployment user. Allow judgment to read the application and virtual environment. Allow www-data to traverse the parent directories and read site/dist/assets. Keep secrets outside the checkout. Use a fresh PostgreSQL database owned by the application role.

```bash
sudo adduser --system --group --no-create-home judgment
cd /srv/universal-judgment
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
nvm install
(cd site && npm ci && npm run build)
# First installation only. Preserve an existing environment file.
sudo install -m 600 -o root -g root deploy/example.env /etc/universal-judgment.env
.venv/bin/python -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())'
sudoedit /etc/universal-judgment.env
```

Set SECRET_KEY to the generated value and fill in the database settings before proceeding. Leave UJ_DEV and SQLITE unset. The service manager reads the root-only environment file. Use systemd-run for migrations with the same configuration.

```bash
sudo install -m 644 deploy/universal-judgment.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemd-run --wait --pipe --collect --uid=judgment \
  -p EnvironmentFile=/etc/universal-judgment.env \
  /srv/universal-judgment/.venv/bin/python /srv/universal-judgment/src/manage.py migrate
sudo systemctl enable --now universal-judgment
sudo systemctl status universal-judgment --no-pager
curl -fsS -o /dev/null -w '%{http_code}\\n' -H 'Host: judgment.example.org' -H 'X-Forwarded-Proto: https' http://127.0.0.1:8000/api/board
```

## Activate the proxy

For a new hostname, edit a copy of the supplied virtual host first. For an existing hostname, skip the install and a2ensite commands and edit only its existing configuration. Back up the current virtual host before editing.

```bash
sudo install -m 644 deploy/universal-judgment.conf /etc/apache2/sites-available/
sudoedit /etc/apache2/sites-available/universal-judgment.conf
sudo a2ensite universal-judgment
sudo apache2ctl configtest && sudo systemctl reload apache2
curl -fsS -o /dev/null -w '%{http_code}\\n' https://judgment.example.org/api/board
curl -fsS https://judgment.example.org/sitemap.xml | head -c 200
```

Expect HTTP 200 on both API checks. Verify CSS and JavaScript load, submit a test vote over HTTPS and check both login callbacks. Gunicorn accepts the HTTPS scheme from localhost. Do not expose port 8000 externally. Configure rate limits and monitoring before public traffic. For a 502, inspect sudo journalctl -u universal-judgment and the virtual host error log. To roll back, restore the previous virtual host or disable the new site, run configtest and reload Apache.
