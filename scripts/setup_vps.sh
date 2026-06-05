#!/usr/bin/env bash
# setup_vps.sh — run once as root (or with sudo) on a fresh Ubuntu 22.04/24.04 VPS.
# Usage: sudo bash scripts/setup_vps.sh yourdomain.com
set -euo pipefail

DOMAIN="${1:?Usage: $0 <yourdomain.com>}"
APP_USER="assistant"
APP_DIR="/home/$APP_USER/personal-assistant"

# ── System packages ──────────────────────────────────────────────────────────
apt-get update -q
apt-get install -y -q git nginx certbot python3-certbot-nginx ufw

# Node.js 20
curl -fsSL https://deb.nodesource.com/setup_20.x | bash -
apt-get install -y -q nodejs

# ── Non-root user ─────────────────────────────────────────────────────────────
if ! id "$APP_USER" &>/dev/null; then
    adduser --disabled-password --gecos "" "$APP_USER"
fi

# ── uv (Python package manager) ───────────────────────────────────────────────
if ! sudo -u "$APP_USER" bash -c 'command -v uv' &>/dev/null; then
    sudo -u "$APP_USER" bash -c 'curl -LsSf https://astral.sh/uv/install.sh | sh'
fi

# ── Firewall ──────────────────────────────────────────────────────────────────
ufw allow OpenSSH
ufw allow 'Nginx Full'
ufw --force enable

# ── Clone / update repo ───────────────────────────────────────────────────────
if [ ! -d "$APP_DIR/.git" ]; then
    sudo -u "$APP_USER" git clone https://github.com/thiagojmlins/personal-assistant.git "$APP_DIR"
else
    sudo -u "$APP_USER" git -C "$APP_DIR" pull
fi

# ── Python + Node deps ────────────────────────────────────────────────────────
sudo -u "$APP_USER" bash -c "cd $APP_DIR && ~/.local/bin/uv sync"
sudo -u "$APP_USER" bash -c "cd $APP_DIR/bridge && npm install --omit=dev"

# ── Runtime directories ───────────────────────────────────────────────────────
sudo -u "$APP_USER" mkdir -p "$APP_DIR/data" "$APP_DIR/uploads" "$APP_DIR/credentials"

# ── .env placeholder ─────────────────────────────────────────────────────────
if [ ! -f "$APP_DIR/.env" ]; then
    sudo -u "$APP_USER" cp "$APP_DIR/.env.example" "$APP_DIR/.env"
    echo ""
    echo "⚠  Edit $APP_DIR/.env before starting the service."
    echo "   Generate a strong API key with: openssl rand -hex 32"
fi

# ── nginx ─────────────────────────────────────────────────────────────────────
NGINX_CONF="/etc/nginx/sites-available/assistant"
sed "s/yourdomain.com/$DOMAIN/g" "$APP_DIR/scripts/nginx-assistant.conf" > "$NGINX_CONF"
ln -sf "$NGINX_CONF" /etc/nginx/sites-enabled/assistant
rm -f /etc/nginx/sites-enabled/default
nginx -t && systemctl reload nginx

# ── TLS certificate ───────────────────────────────────────────────────────────
certbot --nginx -d "$DOMAIN" --non-interactive --agree-tos -m "admin@$DOMAIN" || \
    echo "⚠  Certbot failed — check DNS A record and retry: certbot --nginx -d $DOMAIN"

# ── systemd units ─────────────────────────────────────────────────────────────
for unit in personal-assistant whatsapp-bridge; do
    SRC="$APP_DIR/scripts/$unit.service"
    DST="/etc/systemd/system/$unit.service"
    sed "s|/home/assistant|/home/$APP_USER|g" "$SRC" > "$DST"
done

systemctl daemon-reload
systemctl enable personal-assistant whatsapp-bridge

echo ""
echo "✔  Setup complete."
echo ""
echo "Next steps:"
echo "  1. Fill in $APP_DIR/.env (API_KEY, OPENAI_API_KEY, coordinates, etc.)"
echo "  2. Copy credentials/google_credentials.json and token.json from your laptop:"
echo "     scp credentials/*.json $APP_USER@$DOMAIN:$APP_DIR/credentials/"
echo "  3. Scan WhatsApp QR (once):"
echo "     sudo -u $APP_USER bash -c 'cd $APP_DIR/bridge && node index.js'"
echo "  4. Start services:"
echo "     sudo systemctl start whatsapp-bridge personal-assistant"
echo "  5. Check logs:"
echo "     journalctl -u personal-assistant -f"
