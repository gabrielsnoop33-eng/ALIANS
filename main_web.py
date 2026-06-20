"""
Entry point for the Flask REST API.

Run with:
    python main_web.py

Then test with curl:
    curl -s -X POST http://localhost:5000/tasks \
         -H "Content-Type: application/json" \
         -d '{"title": "Learn Clean Architecture", "description": "Read Uncle Bob"}'

    curl -s http://localhost:5000/tasks

    curl -s -X POST http://localhost:5000/tasks/<id>/complete
"""
from src.frameworks.web.flask_app import create_app

if __name__ == "__main__":
    app = create_app()
    print("\n  Clean Architecture Task Manager — REST API")
    print("  Running at http://localhost:5000\n")
    app.run(debug=True, port=5000)
