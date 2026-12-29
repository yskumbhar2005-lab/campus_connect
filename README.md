# Campus Connect API

Flask API for browsing events and managing event registrations with Supabase.

## API routes

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/events` | Browse events |
| GET | `/api/events/<id>` | Get one event |
| POST | `/api/registrations` | Register a user for an event |
| GET | `/api/me/registrations?user_id=<uuid>` | List a user's registrations |
| GET | `/api/events/<id>/registrations?organizer_id=<uuid>` | List attendees for an event |

The registration request body is JSON with `user_id` and `event_id`:

```json
{
  "user_id": "user-uuid",
  "event_id": "event-uuid"
}
```

## Run locally

1. Create and activate a Python virtual environment.
2. Install dependencies from the repository root with `pip install -r requirements.txt`.
3. Copy `backend/.env.example` to `backend/.env` and set the Supabase URL and publishable key.
4. Start the API from the repository root with `python app.py`.
5. Open `http://127.0.0.1:5000/` in a browser.

The API allows cross-origin browser requests from any origin. Authentication is not enabled. As a result, the `user_id` and `organizer_id` query parameters identify the requested records but do not verify the caller's identity.

## Deploy to Render

The root `render.yaml` defines a Python web service. In Render, create a new Blueprint from this GitHub repository and set these environment variables for the service:

- `SUPABASE_URL`
- `SUPABASE_PUBLISHABLE_KEY`

Render installs the root `requirements.txt` and starts the API with Gunicorn. The root `app.py` forwards to the Flask app in `backend/app.py`. The Supabase database must already contain the tables and foreign-key relationships used by the API.
