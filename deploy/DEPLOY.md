# Deploying deal-radar on a small Linux server

Tested on Ubuntu 24.04 (a 1 GB RAM cloud VM is enough).

```bash
# 1. user and code
sudo useradd --system --create-home --home-dir /opt/deal-radar dealradar
sudo -u dealradar git clone https://github.com/eunjeong-lee8170/deal-radar.git /opt/deal-radar
cd /opt/deal-radar

# 2. Python environment (3.11+)
sudo -u dealradar python3 -m venv .venv
sudo -u dealradar .venv/bin/pip install -r requirements.txt

# 3. settings and secrets
sudo -u dealradar cp config.example.toml config.toml      # edit sources, watchlist, rules
sudo -u dealradar cp .env.example .env                    # add TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID
sudo chmod 600 .env

# 4. check once, then run as a service
sudo -u dealradar .venv/bin/python -m dealradar --once
sudo cp deploy/dealradar.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now dealradar
```

Logs: `journalctl -u dealradar -f` or `/opt/deal-radar/dealradar.log` (rotated at 5 MB, 3 files kept).
Secrets are masked in every log line.

Update: `cd /opt/deal-radar && sudo -u dealradar git pull && sudo systemctl restart dealradar`

Monitoring: set `HEALTHCHECK_URL` in `.env` to a free healthchecks.io check. deal-radar pings it after
every cycle, so you get an e-mail if the server or the process stops.
