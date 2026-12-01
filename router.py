from flask import Flask, render_template, request, redirect, session, abort
from database import register_for_event, RegisterStatus, get_all_book_days, get_registered_for_event, validate_create_event_data, validate_register_data, create_event, delete_event, unregister_participant, unsubscribe
from credentials import key
import secrets

from gmail_oath import (
    create_oauth_flow,
    save_credentials,
    load_credentials
)

app = Flask(__name__)
app.config["SECRET_KEY"] = key

@app.route("/")
def hello_world():
    return redirect("/register")

@app.route("/register")
def home():
    data = get_all_book_days()
    # vars["book_title"] = "The hunger games"
    # vars["book_description"] = "lorum ipsum"
    # vars["capacity"] = 10
    # vars["registered_count"] = 7
    # vars["date"] = "01/04/2026"
    # vars["time"] = "19:00"
    # vars["location"] = "Meilweg 7, 3600 Genk"
    return render_template("register.html", events=data, login=check_login())

@app.route("/register_for_event", methods=["POST"])
def register_for_event_post():
    if validate_register_data(request.form):
        email = request.form["email"]
        id = int(request.form["id"])
        name = request.form["name"]
        status = register_for_event(id, email, name)
        if status == RegisterStatus.SUCCES:
            return "SUCCES"
        elif status == RegisterStatus.FULL:
            return "FULL"
        elif status == RegisterStatus.DUPLICATE:
            return "DUPLICATE"
        else:
            return "ERROR"
    else:
        return "FAILURE"
    
@app.route("/create_event", methods=["GET"])
def create_event_get():
    if check_login():
        return render_template("create_event.html", login=True)
    else:
        return redirect("login")

@app.route("/create_event", methods=["POST"])
def create_event_post():
    if check_login():
        if validate_create_event_data(request.form, request.files):
            create_event(request.form, request.files)
            return "SUCCES"
        else:
            return "FAILURE"
    else:
        return "NOT LOGGED IN"

@app.route("/view_event", methods=["GET"])
def view_event():
    if check_login():
        events = get_all_book_days()
        registered_people = get_registered_for_event(events[0]["id"])
        return render_template("view_event.html", events=events, registered_people=registered_people, login=True)
    else:
        return redirect("/login")


@app.route("/login", methods=["GET"])
def login():
    return render_template("login.html", login=check_login())


@app.route("/login", methods=["POST"])
def login_post():
    name = request.form["name"]
    password = request.form["password"]
    if name == "abc" and password == "abc":
        session["name"] = "abc"
        return "SUCCES"
    else:
        return "NO"


def check_login():
    try:
        name = session["name"]
        return True
    except KeyError:
        return False


@app.route("/logout", methods=["GET", "POST"])
def logout():
    if check_login:
        session.pop("name", None)
    return redirect("/login")

@app.route("/delete_event", methods=["POST"])
def delete_event_post():
    if check_login():
        json = request.get_json()
        delete_event(json["id"])
        return "SUCCES"
    else:
        return "NO"
    

@app.route("/unregister_participant", methods=["POST"])
def unregister_participant_post():
    if check_login():
        json = request.get_json()
        unregister_participant(json["email"], json["id"])
        return "SUCCES"
    else:
        return "NO"


@app.route("/admin/gmail/authorize")
def gmail_authorize():
    if check_login():
        flow = create_oauth_flow()

        authorization_url, state = flow.authorization_url(
            access_type="offline",
            prompt="consent",
            include_granted_scopes="true"
        )

        session["gmail_oauth_state"] = state
        session["gmail_code_verifier"] = flow.code_verifier

        return redirect(authorization_url)
    else:
        abort(403)


@app.route("/oauth2callback")
def oauth2callback():

    expected_state = session.pop(
        "gmail_oauth_state", None
    )

    code_verifier = session.pop(
        "gmail_code_verifier", None
    )

    received_state = request.args.get("state")

    if (
        not expected_state
        or not received_state
        or not secrets.compare_digest(
            expected_state,
            received_state
        )
    ):
        abort(400, "Invalid OAuth state")

    if not code_verifier:
        abort(400, "Missing PKCE code verifier. Restart authorization.")

    if request.args.get("error"):
        abort(400, "Google authorization was denied")

    code = request.args.get("code")

    if not code:
        abort(400, "Missing authorization code")

    flow = create_oauth_flow(
        state=expected_state,
        code_verifier=code_verifier
    )

    flow.fetch_token(code=code)

    credentials = flow.credentials

    if not credentials.refresh_token:
        previous = load_credentials()

        if previous and previous.refresh_token:
            credentials.refresh_token = previous.refresh_token

    if not credentials.refresh_token:
        abort(400, "No refresh token received")

    save_credentials(credentials)

    return "Gmail successfully connected!"

@app.route("/unsubscribe", methods=["GET"])
def unsubscribe_get():
    email = request.args.get("email")
    id = request.args.get("id")
    token = request.args.get("token")
    print(email)
    print(id)
    print(token)
    unsubscribe(email, int(id), token)
    return render_template("unsubscribe.html")