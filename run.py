# run.py
# Entry point to start the Eco-Nest Flask application.
# Run this file from the project root with: python run.py

from project import create_app

app = create_app()

if __name__ == '__main__':
    # debug=False for production/submission
    app.run(debug=False)
