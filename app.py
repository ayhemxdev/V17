from flask import Flask, request, jsonify
import requests
import json
import threading
from byte import Encrypt_ID, encrypt_api

app = Flask(__name__)

# خريطة السيرفرات
SERVER_URLS = {
    "IND": "https://client.ind.freefiremobile.com/RequestAddingFriend",
    "BD":  "https://client.bd.freefiremobile.com/RequestAddingFriend",
    "BR":  "https://client.br.freefiremobile.com/RequestAddingFriend",
    "PK":  "https://client.pk.freefiremobile.com/RequestAddingFriend",
    "NA":  "https://client.na.freefiremobile.com/RequestAddingFriend",
    "SAC": "https://client.sac.freefiremobile.com/RequestAddingFriend",
    "ME":  "https://client.me.freefiremobile.com/RequestAddingFriend",
    "SG":  "https://client.sg.freefiremobile.com/RequestAddingFriend",
    "ID":  "https://client.id.freefiremobile.com/RequestAddingFriend",
    "TH":  "https://client.th.freefiremobile.com/RequestAddingFriend",
    "VN":  "https://client.vn.freefiremobile.com/RequestAddingFriend",
    "TW":  "https://client.tw.freefiremobile.com/RequestAddingFriend",
    "RU":  "https://client.ru.freefiremobile.com/RequestAddingFriend",
    "ES":  "https://client.es.freefiremobile.com/RequestAddingFriend",
}

def load_tokens(server_name):
    """تحميل التوكنات - يدعم صيغتين: {token} أو {jwt_token}"""
    try:
        if server_name == "IND":
            path = "token_ind.json"
        elif server_name in {"BR", "PK", "SAC", "NA"}:
            path = "token_br.json"
        else:
            path = "token_bd.json"

        with open(path, "r") as f:
            data = json.load(f)

        tokens = []
        for item in data:
            # يدعم الصيغتين
            t = item.get("token") or item.get("jwt_token")
            if t and t not in ["", "N/A"]:
                tokens.append(t)

        return tokens
    except Exception as e:
        app.logger.error(f"❌ Token load error for {server_name}: {e}")
        return []


def send_friend_request(uid, token, results, server="ME"):
    try:
        encrypted_id = Encrypt_ID(uid)
        payload = f"08a7c4839f1e10{encrypted_id}1801"
        encrypted_payload = encrypt_api(payload)

        url = SERVER_URLS.get(server, SERVER_URLS["ME"])

        headers = {
            "Expect": "100-continue",
            "Authorization": f"Bearer {token}",
            "X-Unity-Version": "2018.4.11f1",
            "X-GA": "v1 1",
            "ReleaseVersion": "OB52",
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": "Dalvik/2.1.0 (Linux; U; Android 9; SM-N975F Build/PI)",
            "Host": "clientbp.ggblueshark.com",
            "Connection": "close",
            "Accept-Encoding": "gzip, deflate, br"
        }

        response = requests.post(url, headers=headers, data=bytes.fromhex(encrypted_payload), timeout=10)

        if response.status_code == 200:
            results["success"] += 1
        else:
            results["failed"] += 1

    except Exception as e:
        results["failed"] += 1
        app.logger.error(f"Request error: {e}")


@app.route("/send_requests", methods=["GET"])
def send_requests():
    uid = request.args.get("uid")
    server = request.args.get("server", "ME").upper()

    if not uid:
        return jsonify({"error": "uid parameter is required"}), 400

    if not uid.isdigit():
        return jsonify({"error": "uid must be a number"}), 400

    tokens = load_tokens(server)
    if not tokens:
        return jsonify({"error": f"No tokens found for server: {server}"}), 500

    results = {"success": 0, "failed": 0}
    threads = []

    for token in tokens[:110]:
        thread = threading.Thread(target=send_friend_request, args=(uid, token, results, server))
        threads.append(thread)
        thread.start()

    for thread in threads:
        thread.join()

    status = 1 if results["success"] > 0 else 2

    return jsonify({
        "credit": "@MR_VOIOK",
        "uid": uid,
        "server": server,
        "success_count": results["success"],
        "failed_count": results["failed"],
        "total": results["success"] + results["failed"],
        "status": status
    })


@app.route("/", methods=["GET"])
def index():
    return jsonify({
        "status": "online",
        "usage": "/send_requests?uid=<UID>&server=ME",
        "servers": list(SERVER_URLS.keys())
    })


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
