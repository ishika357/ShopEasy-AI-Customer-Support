
import os
import re
import traceback

import chromadb
from dotenv import load_dotenv
from google import genai

from database import get_order


# ==================================
# 1. CONFIGURATION
# ==================================

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("Gemini API key not found! Check your .env file.")

client = genai.Client(api_key=api_key)

MODEL = "gemini-3.5-flash-lite"
MAX_DISTANCE = 0.65


# ==================================
# 2. CHROMADB CONNECTION
# ==================================

db = chromadb.PersistentClient(path="./shopeasy_db")

collection = db.get_or_create_collection(
    name="shopeasy_policies_v2",
    metadata={"hnsw:space": "cosine"}
)

documents = [
    "Returns are allowed within 7 days of delivery.",
    "Refunds take 5 to 7 working days.",
    "Orders are generally delivered within 3 to 5 working days.",
    "Shipped orders cannot be cancelled.",
    "Customer support is available every day from 9 AM to 9 PM."
]

ids = [
    "return1",
    "refund1",
    "shipping1",
    "cancel1",
    "support1"
]

collection.upsert(
    ids=ids,
    documents=documents
)


# ==================================
# 3. INTENT DETECTION
# ==================================

def detect_intent(question):

    prompt = f"""
    Classify the customer message into exactly one category:

    order_tracking, return, refund, cancellation,
    delivery, human_support, general

    Return only the category name.

    Customer message: {question}
    """

    response = client.models.generate_content(
        model=MODEL,
        contents=prompt
    )

    intent = (response.text or "").strip().lower()

    valid = {
        "order_tracking",
        "return",
        "refund",
        "cancellation",
        "delivery",
        "human_support",
        "general"
    }

    return intent if intent in valid else "general"


# ==================================
# 4. POLICY RETRIEVAL
# ==================================

def retrieve_information(question):

    results = collection.query(
        query_texts=[question],
        n_results=3
    )

    docs = results["documents"][0]
    distances = results["distances"][0]

    relevant_docs = []

    for document, distance in zip(docs, distances):

        print(f"[Retrieval distance: {distance:.4f}]")

        if distance <= MAX_DISTANCE:
            relevant_docs.append(document)

    return relevant_docs


# ==================================
# 5. ORDER TRACKING
# ==================================

def track_order(order_id):

    try:
        order = get_order(order_id)

        if order is None:
            return (
                f"Sorry, I couldn't find order {order_id}. "
                "Please check your order ID and try again."
            )

        order = dict(order)

        status = (
            order.get("order_status")
            or order.get("status")
            or "Not available"
        )

        expected_delivery = order.get("expected_delivery")

        actual_delivery = (
            order.get("actual_delivery_date")
            or order.get("delivery_date")
        )

        answer = (
            f"Here are the details for order {order_id}:\n"
            f"Order Status: {status}\n"
        )

        if status.lower() == "delivered" and actual_delivery:

            answer += f"Delivered On: {actual_delivery}\n"

        elif expected_delivery:

            answer += f"Expected Delivery: {expected_delivery}\n"

        return answer

    except Exception:

        print("Order tracking error:")
        traceback.print_exc()

        return (
            "Sorry, I couldn't retrieve your order details "
            "right now. Please try again later."
        )


# ==================================
# 6. CANCELLATION ELIGIBILITY
# ==================================

def check_cancellation(order_id):

    try:
        order = get_order(order_id)

        if order is None:
            return (
                f"Sorry, I couldn't find order {order_id}. "
                "Please check your order ID."
            )

        order = dict(order)

        status = (
            order.get("order_status")
            or order.get("status")
            or ""
        )

        if status.lower() == "processing":

            return (
                f"Yes! Order {order_id} is currently processing "
                "and is eligible for cancellation.\n\n"
                "To complete the cancellation, please visit "
                "the cancellation form on our website and "
                "submit your cancellation reason."
            )

        elif status.lower() == "shipped":

            return (
                f"Sorry, order {order_id} has already been shipped. "
                "Shipped orders cannot be cancelled."
            )

        else:

            return (
                f"Sorry, order {order_id} cannot be cancelled "
                f"because its current status is {status}."
            )

    except Exception:

        print("Cancellation check error:")
        traceback.print_exc()

        return (
            "Sorry, I couldn't check cancellation eligibility "
            "right now. Please try again later."
        )


# ==================================
# 7. MAIN CUSTOMER REQUEST ROUTING
# ==================================

def handle_customer(question):

    question = question.strip()

    if not question:
        return "Please enter a message."

    # Find order ID
    order_match = re.search(
        r"\bSE\d+\b",
        question,
        re.IGNORECASE
    )

    order_id = (
        order_match.group(0).upper()
        if order_match
        else None
    )

    # Detect intent
    intent = detect_intent(question)

    print(f"\n[Detected Intent: {intent}]")

    # Check cancellation keywords directly too
    cancellation_keywords = re.search(
        r"\b(cancel|cancellation|cancelled|canceled)\b",
        question,
        re.IGNORECASE
    )

    # ----------------------------------
    # A. CANCELLATION
    # ----------------------------------

    if intent == "cancellation" or cancellation_keywords:

        if not order_id:
            return (
                "I'd be happy to help with cancellation. "
                "Please share your order ID, such as SE1003."
            )

        return check_cancellation(order_id)

    # ----------------------------------
    # B. ORDER TRACKING
    # ----------------------------------

    if order_id and intent not in {"return", "refund", "delivery"}:
        return track_order(order_id)

    if intent == "order_tracking":

        return (
            "I'd be happy to help track your order! "
            "Please share your order ID, such as SE1003."
        )

    # ----------------------------------
    # C. HUMAN SUPPORT
    # ----------------------------------

    if intent == "human_support":

        return (
            "I'd be happy to connect you with ShopEasy support! "
            "Our support team is available every day from 9 AM to 9 PM. "
            "Please submit your issue using the Support Ticket form "
            "on our website. Our team can review your request there."
        )

    # ----------------------------------
    # D. RAG POLICY RETRIEVAL
    # ----------------------------------

    relevant_docs = retrieve_information(question)

    if not relevant_docs:

        return (
            "I'm sorry, I don't have relevant information "
            "to answer that question. Please contact "
            "ShopEasy support for further assistance."
        )

    context = "\n".join(relevant_docs)

    prompt = f"""
    You are ShopEasy's customer support assistant.

    Relevant policy information:
    {context}

    Customer question:
    {question}

    Rules:
    1. Answer only using relevant policy information.
    2. Never invent policies, order details or refund status.
    3. If the context does not answer the question,
       clearly say you do not have that information.
    4. Be polite and concise.
    """

    response = client.models.generate_content(
        model=MODEL,
        contents=prompt
    )

    return response.text or "Sorry, I couldn't generate a response."


# ==================================
# 8. MAIN CHATBOT
# ==================================

def main():

    print("Welcome to ShopEasy AI Support!")
    print("Type 'quit' to exit.\n")

    while True:

        question = input("You: ").strip()

        if question.lower() == "quit":

            print("Thank you for contacting ShopEasy!")
            break

        if not question:

            print("Please enter a question.")
            continue

        try:

            answer = handle_customer(question)

            print("\nShopEasy:", answer, "\n")

        except Exception as error:

            print("\nShopEasy: Sorry, something went wrong.")
            print("Error type:", type(error).__name__)
            print("Error details:", error, "\n")


# ==================================
# 9. RUN CHATBOT
# ==================================

if __name__ == "__main__":
    main()
