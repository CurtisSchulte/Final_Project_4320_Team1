from flask import Flask, render_template, request, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import os
# Create the Flask application.
app = Flask(__name__)

# Secret key for admin sessions.
app.secret_key = "bus_reservation_project"

# Get the current project directory and connect to the reservations database.
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "reservations.db")

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + DB_PATH
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Initialize the SQLAlchemy connection.
db = SQLAlchemy(app)

# Store passenger and their seat.
class Reservation(db.Model):
    __tablename__ = "reservations"

    id = db.Column(db.Integer, primary_key=True)
    passengerName = db.Column(db.Text, nullable=False)
    seatRow = db.Column(db.Integer, nullable=False)
    seatColumn = db.Column(db.Integer, nullable=False)
    eTicketNumber = db.Column(db.Text, nullable=False)
    created = db.Column(db.DateTime)

# Store the admin's login credentials.
class Admin(db.Model):
    __tablename__ = "admins"

    username = db.Column(db.Text, primary_key=True)
    password = db.Column(db.Text, nullable=False)

# Function to generate cost matrix for the bus.
def get_cost_matrix():
    cost_matrix =[[100, 75, 50, 100] for row in range(12)]
    return cost_matrix

# Make a e-ticket using the first name and rotating between it and INFOTC4320.
def generate_ticket(first_name):

    extra = "INFOTC"
    ticket = ""

    max_length = max(len(first_name), len(extra))

    for i in range(max_length):

        if i < len(first_name):
            ticket += first_name[i]

        if i < len(extra):
            ticket += extra[i]

    return ticket + "4320"

# Create the seating chart.
def get_seating_chart():

    chart = [["O" for col in range(4)] for row in range(12)]

    reservations = Reservation.query.all()

    for reservation in reservations:

        row = reservation.seatRow
        col = reservation.seatColumn

        if 0 <= row < 12 and 0 <= col < 4:
            chart[row][col] = "X"

    return chart

# Calculate the total ticket sales.
def calculate_total_sales():

    cost_matrix = get_cost_matrix()
    reservations = Reservation.query.all()

    total = 0

    for reservation in reservations:
        total += cost_matrix[reservation.seatRow][reservation.seatColumn]

    return total

# Main Menu
@app.route("/")
def index():
    return render_template("index.html")

#Display seating chart and reservation form.
@app.route("/reserve", methods=["GET", "POST"])
def reserve():

    chart = get_seating_chart()

    if request.method == "POST":

        first_name = request.form["first_name"]
        last_name = request.form["last_name"]

        seat_row = int(request.form["seat_row"])
        seat_column = int(request.form["seat_column"])
        # Check if a seat already is assigned.
        existing_reservation = Reservation.query.filter_by(
            seatRow=seat_row - 1,
            seatColumn=seat_column - 1
        ).first()

        if existing_reservation:

            return render_template(
                "reserve.html",
                chart=chart,
                error=f"Row {seat_row}, Seat {seat_column} is already assigned. Choose again."
            )
        # Make the passenger's full name and generate their e-ticket.
        passenger_name = first_name + " " + last_name
        ticket_number = generate_ticket(first_name)

        new_reservation = Reservation(
            passengerName=passenger_name,
            seatRow=seat_row - 1,
            seatColumn=seat_column - 1,
            eTicketNumber=ticket_number,
            created=datetime.now()
        )
        # Save the reservation.
        db.session.add(new_reservation)
        db.session.commit()

        chart = get_seating_chart()
        # Display confirmation.
        success_message = (
            f"Congratulations {passenger_name}! "
            f"Row {seat_row}, Seat {seat_column} is now reserved for you. "
            f"Your e-ticket number is: {ticket_number}"
        )

        return render_template(
            "reserve.html",
            chart=chart,
            success=success_message
        )

    return render_template("reserve.html", chart=chart)

# Handle admin login.
@app.route("/admin_login", methods=["GET", "POST"])
def admin_login():

    error = None

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]
        # Check if username and password match to the database.
        admin = Admin.query.filter_by(
            username=username,
            password=password
        ).first()

        if admin:
            session["admin"] = username
        else:
            error = "Invalid username or password."

    chart = None
    reservations = None
    total_sales = None
    # Load admin information.
    if "admin" in session:
        chart = get_seating_chart()
        reservations = Reservation.query.all()
        total_sales = calculate_total_sales()

    return render_template(
        "admin.html",
        chart=chart,
        reservations=reservations,
        total_sales=total_sales,
        error=error,
        logged_in=("admin" in session)
    )

# Redirect admin route.
@app.route("/admin")
def admin():
    return redirect(url_for("admin_login"))

# Delete reservation from database.
@app.route("/delete/<int:reservation_id>", methods=["POST"])
def delete_reservation(reservation_id):

    if "admin" not in session:
        return redirect(url_for("admin_login"))

    reservation = Reservation.query.get_or_404(reservation_id)

    db.session.delete(reservation)
    db.session.commit()

    return redirect(url_for("admin"))

# Logout the admin with logout button.
@app.route("/logout")
def logout():

    session.pop("admin", None)

    return redirect(url_for("index"))

# Run the application
if __name__ == "__main__":
    app.run(debug=True)