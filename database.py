import random
import string
import pyodbc
from credentials import database
import base64
import re
from datetime import date
from time import strptime
from credentials import email_leesclub
from gmail_oath import send_gmail_message
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

def connect_to_db():
    try:
        connection = pyodbc.connect(database)
        cursor = connection.cursor()
        cursor.commit()
        cursor.execute("CREATE TABLE Leesdagen (id INT IDENTITY(1,1) PRIMARY KEY, max_guests INT, book_name VARCHAR(255), book_description VARCHAR(MAX), date DATE, time TIME, location VARCHAR(255));")
        cursor.execute("INSERT INTO Leesdagen (max_guests, book_name, book_description, date, time, location) VALUES (10, 'The hunger games', 'This is a cool book', '2001-12-15', '19:00:00', 'Meilweg 7, 3600 Genk');")
        cursor.execute("CREATE TABLE Leesboekingen (id INT IDENTITY(1,1) PRIMARY KEY, dag_id INT, email VARCHAR(255), unsubscribe_key VARCHAR(255), CONSTRAINT dag FOREIGN KEY (dag_id) REFERENCES Leesdagen(id));")
        cursor.execute("INSERT INTO Leesboekingen (dag_id, email, unsubscribe_key) VALUES (1, 'robinweynjes@gmail.com', 'abc');")
        #cursor.execute("DELETE FROM Leesdagen WHERE id = 2;")
        connection.commit()
        #cursor.execute("SELECT * FROM Leesdagen;")
        #data = cursor.fetchall()
    except Exception as e:
        print("Error!")
        print(e)



def get_connection():
    connection = pyodbc.connect(database)
    return connection


def get_book_day(id):
    connection = get_connection()
    cursor = connection.cursor()
    query = "SELECT * FROM Leesdagen WHERE id = ?"
    cursor.execute(query, [id])
    data = cursor.fetchone()
    query = "SELECT COUNT(*) FROM Leesboekingen WHERE dag_id = ?"
    cursor.execute(query, [id])
    number = cursor.fetchone()
    row = tuple(data) + tuple(number)
    return get_event_from_row(row)
#connect_to_db()
#print(get_book_day(1))



def register_for_event(id, email, name):
    connection = get_connection()
    cursor = connection.cursor()
    registration_data = get_book_day(id)
    amount_registered = registration_data["registered_count"]
    max_registered = registration_data["capacity"]
    if amount_registered >= max_registered:
        return RegisterStatus.FULL
    elif is_registered(id, email):
        return RegisterStatus.DUPLICATE
    else:
        date = registration_data["date"]
        time = registration_data["time"]
        location = registration_data["location"]
        title = registration_data["book_title"]
        id = registration_data["id"]
        register_token = ''.join(random.SystemRandom().choice(string.ascii_uppercase + string.digits) for _ in range(32))
        send_bookclub_confirmation(name, email, title, date, time, location, id, register_token)
        # Source - https://stackoverflow.com/a/2257449
        # Posted by Ignacio Vazquez-Abrams, modified by community. See post 'Timeline' for change history
        # Retrieved 2026-12-01, License - CC BY-SA 4.0
        register_token = ''.join(random.SystemRandom().choice(string.ascii_uppercase + string.digits) for _ in range(32))

        query = "INSERT INTO Leesboekingen (dag_id, email, unsubscribe_key, name) VALUES (?, ?, ?, ?);"
        cursor.execute(query, [id, email, register_token, name])
        connection.commit()

        
        
        return RegisterStatus.SUCCES


def delete_leesboekingen():
    connection = get_connection()
    cursor = connection.cursor()
    query = "DELETE FROM Leesboekingen WHERE 1=1;"
    cursor.execute(query)
    connection.commit()


def is_registered(id, email):
    connection = get_connection()
    cursor = connection.cursor()
    query = "SELECT COUNT(*) FROM Leesboekingen WHERE dag_id = ? AND email = ?;"
    cursor.execute(query, [id, email])
    registered = cursor.fetchone()[0]
    if registered == 1:
        return True
    else:
        return False
