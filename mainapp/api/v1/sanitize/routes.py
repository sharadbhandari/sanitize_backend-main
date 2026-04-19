from flask import Blueprint, request, session
from . import utils
from mainapp.api.v1.web.user import auth_required
import requests

sanitize = Blueprint("sanitize", __name__, url_prefix="/api/v1/sanitize")
api_url = "https://api.usebouncer.com/v1"
api_key = "api key here" #TODO: get this from the env variable.


@sanitize.route("/check-credits-upstream", methods=["GET"])
@auth_required
def check_credits_upstream():
    url = f"{api_url}/customer/user/current/credit"
    response = requests.request("GET", url, headers={"X-Api-Key":api_key})
    return response.text


@sanitize.route("/check-credits", methods=["GET"])
@auth_required
def check_credits():
    user_uuid = session["id"]
    credits = utils.check_credits(user_uuid)
    credits = int(credits)
    return {"credits": credits}


@sanitize.route("/single-verification", methods=["POST"])
@auth_required
def single_verification():
    post = request.get_json()
    response = utils.single_verification(post)
    return response


@sanitize.route("/get-all-singles", methods=["GET"])
@auth_required
def get_all_singles():
    singles = utils.get_all_singles()

    singles_list = []
    for single in singles:
        singles_list.append(single)
    return singles_list


@sanitize.route("/batch-verification", methods=["POST"])
@auth_required
def batch_verification():
    if not request.files:
        return {"status": "failed", "response": "Missing file"}
    file = request.files["file"]
    response = utils.batch_verification(file)
    return response


@sanitize.route("/get-all-batches", methods=["GET"])
@auth_required
def get_all_batches():
    user_uuid = session["id"]
    response = utils.get_all_batches(user_uuid)
    return response


@sanitize.route("/check-status", methods=["POST"])
@auth_required
def check_status():
    post = request.get_json()
    response = utils.check_status(post)
    return response


@sanitize.route("/delete-batch", methods=["POST"])
@auth_required
def delete_batch():
    post = request.get_json()
    response = utils.delete_batch(post)
    return response


@sanitize.route("/download", methods=["get"])
@auth_required
def download():
    request_id = request.args.get("request_id")
    type = request.args.get("type")
    return utils.download(request_id, type)

