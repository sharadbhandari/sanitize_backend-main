from datetime import datetime, timezone
from flask import session, send_file
import csv
import requests

from mainapp.db.mongodb import DBHandler

api_url = "https://api.usebouncer.com/v1"
api_key = "api key here" #TODO: get this from the env variable.


def check_credits_upstream():
    url = f"{api_url}/customer/user/current/credit"
    response = requests.request("GET", url, headers={"X-Api-Key": api_key})
    return response.text


def check_credits(user_uuid):
    dbhandler = DBHandler()
    credits = dbhandler.check_credits(user_uuid)
    return credits


def single_verification(post):
    print(post)
    email = post["email"]
    user_uuid = session["id"]

    if not email:
        return {
            "status": "failed",
            "response": "Missing email"
        }

    current_credit = check_credits(session["id"])
    if current_credit < 1:
        return {
            "status": "failed",
            "response": "Insufficient credits"
        }

    dbhandler = DBHandler()
    acknowledged = dbhandler.adjust_credits(session["id"], 1)
    if not acknowledged:
        return {
            "status": "failed",
            "response": "Credit adjustment failed"
        }
    url = f"{api_url}/email/verify?email={email}&timeout=10"
    response = requests.request("GET", url, headers={"X-Api-Key": api_key})
    response = response.json()

    insert_id = dbhandler.insert_single(user_uuid, response)
    if insert_id:
        return {"status": "success"}


def get_all_singles():
    dbhandler = DBHandler()
    singles = dbhandler.get_all_singles(session["id"])
    singles = sorted(singles, reverse=True, key=lambda k: k['added_date'])
    singles_list = []
    for i in singles:
        singles_list.append(i["data_single"])
    return singles_list


def batch_verification(file):
    if not file or not file.filename:
        return {
            "status": "failed",
            "response": "Missing file"
        }

    filename = file.filename
    upload_time = datetime.now()
    filename = f'{session["id"]}+{upload_time.strftime("%Y%m%d%H%M%S")}+{file.filename}'
    file.save(f"/opt/emailverification/upload/csv/{filename}")
    csv_list = csv_to_list(filename)
    email_list = []
    total = 0
    for i in csv_list:
        email_list.append({"email": i[0]})
        total += 1

    current_credit = check_credits(session["id"])
    if current_credit < total:
        return {
            "total": total,
            "status": "failed",
            "response": "Insufficient credits"
        }

    dbhandler = DBHandler()
    acknowledged = dbhandler.adjust_credits(session["id"], total)
    if not acknowledged:
        return {
            "status": "failed",
            "response": "Credit adjustment failed"
        }

    url = f"{api_url}/email/verify/batch"
    response = requests.request("POST", url, json=email_list, headers={
                                "X-Api-Key": api_key, "Content-Type": "application/json"})

    request_id = response.json()["requestId"]

    insert_batch = dbhandler.insert_batch(filename, request_id)
    if insert_batch:
        return {
            "total": total,
            "status": "success",
            "response": request_id
        }


def get_all_batches(user_uuid):
    dbhandler = DBHandler()
    request_ids = dbhandler.get_all_request_ids(user_uuid)

    verification_list = []
    for request_id in request_ids:
        status = check_status({"request_id": request_id})

        verification_list.append(
            status
        )
    return (sorted(verification_list, reverse=True, key=lambda k: k['created_date']))


def delete_batch(post):
    request_id = post["request_id"]
    dbhandler = DBHandler()
    deleted = dbhandler.delete_batch(request_id)

    if deleted:
        url = f"{api_url}/email/verify/batch/{request_id}"
        requests.request("DELETE", url, headers={"X-Api-Key": api_key})
        return {"status": "success"}


