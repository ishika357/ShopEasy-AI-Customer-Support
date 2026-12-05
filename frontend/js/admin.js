
console.log("ShopEasy Admin Dashboard loaded!");

const ticketList = document.getElementById("adminTicketList");
const refreshButton = document.getElementById("refreshTicketsBtn");

async function loadTickets() {
    ticketList.textContent = "Loading tickets...";

    try {
        const response = await fetch("/api/tickets");
        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Unable to load tickets");
        }

        const tickets = data.tickets || [];

        // Update dashboard statistics
        document.getElementById("totalTickets").textContent = tickets.length;

        document.getElementById("openTickets").textContent =
            tickets.filter(t => t.status === "Open").length;

        document.getElementById("progressTickets").textContent =
            tickets.filter(t => t.status === "In Progress").length;

        document.getElementById("resolvedTickets").textContent =
            tickets.filter(t => t.status === "Resolved").length;

        ticketList.replaceChildren();

        if (tickets.length === 0) {
            ticketList.textContent = "No tickets found.";
            return;
        }

        tickets.forEach(ticket => {
            const card = document.createElement("div");
            card.className = "admin-ticket-card";

            const heading = document.createElement("h3");
            heading.textContent = `Ticket #${ticket.ticket_id}`;

            const customer = document.createElement("p");
            customer.textContent =
                `Customer: ${ticket.customer_name} | Email: ${ticket.email}`;

            const subject = document.createElement("p");
            subject.textContent = `Subject: ${ticket.subject}`;

            const description = document.createElement("p");
            description.textContent = `Description: ${ticket.description}`;

            const currentStatus = document.createElement("p");
            currentStatus.textContent = `Current Status: ${ticket.status}`;

            // Status dropdown
            const label = document.createElement("label");
            label.textContent = "Change Status: ";

            const dropdown = document.createElement("select");

            ["Open", "In Progress", "Resolved"].forEach(status => {
                const option = document.createElement("option");
                option.value = status;
                option.textContent = status;

                if (status === ticket.status) {
                    option.selected = true;
                }

                dropdown.appendChild(option);
            });

            label.appendChild(dropdown);

            // Save button
            const saveButton = document.createElement("button");
            saveButton.textContent = "Save Status";

            const message = document.createElement("p");
            message.className = "ticket-update-message";

            saveButton.addEventListener("click", async () => {
                saveButton.disabled = true;
                message.textContent = "Updating...";

                try {
                    const updateResponse = await fetch(
                        `/api/ticket/${ticket.ticket_id}/status`,
                        {
                            method: "PUT",
                            headers: {
                                "Content-Type": "application/json"
                            },
                            body: JSON.stringify({
                                status: dropdown.value
                            })
                        }
                    );

                    const result = await updateResponse.json();

                    if (!updateResponse.ok) {
                        throw new Error(result.error || "Update failed");
                    }

                    message.textContent = "Status updated successfully!";
                    await loadTickets();

                } catch (error) {
                    message.textContent = "Error: " + error.message;
                } finally {
                    saveButton.disabled = false;
                }
            });

            card.append(
                heading,
                customer,
                subject,
                description,
                currentStatus,
                label,
                saveButton,
                message
            );

            ticketList.appendChild(card);
        });

    } catch (error) {
        console.error("Dashboard error:", error);
        ticketList.textContent = "Error: " + error.message;
    }
}

refreshButton.addEventListener("click", loadTickets);

loadTickets();
