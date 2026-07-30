#!/usr/bin/env bash
set -Eeuo pipefail

APP_DIR=/opt/accounts-site
APP_USER=accounts
DB_NAME=accounts_db
DB_USER=accounts_user

if [[ $EUID -ne 0 ]]; then
  echo "Запустите от root"
  exit 1
fi

read -rp "GitHub URL репозитория: " REPO_URL
read -rsp "Пароль PostgreSQL для accounts_user: " DB_PASSWORD
echo

apt update
apt install -y python3 python3-pip python3-venv python3-dev build-essential libpq-dev \
  git nginx postgresql postgresql-contrib ufw certbot python3-certbot-nginx

id "$APP_USER" >/dev/null 2>&1 || useradd --system --create-home --shell /bin/bash "$APP_USER"
mkdir -p "$APP_DIR" "$APP_DIR/secrets"
chown -R "$APP_USER:www-data" "$APP_DIR"

sudo -u "$APP_USER" git clone "$REPO_URL" "$APP_DIR"
sudo -u "$APP_USER" python3 -m venv "$APP_DIR/venv"
sudo -u "$APP_USER" "$APP_DIR/venv/bin/pip" install --upgrade pip
sudo -u "$APP_USER" "$APP_DIR/venv/bin/pip" install -r "$APP_DIR/requirements.txt"

sudo -u postgres psql -v ON_ERROR_STOP=1 <<SQL
CREATE USER ${DB_USER} WITH PASSWORD '${DB_PASSWORD}';
CREATE DATABASE ${DB_NAME} OWNER ${DB_USER};
SQL

SECRET_KEY="$(openssl rand -hex 32)"
IMPORT_API_TOKEN="$(openssl rand -hex 32)"

cat > "$APP_DIR/.env" <<EOF
SECRET_KEY=${SECRET_KEY}
DATABASE_URL=postgresql+psycopg://${DB_USER}:${DB_PASSWORD}@127.0.0.1:5432/${DB_NAME}
GOOGLE_SERVICE_ACCOUNT_FILE=${APP_DIR}/secrets/service-account.json
IMPORT_API_TOKEN=${IMPORT_API_TOKEN}
SESSION_COOKIE_SECURE=0
EOF

chown "$APP_USER:www-data" "$APP_DIR/.env"
chmod 640 "$APP_DIR/.env"

cp "$APP_DIR/systemd/accounts-site.service" /etc/systemd/system/accounts-site.service
cp "$APP_DIR/nginx/accounts-site.conf" /etc/nginx/sites-available/accounts-site
ln -sfn /etc/nginx/sites-available/accounts-site /etc/nginx/sites-enabled/accounts-site
rm -f /etc/nginx/sites-enabled/default

systemctl daemon-reload
systemctl enable --now postgresql
sudo -u "$APP_USER" bash -lc "set -a; source '$APP_DIR/.env'; set +a; cd '$APP_DIR'; '$APP_DIR/venv/bin/flask' --app wsgi init-db"
systemctl enable --now accounts-site

nginx -t
systemctl enable --now nginx
systemctl reload nginx

ufw allow OpenSSH
ufw allow "Nginx Full"
ufw --force enable

echo "Создайте администратора:"
echo "sudo -u $APP_USER bash -lc \"set -a; source '$APP_DIR/.env'; set +a; cd '$APP_DIR'; '$APP_DIR/venv/bin/flask' --app wsgi create-admin\""
