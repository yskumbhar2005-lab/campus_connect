"""Flask API for the campus events database."""

import os

from dotenv import load_dotenv
from flask import Flask, jsonify, request
from postgrest import APIError
from supabase import Client, create_client

load_dotenv()

app = Flask(__name__)

supabase_url = os.environ.get("SUPABASE_URL")
supabase_key = os.environ.get("SUPABASE_PUBLISHABLE_KEY")
if not supabase_url or not supabase_key:
    raise RuntimeError("SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY must be set")

supabase: Client = create_client(supabase_url, supabase_key)


@app.after_request
def add_cors_headers(response):
    """Allow browser clients from any origin to call this API."""
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
    response.headers["Access-Control-Max-Age"] = "86400"
    return response


@app.route("/api/<path:_path>", methods=["OPTIONS"])
def options_preflight(_path):
    return "", 204


def api_error(message, status):
    return jsonify({"error": message}), status


def database_error(error):
    """Return a consistent JSON response for PostgREST errors."""
    code = getattr(error, "code", None)
    message = getattr(error, "message", str(error))
    if code == "23505":
        return api_error("Registration already exists", 409)
    if code == "23503":
        return api_error("The supplied user_id or event_id does not exist", 400)
    app.logger.exception("Supabase request failed: %s", message)
    return api_error("Database request failed", 500)


@app.get("/")
def index():
    return jsonify({"message": "Campus events API", "endpoints": [
        "GET /api/events",
        "GET /api/events/<id>",
        "POST /api/registrations",
        "GET /api/me/registrations?user_id=<uuid>",
        "GET /api/events/<id>/registrations?organizer_id=<uuid>",
    ]})


@app.get("/api/events")
def list_events():
    try:
        result = supabase.table("events").select("*").execute()
        return jsonify(result.data), 200
    except APIError as error:
        return database_error(error)


@app.get("/api/events/<event_id>")
def get_event(event_id):
    try:
        result = (
            supabase.table("events")
            .select("*")
            .eq("id", event_id)
            .maybe_single()
            .execute()
        )
        if result.data is None:
            return api_error("Event not found", 404)
        return jsonify(result.data), 200
    except APIError as error:
        return database_error(error)


@app.post("/api/registrations")
def create_registration():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return api_error("Request body must be a JSON object", 400)

    user_id = payload.get("user_id")
    event_id = payload.get("event_id")
    if not user_id or not event_id:
        return api_error("Both user_id and event_id are required", 400)

    try:
        event_result = (
            supabase.table("events")
            .select("id,capacity")
            .eq("id", event_id)
            .maybe_single()
            .execute()
        )
        if event_result.data is None:
            return api_error("Event not found", 404)

        event = event_result.data
        existing = (
            supabase.table("registrations")
            .select("id")
            .eq("user_id", user_id)
            .eq("event_id", event_id)
            .limit(1)
            .execute()
        )
        if existing.data:
            return api_error("User is already registered for this event", 409)

        capacity = event.get("capacity")
        if capacity is not None:
            registrations = (
                supabase.table("registrations")
                .select("id", count="exact")
                .eq("event_id", event_id)
                .execute()
            )
            if registrations.count is not None and registrations.count >= capacity:
                return api_error("Event is at capacity", 409)

        result = (
            supabase.table("registrations")
            .insert({"user_id": user_id, "event_id": event_id})
            .execute()
        )
        created = result.data[0] if result.data else None
        return jsonify(created), 201
    except APIError as error:
        return database_error(error)


@app.get("/api/me/registrations")
def get_my_registrations():
    # With authentication disabled, callers identify themselves via this query value.
    user_id = request.args.get("user_id")
    if not user_id:
        return api_error("user_id query parameter is required", 400)
    try:
        result = (
            supabase.table("registrations")
            .select("id,user_id,event_id,created_at,events(*)")
            .eq("user_id", user_id)
            .execute()
        )
        return jsonify(result.data), 200
    except APIError as error:
        return database_error(error)


@app.get("/api/events/<event_id>/registrations")
def get_event_registrations(event_id):
    # This is a caller-supplied ownership check, not identity verification.
    organizer_id = request.args.get("organizer_id")
    if not organizer_id:
        return api_error("organizer_id query parameter is required", 400)
    try:
        event_result = (
            supabase.table("events")
            .select("organizer_id")
            .eq("id", event_id)
            .maybe_single()
            .execute()
        )
        if event_result.data is None:
            return api_error("Event not found", 404)
        if event_result.data.get("organizer_id") != organizer_id:
            return api_error("organizer_id does not match this event", 403)

        result = (
            supabase.table("registrations")
            .select("id,user_id,event_id,created_at,users(email,role)")
            .eq("event_id", event_id)
            .execute()
        )
        return jsonify(result.data), 200
    except APIError as error:
        return database_error(error)


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "5000")),
        debug=os.environ.get("FLASK_DEBUG", "false").lower() == "true",
    )
