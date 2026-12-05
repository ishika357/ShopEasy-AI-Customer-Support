# ShopEasy – AI-Powered E-Commerce Customer Support System

ShopEasy is an AI-powered customer support chatbot designed to help e-commerce customers resolve common queries quickly. It uses Retrieval-Augmented Generation (RAG), Google's Gemini AI, and ChromaDB to provide policy-based responses and supports essential customer service operations.

## Key Features

- **AI Customer Support Chatbot:** Answers customer queries using RAG.
- **Policy-Based Responses:** Retrieves information about returns, refunds, delivery, and cancellations.
- **Order Tracking:** Retrieves order information and delivery status.
- **Cancellation Assistance:** Checks whether an order is eligible for cancellation.
- **Return Assistance:** Handles return-related requests based on store policies.
- **Human Support:** Guides customers to contact human support.
- **Support Ticket System:** Allows customers to submit support requests.
- **Admin Dashboard:** Displays support tickets, statistics, and ticket statuses.
- **Email Validation:** Rejects invalid email addresses in the support form.

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, Flask |
| AI Model | Google Gemini |
| RAG | Retrieval-Augmented Generation |
| Vector Database | ChromaDB |
| Database | SQLite |
| Frontend | HTML, CSS, JavaScript |

## Project Architecture

1. Customer submits a question through the website.
2. Flask receives the request.
3. The chatbot identifies the query intent.
4. ChromaDB retrieves relevant policy information.
5. Gemini generates a response using the retrieved context.
6. The response is displayed to the customer.

Order-related operations and support ticket management interact with the SQLite database.

## Project Structure

```text
ShopEasy/
│
├── app.py
├── database.py
├── rag_bot.py
├── .gitignore
│
├── frontend/
│   ├── index.html
│   ├── admin.html
│   ├── css/
│   │   └── style.css
│   └── js/
│       ├── script.js
│       └── admin.js
│
└── README.md
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/ishika357/ShopEasy-AI-Customer-Support.git
cd ShopEasy-AI-Customer-Support
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_gemini_api_key
```

Replace the placeholder with your own Gemini API key.

### 5. Run the application

```bash
python app.py
```

Open the customer website:

```text
http://127.0.0.1:5000/
```

Open the admin dashboard:

```text
http://127.0.0.1:5000/admin.html
```

## Security

- API keys are stored in environment variables.
- The `.env` file is excluded from GitHub.
- Local SQLite databases and ChromaDB storage are excluded from version control.

## Future Improvements

- Integration with live payment and shipping services.
- More advanced conversational memory.
- Improved multilingual customer support.
- Automated support ticket notifications.
- Deployment to a cloud platform.

## Author

**Ishika Lakshkar**

GitHub: https://github.com/ishika357

---

*ShopEasy demonstrates the practical integration of Generative AI, RAG, vector databases, backend development, and database-driven customer support workflows.*