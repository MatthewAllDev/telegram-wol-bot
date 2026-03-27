# Telegram Wake-on-LAN Bot

Python 3.11 Telegram bot to wake devices on a local network via Wake-on-LAN, with admin management, device status scanning, and i18n (EN/RU).

## Features
1. Wake devices via WoL.
2. Admin panel for managing devices/users.
3. Per-user device access control.
4. Background network scan (arp-scan or scapy) to update ONLINE/OFFLINE.
5. SQLite (async SQLAlchemy 2.0).
6. Docker + docker-compose support.

## Requirements
1. Python 3.11
2. Telegram bot token
3. Network permissions for ARP scan (root or NET_RAW)

## Configuration
Copy `.env.example` to `.env` and fill values.

Environment variables:
1. `BOT_TOKEN` – Telegram bot token (required)
2. `SUPERADMINS` – comma-separated TG IDs allowed to manage devices and admins
3. `SCAN_INTERVAL` – scan interval in seconds (default: 30)
4. `SCAN_CIDR` – subnet for scapy scan, e.g. `192.168.1.0/24`
5. `DATABASE_PATH` – SQLite file path (default: `./data/bot.db` locally, `/data/bot.db` in container)
6. `LOG_PATH` – log file path (default: `./logs/bot.log` locally, `/logs/bot.log` in container)
7. `LOG_MAX_BYTES` – max log file size before rotation (default: 10MB)
8. `LOG_BACKUP_COUNT` – number of rotated logs to keep (default: 5)
9. `TZ` – container timezone (used by OS/log timestamps)

## Local Run
1. Create venv:
   ```bash
   python3.11 -m venv .venv
   source .venv/bin/activate
   ```
2. Install deps:
   ```bash
   pip install -r requirements.txt
   ```
3. Prepare folders:
   ```bash
   mkdir -p ./data ./logs
   ```
4. Run:
   ```bash
   python -m bot.main
   ```

If ARP scan fails with `Operation not permitted`, run with sudo:
```bash
sudo .venv/bin/python -m bot.main
```

## Docker Run
1. Create `.env`
2. Start:
   ```bash
   docker-compose up -d
   ```

Notes:
1. Uses `network_mode: "host"` and `NET_RAW`/`NET_ADMIN` for ARP scan.
2. Volumes:
   - `./data:/data`
   - `./logs:/logs`

## Admin Behavior
1. Users are auto-registered on first message.
2. Only users listed in `SUPERADMINS` can:
   - add/delete devices
   - grant/revoke admin
3. Admins can assign devices, rename users, and wake any device.

## Troubleshooting
1. **No devices detected over VPN**: ARP broadcast usually doesn’t pass through VPN. Run the bot inside the target LAN.
2. **SQLite “unable to open database file”**: make sure `./data` exists and `DATABASE_PATH` points to it.

