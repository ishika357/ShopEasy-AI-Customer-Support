
document.addEventListener("DOMContentLoaded", () => {

    // ==========================================
    // 1. CHATBOT
    // ==========================================

    const chatWindow = document.getElementById("chatWindow");
    const startChatBtn = document.getElementById("startChatBtn");
    const closeChatBtn = document.getElementById("closeChatBtn");
    const sendButton = document.getElementById("sendMessageBtn");
    const input = document.getElementById("userMessage");
    const chatMessages = document.getElementById("chatMessages");

    // Open chat window
    startChatBtn?.addEventListener("click", () => {
        if (chatWindow) {
            chatWindow.style.display = "flex";
            input?.focus();
        }
    });

    // Close chat window
    closeChatBtn?.addEventListener("click", () => {
        if (chatWindow) {
            chatWindow.style.display = "none";
        }
    });

    // Display messages
    function addMessage(message, sender) {
        if (!chatMessages) return;

        const messageElement = document.createElement("div");

        messageElement.className =
            sender === "user" ? "user-message" : "bot-message";

        messageElement.textContent = message;

        chatMessages.appendChild(messageElement);
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    // Show support ticket button
    function showSupportButton() {
        if (!chatMessages) return;

        const button = document.createElement("button");

        button.textContent = "Submit Support Ticket";
        button.className = "support-chat-button";

        button.addEventListener("click", () => {
            document.getElementById("support-ticket")
                ?.scrollIntoView({ behavior: "smooth" });
        });

        chatMessages.appendChild(button);
    }

    // Send chatbot message
    async function sendMessage() {
        if (!input) return;

        const message = input.value.trim();

        if (!message) return;

        addMessage(message, "user");
        input.value = "";

        try {
            const response = await fetch("/api/chat", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({ message: message })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || "Chat request failed.");
            }

            addMessage(
                data.response || "Sorry, I couldn't respond.",
                "bot"
            );

            if (
                /human_support|human agent|talk to a human|customer support/i.test(message)
            ) {
                showSupportButton();
            }

        } catch (error) {
            console.error("Chatbot error:", error);

            addMessage(
                "Sorry, something went wrong. Please try again.",
                "bot"
            );
        }
    }

    sendButton?.addEventListener("click", sendMessage);

    input?.addEventListener("keydown", (event) => {
        if (event.key === "Enter") {
            event.preventDefault();
            sendMessage();
        }
    });


    // ==========================================
    // 2. ORDER TRACKING
    // ==========================================

    document.getElementById("trackOrderBtn")
        ?.addEventListener("click", async () => {

            const orderId = document.getElementById("orderIdInput").value.trim();
            const result = document.getElementById("orderResult");

            if (!orderId) {
                result.textContent = "Please enter your order ID.";
                return;
            }

            try {
                const response = await fetch(
                    `/api/order/${encodeURIComponent(orderId)}`
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.error || "Order not found.");
                }

                const order = data.order;

                if (!order) {
                    throw new Error("Order details are unavailable.");
                }

                result.textContent =
                    `Order ID: ${order.order_id} | Product: ${order.product_name} | Status: ${order.order_status} | Expected Delivery: ${order.expected_delivery}`;

            } catch (error) {
                result.textContent = error.message;
            }
        });


    // ==========================================
    // 3. RETURN REQUEST
    // ==========================================

    document.getElementById("submitReturnBtn")
        ?.addEventListener("click", async () => {

            const orderId = document.getElementById("returnOrderId").value.trim();
            const reason = document.getElementById("returnReason").value.trim();
            const result = document.getElementById("returnResult");

            if (!orderId || !reason) {
                result.textContent =
                    "Please enter your order ID and return reason.";
                return;
            }

            try {
                const response = await fetch("/api/return", {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify({
                        order_id: orderId,
                        reason: reason
                    })
                });

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.error || "Return request failed.");
                }

                result.textContent =
                    `Return request created successfully! Return ID: ${data.return_id}`;

            } catch (error) {
                result.textContent = error.message;
            }
        });


    // ==========================================
    // 4. CANCELLATION REQUEST
    // ==========================================

    document.getElementById("submitCancelBtn")
        ?.addEventListener("click", async () => {

            const orderId = document.getElementById("cancelOrderId").value.trim();
            const reason = document.getElementById("cancelReason").value.trim();
            const result = document.getElementById("cancelResult");

            if (!orderId || !reason) {
                result.textContent =
                    "Please enter your order ID and cancellation reason.";
                return;
            }

            try {
                const response = await fetch("/api/cancel", {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify({
                        order_id: orderId,
                        reason: reason
                    })
                });

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(
                        data.error || "Cancellation request failed."
                    );
                }

                result.textContent =
                    `Cancellation request created successfully! Cancellation ID: ${data.cancellation_id}`;

            } catch (error) {
                result.textContent = error.message;
            }
        });


    // ==========================================
    // 5. SUPPORT TICKET
    // ==========================================

    document.getElementById("submitTicketBtn")
        ?.addEventListener("click", async () => {

            const customerName =
                document.getElementById("ticketName").value.trim();

            const email =
                document.getElementById("ticketEmail").value.trim();

            const subject =
                document.getElementById("ticketSubject").value.trim();

            const description =
                document.getElementById("ticketDescription").value.trim();

            const result =
                document.getElementById("ticketResult");

            if (!customerName || !email || !subject || !description) {
                result.textContent = "Please fill in all ticket details.";
                return;
            }

            try {
                const response = await fetch("/api/ticket", {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify({
                        customer_name: customerName,
                        email: email,
                        subject: subject,
                        description: description
                    })
                });

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(
                        data.error || "Ticket submission failed."
                    );
                }

                result.textContent =
                    `Support ticket submitted successfully! Ticket ID: ${data.ticket_id}`;

            } catch (error) {
                result.textContent = error.message;
            }
        });


    // ==========================================
    // 6. INITIALIZATION
    // ==========================================

    console.log("ShopEasy AI JavaScript loaded successfully.");

});
