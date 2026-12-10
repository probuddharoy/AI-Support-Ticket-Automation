#used to initialize all the basic modules of the program

import os
from flask import Flask, render_template
from app.routes.tickets import tickets_bp
from app.database.db import init_db
import os
from dotenv import load_dotenv

load_dotenv()


def create_app(test_config=None):
    app = Flask(__name__)

    instance_dir = os.path.join(
        os.path.dirname(app.root_path), "instance"
    )

    os.makedirs(instance_dir, exist_ok=True)

    app.config["DATABASE"] = os.path.join(
        instance_dir, "tickets.sqlite"
    )
    #checking if the application is actually running in the backend
    @app.get("/health")
    def health():
        return "Application is running", 200

    app.register_blueprint(tickets_bp, url_prefix="/tickets")
    if test_config:
        app.config.update(test_config)

    init_db(app)

    #this is the part which points to the frontend ui and how it works
    @app.get("/")
    def home():
        return render_template("index.html")

    return app