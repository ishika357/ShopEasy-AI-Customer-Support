
from flask import Flask, request, jsonify, send_from_directory
from datetime import date
import re

from rag_bot import handle_customer

from database import (
    get_order,
    create_return_request,
    get_existing_return_request,
    create_cancellation_request,
    create_support_ticket,
    get_support_ticket,
    get_all_support_tickets,
    update_support_ticket_status
)


# ==========================================
# 1. FLASK CONFIGURATION
# ==========================================

app = Flask(__name__, static_folder="frontend", static_url_path="")


# ==========================================
# 2. FRONTEND ROUTES
# ==========================================

@app.route("/")
def home():
    return send_from_directory("frontend", "index.html")


@app.route("/<path:filename>")
def frontend_files(filename):
    return send_from_directory("frontend", filename)


# ==========================================
# 3. AI CHATBOT API
# ==========================================

@app.route("/api/chat", methods=["POST"])
def chat():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid request data."}), 400

    message = data.get("message", "")

    if not isinstance(message, str):
        return jsonify({"error": "Message must be text."}), 400

    message = message.strip()

    if not message:
        return jsonify({"error": "Please enter a message."}), 400

    if len(message) > 1000:
        return jsonify({
            "error": "Message cannot exceed 1000 characters."
        }), 400

    try:
        app.logger.info("Chat request received")

        answer = handle_customer(message)

        return jsonify({"response": answer}), 200

    except Exception:
        app.logger.exception("Chat API error")

        return jsonify({
            "error": "Unable to process your message right now."
        }), 500


# ==========================================
# 4. ORDER TRACKING API
# ==========================================

@app.route("/api/order/<order_id>", methods=["GET"])
def order_lookup(order_id):

    order_id = order_id.strip().upper()

    try:
        order = get_order(order_id)

        if order is None:
            return jsonify({
                "error": "Order ID not found. Please check your Order ID."
            }), 404

        return jsonify({"order": order}), 200

    except Exception:
        app.logger.exception("Order lookup error")

        return jsonify({
            "error": "Unable to retrieve order details."
        }), 500


# ==========================================
# 5. RETURN REQUEST API
# ==========================================

@app.route("/api/return", methods=["POST"])
def request_return():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid request data."}), 400

    order_id = data.get("order_id", "")
    reason = data.get("reason", "")

    if not isinstance(order_id, str) or not isinstance(reason, str):
        return jsonify({
            "error": "Order ID and reason must be text."
        }), 400

    order_id = order_id.strip().upper()
    reason = reason.strip()

    if not order_id or not reason:
        return jsonify({
            "error": "Order ID and return reason are required."
        }), 400

    try:
        order = get_order(order_id)

        if order is None:
            return jsonify({"error": "Order ID not found."}), 404

        if order["order_status"].lower() != "delivered":
            return jsonify({
                "error": "Only delivered orders can be returned."
            }), 400

        actual_delivery_date = order.get("actual_delivery_date")

        if not actual_delivery_date:
            return jsonify({
                "error": "Actual delivery date is not recorded. Please contact support."
            }), 400

        try:
            delivery_date = date.fromisoformat(actual_delivery_date)
        except (ValueError, TypeError):
            return jsonify({
                "error": "Invalid delivery date. Please contact support."
            }), 400

        days_since_delivery = (date.today() - delivery_date).days

        if days_since_delivery < 0 or days_since_delivery > 7:
            return jsonify({
                "error": "This order is outside the 7-day return window."
            }), 400

        # Prevent duplicate pending return requests
        existing_return = get_existing_return_request(order_id)

        if existing_return:
            return jsonify({
                "error": "A return request already exists for this order.",
                "return_id": existing_return["return_id"],
                "status": existing_return["status"]
            }), 409

        return_id = create_return_request(order_id, reason)

        return jsonify({
            "message": "Return request submitted successfully!",
            "return_id": return_id,
            "status": "Pending"
        }), 201

    except Exception:
        app.logger.exception("Return request error")

        return jsonify({
            "error": "Unable to process your return request right now."
        }), 500


# ==========================================
# 6. ORDER CANCELLATION API
# ==========================================