def check_status(post):
    request_id = post["request_id"]
    url = f"{api_url}/email/verify/batch/{request_id}/status"
    response = requests.request(
        "GET", url, headers={"X-Api-Key": api_key}).json()

    created_date = response["created"]
    created_date = datetime.strptime(created_date, "%Y-%m-%dT%H:%M:%S.%fZ")
    created_date = created_date.replace(
        tzinfo=timezone.utc).astimezone(tz=None)
    created_date = created_date.strftime("%Y-%m-%d %H:%M")

    dbhandler = DBHandler()
    verification = dbhandler.get_verification(request_id)
    filename = verification["filename"]
    filename = filename.split("+", 2)[2]

    status = response["status"]
    if status != "completed":
        # return {
        #     "status": status
        # }
        return {
            "quantity": 0,
            "request_id": response["requestId"],
            "filename": filename,
            # "status": "pending...",
            "created_date": created_date,
            "started_date": "n/a",
            "completed_date": "n/a",
            "completed": "pending",
            "deliverable": 0,
            "undeliverable": 0,
            "unknown": 0,
            "risky": 0,
        }

    started_date = response["started"]
    started_date = datetime.strptime(started_date, "%Y-%m-%dT%H:%M:%S.%fZ")
    started_date = started_date.replace(
        tzinfo=timezone.utc).astimezone(tz=None)
    started_date = started_date.strftime("%Y-%m-%d %H:%M")

    completed_date = response["completed"]
    completed_date = datetime.strptime(completed_date, "%Y-%m-%dT%H:%M:%S.%fZ")
    completed_date = completed_date.replace(
        tzinfo=timezone.utc).astimezone(tz=None)
    completed_date = completed_date.strftime("%Y-%m-%d %H:%M")

    return {
        "quantity": response.get("progress", {}).get("total", 0),
        "request_id": request_id,
        "filename": filename,
        "status": status,
        "created_date": created_date,
        "started_date": started_date,
        "completed_date": completed_date,
        "completed": response.get("progress", {}).get("completed", 0),
        "deliverable": response.get("progress", {}).get("deliverable", 0),
        "undeliverable": response.get("progress", {}).get("undeliverable", 0),
        "unknown": response.get("progress", {}).get("unknown", 0),
        "risky": response.get("progress", {}).get("risky", 0)
    }


def csv_to_list(csv_file):
    path = f"/opt/emailverification/upload/csv/{csv_file}"
    with open(path, "r") as f:
        reader = csv.reader(f)
        return list(reader)


def download(request_id, type):
    if type not in ["all", "deliverable", "risky", "undeliverable", "unknown"]:
        return {"status": "failed", "response": "Invalid type"}

    if type == "all":
        filename = f"{request_id}_all.csv"
    if type == "deliverable":
        filename = f"{request_id}_deliverable.csv"
    if type == "risky":
        filename = f"{request_id}_risky.csv"
    if type == "undeliverable":
        filename = f"{request_id}_undeliverable.csv"
    if type == "unknown":
        filename = f"{request_id}_unknown.csv"

    get_results_url = f"{api_url}/email/verify/batch/{request_id}?download={type}"
    results = requests.request("GET", get_results_url, headers={
                               "X-Api-Key": api_key})

    input = results.json()
    input_list = []
    for i in input:
        input_list.append(
            {
                "email": i.get("email", ""),
                "status": i.get("status", ""),
                "reason": i.get("reason", ""),
                "full_mailbox": i.get("account", {}).get("fullMailbox", ""),
                "role": i.get("account", {}).get("role", ""),
                "domain": i.get("domain", {}).get("name", ""),
                "accept_all": i.get("domain", {}).get("acceptAll", ""),
                "disposable": i.get("domain", {}).get("disposable", ""),
                "free": i.get("domain", {}).get("free", ""),
                "provider": i.get("provider", ""),
                "did_you_mean": i.get("didYouMean", ""),
            }
        )

    with open(f"/opt/emailverification/download/csv/{filename}", "w") as f:
        csv_writer = csv.writer(f)

        count = 0
        for data in input_list:
            if count == 0:
                header = data.keys()
                csv_writer.writerow(header)
                count += 1
            csv_writer.writerow(data.values())

    return send_file(f'/opt/emailverification/download/csv/{filename}', as_attachment=True)


def get_sample_file():
    return send_file('api/v1/sanitize/sample_file.txt', as_attachment=True)