#delete_leesboekingen()
class RegisterStatus(enumerate):
    SUCCES = 1
    DUPLICATE = 2
    FULL = 3


def add_bookings():
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute("INSERT INTO Leesdagen (max_guests, book_name, book_description, date, time, location) VALUES (57, 'Midnight library', 'This is a very cool book!!', '2025-05-30', '17:00:00', 'Narnia');")
    cursor.commit()
#add_bookings()

def get_all_book_days():
    connection = get_connection()
    cursor = connection.cursor()
    query = "SELECT *, (SELECT COUNT(*) FROM Leesboekingen WHERE Leesboekingen.dag_id = Leesdagen.id) FROM Leesdagen;"
    cursor.execute(query)
    data = cursor.fetchall()
    return_list = []
    for row in data:
        return_list.append(get_event_from_row(row))
    return return_list

def get_event_from_row(row):
    vars = {}
    vars["id"] = row[0]
    vars["capacity"] = row[1]
    vars["book_title"] = row[2]
    vars["book_description"] = row[3]
    vars["date"] = row[4]
    vars["time"] = row[5]
    vars["location"] = row[6]
    image = row[7]
    if image != None:
        vars["image"] = base64.b64encode(image).decode("utf-8")
    else:
        vars["image"] = None
    vars["registered_count"] = row[8]
    return vars

def create_event(data, files):
    title = data["title"]
    description = data["description"]
    date = data["date"]
    location = data["location"]
    capacity = data["capacity"]
    time = data["time"]
    image = files["image"]
    blob = image.read()
    size = len(blob)
    if size == 0:
        image = "NULL"
    connection = get_connection()
    cursor = connection.cursor()
    query = "INSERT INTO Leesdagen (max_guests, book_name, book_description, date, time, location, image) VALUES (?, ?, ?, ?, ?, ?, ?);"
    cursor.execute(query, [capacity, title, description, date, time, location, blob])
    cursor.commit()
#print(get_all_book_days())

def clear_events():
    connection = get_connection()
    cursor = connection.cursor()
    query = "DELETE FROM Leesdagen WHERE date >= '2026-01-01';"
    cursor.execute(query)
    cursor.commit()

def get_registered_for_event(id):
    connection = get_connection()
    cursor = connection.cursor()
    query = "SELECT * FROM Leesboekingen WHERE dag_id = ?;"
    cursor.execute(query, [id])
    data = cursor.fetchall()
    visitors = []
    for row in data:
        visitor = get_visitor_from_row(row)
        visitors.append(visitor)
    return visitors


def get_visitor_from_row(row):
    id = row[0]
    dag_id = row[1]
    email = row[2]
    unsub_token = row[3]
    name = row[4]
    visitor = {
        "id" : id,
        "dag_id" : dag_id,
        "unsub_token" : unsub_token,
        "email" : email,
        "name" : name,
    }
    return visitor

#clear_events()
#print(get_registered_for_event(2))


def validate_create_event_data(data, files):
    fields = ["title", "description", "date", "location", "time", "date", "capacity"]
    for field in fields:
        if not check_if_exists(data, field):
            return False
    if "image" not in files:
        return False
    if not data["capacity"].isdigit():
        return False
    try:
        date.fromisoformat(data["date"])
    except ValueError:
        return False
    try:
        strptime(data["time"], '%H:%M')
    except ValueError:
        return False
    return True
    


def  validate_register_data(data):
    if not check_if_exists(data, "name"):
        return False
    if not check_if_exists(data, "email"):
        return False
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    return bool(re.match(pattern, data["email"]))

def check_if_exists(data, index):
    if index not in data or type(data[index])!= str or len(data[index]) == 0:
        return False
    return True


def delete_event(id):
    connection = get_connection()
    cursor = connection.cursor()
    query = "DELETE FROM Leesboekingen WHERE dag_id = ?;"
    cursor.execute(query, [id])
    query = "DELETE FROM Leesdagen where id = ?;"
    cursor.execute(query, [id])
    cursor.commit()

def unregister_participant(email, id):
    connection = get_connection()
    cursor = connection.cursor()
    query = "DELETE FROM Leesboekingen WHERE email = ? AND dag_id = ?;"
    cursor.execute(query, [email, id])
    cursor.commit()





