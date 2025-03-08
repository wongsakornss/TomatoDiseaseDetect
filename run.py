from app import app
import os

if __name__ == "__main__":
    # Use the PORT environment variable from Render, or default to 5000
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)