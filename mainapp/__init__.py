from flask import Flask
from mainapp.api.v1.sanitize.routes import sanitize
from mainapp.api.v1.web.routes import web



def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "this_is_secret_key" #TODO: get this from the env variable.

    app.register_blueprint(sanitize)
    app.register_blueprint(web)

    return app