def send_bookclub_confirmation(name, email, title, date, time, location, id, token):
    """
    Sends a Dutch registration confirmation email.

    Parameters:
        name (str): Participant's name
        email (str): Participant's email address
        date (str): Book club date
        time (str): Book club time
        location (str): Meeting location
        link (str): Value to append to BASE_URL
        """
    # Your preferred URL
    #BASE_URL = "http://localhost:5000"
    BASE_URL = "https://leesclub.purpleforest-fd882a81.centralus.azurecontainerapps.io"

    # Create email
    msg = MIMEMultipart("alternative")
    msg["Subject"] = "Je inschrijving voor de boekenclub is bevestigd!"
    msg["From"] = email_leesclub
    msg["To"] = email

    # Plain text version
    text_content = f"""
Hallo {name},

Bedankt voor je inschrijving!

Je bent succesvol ingeschreven voor onze boekenclub.

Titel: {title}
Datum: {date}
Tijd: {time}
Locatie: {location}

We kijken ernaar uit je te verwelkomen!

Tot snel,
Het Boekenclub-team
"""

    # HTML version
    html_content = f"""
    <html>
    <body style="font-family: Arial, sans-serif;
                 background-color: #f7f5f0;
                 padding: 30px;">

        <div style="max-width: 500px;
                    margin: auto;
                    background: white;
                    padding: 30px;
                    border-radius: 12px;">

            <h2 style="color: #594735; text-align: center;">
                Je bent ingeschreven! 📚
            </h2>

            <p>Hallo {name},</p>

            <p>
                Bedankt voor je inschrijving!
                Je registratie voor onze boekenclub is succesvol bevestigd.
            </p>

            <div style="background: #f7f5f0;
                        padding: 18px;
                        border-radius: 8px;">
                <p><strong>Titel:</strong> {title}</p>
                <p><strong>Tijd:</strong> {time}</p>
                <p><strong>Locatie:</strong> {location}</p>
                <p><strong>Datum:</strong> {date}</p>
                <p><strong>Tijd:</strong> {time}</p>
                <p><strong>Locatie:</strong> {location}</p>

            </div>

            <p>
                We kijken ernaar uit je te verwelkomen!
            </p>

            <p style="margin-top: 30px; color: #777;">
                Tot snel,<br>
                Het Boekenclub-team
            </p>

        </div>
        <div style="text-align: center; margin-top: 20px;">
        <a href="{BASE_URL}/unsubscribe?email={email}&token={token}&id={id}"
        style="color: #888;
                font-size: 13px;
                text-decoration: underline;">
            Uitschrijven voor dit evenement
        </a>
    </div>
    </body>
    </html>
    """

    msg.attach(MIMEText(text_content, "plain", "utf-8"))
    msg.attach(MIMEText(html_content, "html", "utf-8"))
    msg["Subject"] = "Bevestiging inschrijving boekenclub"
    msg["From"] = "leesclubdnr@gmail.com"
    msg["To"] = email
    # Send email
    message_id = send_gmail_message(msg)
    print(f"Email successfully sent! ID: {message_id}")
    try:
        print(f"Confirmation email sent to {email}")

    except Exception as e:
        print(f"Failed to send email: {e}")


def unsubscribe(email, id, token):
    conn = get_connection()
    cursor = conn.cursor()
    query = "DELETE FROM Leesboekingen WHERE email = ? AND dag_id = ? AND unsubscribe_key = ?;"
    cursor.execute(query, [email, id, token])
    cursor.commit()


def get_all_registrations():
    connection = get_connection()
    cursor = connection.cursor()
    query = "SELECT * FROM Leesboekingen;"
    cursor.execute(query)
    data = cursor.fetchall()
    visitors = {}
    for row in data:
        visitor = get_visitor_from_row(row)
        id = visitor["dag_id"]
        if id in visitors:
            visitors[id].append({"email": visitor["email"],"name": visitor["name"]})
        else:
            visitors[id] = [{"email": visitor["email"],"name": visitor["name"]}]
    return visitors