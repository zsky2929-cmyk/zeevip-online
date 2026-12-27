# ZEEVIPUI — Online 1 Device = 1 Key

This package contains the Termux client, FastAPI license API, and admin CLI.

## Deployment status
The code is prepared for Render + Neon PostgreSQL. It is **not deployed yet**: deployment requires the owner's Render/Neon accounts and secrets. Follow `DEPLOY_GUIDE_MM.md`.

## Main features
- A license key can bind to one device ID only.
- Admin can create time-limited or non-expiring keys.
- Admin can view total keys, total bound devices, online devices (heartbeat within 5 minutes), and offline devices.
- Admin can reset a key's device binding or revoke a key.
- PostgreSQL is used in cloud; SQLite is available for local testing.

## Client configuration
Set `ZEE_SERVER_URL` in `ZEEVIPUI.py` to the deployed HTTPS Render URL. Install `requests` in Termux and run the script.

## Admin
Set `ZEE_SERVER_URL` and `ZEE_ADMIN_TOKEN` only on the trusted admin device, then use `admin.py`. Never place the admin token in the client or public repository.

See `DEPLOY_GUIDE_MM.md` for full setup.

## Device identity limitation
The client uses Android ID where available, otherwise a persistent installation ID. Reinstalling Termux, clearing app data, or changing device identity can change that ID. This is a practical one-key-per-installation control, not tamper-proof hardware DRM.
