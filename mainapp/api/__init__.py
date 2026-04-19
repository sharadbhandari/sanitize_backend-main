from flask import Flask
from mainapp.api.v1.sanitize.routes import sanitize
from mainapp.api.v1.web.routes import web



def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "this_shall_remain_secret"

    app.register_blueprint(sanitize)
    app.register_blueprint(web)

    return app
