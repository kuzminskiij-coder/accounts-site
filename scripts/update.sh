#!/usr/bin/env bash
set -Eeuo pipefail
cd /opt/accounts-site
sudo -u accounts git pull --ff-only
sudo -u accounts /opt/accounts-site/venv/bin/pip install -r requirements.txt
sudo -u accounts bash -lc "set -a; source /opt/accounts-site/.env; set +a; cd /opt/accounts-site; /opt/accounts-site/venv/bin/flask --app wsgi init-db"
systemctl restart accounts-site
systemctl reload nginx
