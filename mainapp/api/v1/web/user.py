import uuid
from flask import session
from functools import wraps
from mainapp.db.mongodb import DBHandler
from . import send_message
from werkzeug.security import generate_password_hash, check_password_hash


def auth_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if "id" in session:
            return func(*args, **kwargs)
        # return redirect(url_for("web.redirect_to_login"))
        return {"status": "not_authenticated"}
    return wrapper


def login(post):
    email = post["email"]
    password = post["password"]

    if not email or not password:
        return {"status": "failed", "response": "Missing data"}

    dbhandler = DBHandler()
    account = dbhandler.get_account(email)
    
    if not account:
        return {"status": "failed", "response": "ID not found"}

    if not check_password_hash(account["password"], password):
        return {"status": "failed", "response": "Credentials mismatch"}

    session["id"] = account["account_uuid"]
    session["email"] = account["email"]
    session["admin"] = True if account["status"] == "admin" else False

    return {"status": "success", "email": account["email"]}, 200


def logout():
    session.clear()
    return {"status": "success"}


def create_account(post):
    if not session["admin"]:
        return {"status": "failed", "response": "Forbidden"}
    email = post["email"]
    password = post["password"]
    confirm_password = post["confirm_password"]
    credits = post["credits"]
    status = post["status"]

    if not email or not password or not confirm_password or not credits or not status:
        return {"status": "failed", "response": "Missing data"}
    if password != confirm_password:
        return {"status": "failed", "response": "Passwords do not match"}

    dbhandler = DBHandler()
    account_exists = dbhandler.get_account(email)
    if account_exists:
        return {"status": "failed", "response": "Account already exists"}
    
    account_details = {
        "account_uuid": uuid.uuid4().hex,
        "email": email,
        "password": generate_password_hash(password),
        "credits": credits,
        "status": status
    }
    new_account = dbhandler.create_account(account_details)

    return {"status": "success", "account_uuid": account_details["account_uuid"]}, 201


def change_password(post):
    user_uuid = session["id"]
    current_password = post["current_password"]
    new_password = post["new_password"]
    confirm_new_password = post["confirm_new_password"]

    if not current_password or not new_password or not confirm_new_password:
        return {"status": "failed", "response": "Missing data"}

    dbhandler = DBHandler()
    password = dbhandler.get_password(user_uuid)
    if not check_password_hash(password, current_password):
        return {"status": "failed", "response": "Current password does not match"}

    if new_password != confirm_new_password:
        return {"status": "failed", "response": "Passwords do not match"}


    password_changed = dbhandler.change_password(user_uuid, generate_password_hash(new_password))
    if password_changed:
        return {"status": "success"}


def forgot_password(post):
    """
    Request password when forgotten.
    """
    email = post["email"].strip()

    if not email:
        return {"status": "failed", "response": "Email address is required"}
    
    dbhandler = DBHandler()
    user = dbhandler.get_account(email)
    if not user:
        return {"status": "failed", "response": "ID not found"}

    vid = str(uuid.uuid4())
    verification = {
        "email": email,
        "vid": vid,
    }

    if dbhandler.add_user_verification(verification):
        try:
            msg = f"Please click on the link below to reset your password.\nhttp://sanitize.yourwebsite.com/reset-password?vid={vid}"
            send_message.password_reset(email, vid, msg)
            return {"status": "success"}
        except Exception as e:
            print(e)
            return {"status": "failed", "response": "SMTP error"}


def reset_password(post):
    """
    Once the user has received the password reset email, they can use this endpoint to reset their password.
    """
    email = post["email" ].strip()
    vid = post["verification_id"].strip()
    new_password = post["new_password"]
    new_confirm_password = post["new_confirm_password"]

    if not email or not vid or not new_password or not new_confirm_password:
        return {"status": "failed", "response": "Missing data"}

    dbhandler = DBHandler()
    user = dbhandler.get_account(email)
    if not user:
        return {"status": "failed", "response": "ID not found"}

    if new_password != new_confirm_password:
        return {"status": "failed", "response": "Passwords do not match"}

    new_password = generate_password_hash(new_password)
    verification_id_from_db = dbhandler.get_user_verification(email)["verification_id"]
    if vid == verification_id_from_db:
        dbhandler.reset_password(email, new_password)
        return {"status": "success"}
    else:
        print(vid)
        print(verification_id_from_db)
        return {"status": "failed", "response": "Verification ID mismatch"}
