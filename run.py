import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    use_https = os.getenv("FLASK_SSL_ADHOC", "true").lower() == "true"
    ssl_context = "adhoc" if use_https else None
    app.run(debug=True, ssl_context=ssl_context)
