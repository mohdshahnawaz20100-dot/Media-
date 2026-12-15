# ⚡ SHAHNAWAZ API

A Flask-based public API for resolving media metadata and direct media URLs from supported public posts on Instagram, Facebook, Pinterest, YouTube and Snapchat, when the current `yt-dlp` extractor supports the URL.

## Important limitations

- Public access means anyone can call the API; it does **not** mean private or restricted media can be accessed.
- Only use content you own or have permission to download. Follow each platform's terms and copyright rules.
- No login-cookie collection, private-account access, paywall bypass, DRM bypass or access-control circumvention is implemented.
- Platform extractors change frequently. A platform may reject a URL or stop working until `yt-dlp` is updated. This project cannot guarantee every post type works.
- Direct media URLs can expire. The API returns links when the extractor makes them available; it does not store or host downloaded media.

## Endpoints

| Method | Endpoint | Parameter |
|---|---|---|
| GET/POST | `/instagram` | `video` or `url` |
| GET/POST | `/facebook` | `video` or `url` |
| GET/POST | `/pinterest` | `video` or `url` |
| GET/POST | `/youtube` | `video` or `url` |
| GET/POST | `/snapchat` | `video` or `url` |
| GET | `/` | API information |
| GET | `/health` | Health check |

Example:

```text
https://YOUR-SERVICE.onrender.com/youtube?video=https%3A%2F%2Fwww.youtube.com%2Fwatch%3Fv%3DVIDEO_ID
```

POST form-data or x-www-form-urlencoded is also accepted. JSON body with `{"video":"https://..."}` is accepted too.

## Deploy on Render

1. Create a GitHub repository and upload all files in this folder to its root.
2. In Render, choose **New + → Web Service** and connect that repository.
3. Runtime: Python. Build command: `pip install -r requirements.txt`.
4. Start command: `gunicorn --workers 2 --threads 4 --timeout 90 app:app`.
5. Deploy. Test `https://YOUR-SERVICE.onrender.com/health` and then `/`.

A `render.yaml` is included for Blueprint deployment. The service is a web API; it does not need a Telegram bot token.

## Local run

```bash
python -m venv .venv
# activate the environment, then:
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:10000/`.

## Configuration

Optional Render environment variables:

- `DEVELOPER_NAME` (default `Shahnawaz`)
- `OWNER_USERNAME` (default `@Shahnawazzz_1`)
- `MAIN_CHANNEL` (default `Not configured`)
- `RATE_LIMIT_PER_MINUTE` (default `20`, per process)
- `CORS_ORIGINS` (default `*`; comma-separated allowed origins)

## Project files

- `app.py` — Flask app and platform endpoints
- `requirements.txt` — Python dependencies
- `Procfile` — Render web process command
- `render.yaml` — Render Blueprint configuration
