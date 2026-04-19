from flask import Blueprint, request, session, redirect
from . import user

web = Blueprint("web", __name__, url_prefix="/api/v1/web")

@web.route("/login", methods=["POST"])
def login():
    post = request.get_json()
    return user.login(post)


@web.route("/logout", methods=["GET"])
def logout():
    return user.logout()


@web.route("/create-account", methods=["POST"])
def create_account():
    post = request.get_json()
    return user.create_account(post)


@web.route("/change-password", methods=["POST"])
@user.auth_required
def change_password():
    post = request.get_json()
    return user.change_password(post)


@web.route("/forgot-password", methods=["POST"])
def forgot_password():
    post = request.get_json()
    response = user.forgot_password(post)
    return response


@web.route("/reset-password", methods=["POST"])
def reset_password():
    post = request.get_json()
    return user.reset_password(post)


@web.route("/is-logged-in", methods=["GET"])
def is_logged_in():
    if "id" in session:
        return {"status": "logged_in"}
    return {"status": "not_logged_in"}


@web.route("/redirect-to-login", methods=["GET"])
def redirect_to_login():
    return redirect("http://sanitize.yourwebsite.com/login")