@app.route("/api/cancel", methods=["POST"])
def cancel_order():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid request data."}), 400

    order_id = data.get("order_id", "")
    reason = data.get("reason", "")

    if not isinstance(order_id, str) or not isinstance(reason, str):
        return jsonify({
            "error": "Order ID and reason must be text."
        }), 400

    order_id = order_id.strip().upper()
    reason = reason.strip()

    if not order_id or not reason:
        return jsonify({
            "error": "Order ID and cancellation reason are required."
        }), 400

    try:
        order = get_order(order_id)

        if order is None:
            return jsonify({
                "error": "Order ID not found."
            }), 404

        if order["order_status"].lower() != "processing":
            return jsonify({
                "error": "Only processing orders can be cancelled."
            }), 400

        cancellation_id = create_cancellation_request(order_id, reason)

        return jsonify({
            "message": "Cancellation request submitted successfully!",
            "cancellation_id": cancellation_id,
            "status": "Pending"
        }), 201

    except Exception:
        app.logger.exception("Cancellation request error")

        return jsonify({
            "error": "Unable to process your cancellation request."
        }), 500


# ==========================================
# 7. CREATE SUPPORT TICKET API
# ==========================================

@app.route("/api/ticket", methods=["POST"])
def create_ticket():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid request data."}), 400

    name = data.get("customer_name", "")
    email = data.get("email", "")
    subject = data.get("subject", "")
    description = data.get("description", "")

    values = [name, email, subject, description]

    if not all(isinstance(value, str) for value in values):
        return jsonify({
            "error": "All fields must contain text."
        }), 400

    name = name.strip()
    email = email.strip()
    subject = subject.strip()
    description = description.strip()

    if not all([name, email, subject, description]):
        return jsonify({
            "error": "Please fill in all fields."
        }), 400

    if len(name) > 100:
        return jsonify({
            "error": "Name cannot exceed 100 characters."
        }), 400

    if len(email) > 254:
        return jsonify({
            "error": "Email is too long."
        }), 400

    if len(subject) > 150:
        return jsonify({
            "error": "Subject cannot exceed 150 characters."
        }), 400

    if len(description) > 2000:
        return jsonify({
            "error": "Description cannot exceed 2000 characters."
        }), 400

    email_pattern = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"

    if not re.match(email_pattern, email):
        return jsonify({
            "error": "Please enter a valid email address."
        }), 400

    try:
        ticket_id = create_support_ticket(
            name,
            email,
            subject,
            description
        )

        return jsonify({
            "message": "Support ticket created successfully!",
            "ticket_id": ticket_id
        }), 201

    except Exception:
        app.logger.exception("Ticket creation error")

        return jsonify({
            "error": "Unable to create ticket right now."
        }), 500


# ==========================================
# 8. GET ALL SUPPORT TICKETS
# ==========================================

@app.route("/api/tickets", methods=["GET"])
def get_tickets():

    try:
        tickets = get_all_support_tickets()

        return jsonify({"tickets": tickets}), 200

    except Exception:
        app.logger.exception("Get tickets error")

        return jsonify({
            "error": "Unable to retrieve support tickets."
        }), 500


# ==========================================
# 9. GET ONE SUPPORT TICKET
# ==========================================

@app.route("/api/ticket/<int:ticket_id>", methods=["GET"])
def get_ticket(ticket_id):

    try:
        ticket = get_support_ticket(ticket_id)

        if ticket is None:
            return jsonify({
                "error": "Ticket not found."
            }), 404

        return jsonify({"ticket": ticket}), 200

    except Exception:
        app.logger.exception("Get ticket error")

        return jsonify({
            "error": "Unable to retrieve ticket."
        }), 500


# ==========================================
# 10. UPDATE SUPPORT TICKET STATUS
# ==========================================

@app.route("/api/ticket/<int:ticket_id>/status", methods=["PUT"])
def update_ticket_status(ticket_id):

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid request data."}), 400

    status = data.get("status", "")

    if not isinstance(status, str):
        return jsonify({
            "error": "Status must be text."
        }), 400

    status = status.strip()

    allowed_statuses = [
        "Open",
        "In Progress",
        "Resolved"
    ]

    if status not in allowed_statuses:
        return jsonify({
            "error": "Invalid status. Use Open, In Progress, or Resolved."
        }), 400

    try:
        updated = update_support_ticket_status(ticket_id, status)

        if not updated:
            return jsonify({
                "error": "Ticket not found."
            }), 404

        return jsonify({
            "message": "Ticket status updated successfully!",
            "ticket_id": ticket_id,
            "status": status
        }), 200

    except Exception:
        app.logger.exception("Ticket status update error")

        return jsonify({
            "error": "Unable to update ticket status."
        }), 500


# ==========================================
# 11. RUN FLASK APPLICATION
# ==========================================

if __name__ == "__main__":
    app.run(debug=True, port=5000)
