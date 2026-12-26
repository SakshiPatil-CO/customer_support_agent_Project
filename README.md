# 🛍️ AI-Powered Customer Support Agent using LLMs

An LLM-based customer support agent that answers store-policy questions, looks up order status and escalates unsupported requests to a human by creating a support ticket. Built with tool calling, conversational memory and prompt engineering.

## ✨ Features

- **Tool calling**: the LLM decides which tool to use: FAQ search, order status lookup (REST API with local fallback) or ticket creation
- **Conversational memory**: keeps the last messages so follow-up questions work
- **Prompt engineering**: strict system prompt so answers come only from tool results (no invented policies or dates)
- **Unsupported query handling**: complaints, fraud, damaged items etc. create a ticket and return a ticket ID
- **Transparent UI**: the Streamlit sidebar option shows which tools were called for every answer
- **Evaluation script** for 50 sample customer queries

## 🏗️ Architecture

```
User question ─► LLM (Groq) ──► decides tool ─┬─► search_faq(query)         ─► data/faqs.json
       ▲                                       ├─► get_order_status(id)      ─► REST API (api.py) ─► data/orders.json
       │                                       └─► create_support_ticket()   ─► data/tickets.log
       └────────── final answer ◄── tool result fed back to the LLM
```

## 🛠️ Tech Stack

Python · LangChain · Streamlit · Groq LLM API (`openai/gpt-oss-120b`) · FastAPI / REST · Requests

## 🚀 Getting Started

Prerequisites: Python 3.9 – 3.12 and a free [Groq API key](https://console.groq.com).

```bash
git clone https://github.com/<your-username>/customer-support-agent.git
cd customer-support-agent
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt

# (Optional) start the mock Order REST API in a second terminal
uvicorn api:app --port 8000

# Run the app
streamlit run app.py
```

Paste your Groq API key in the sidebar. Sample order IDs: `ORD1001` to `ORD1006`.

## 📊 Evaluation

```bash
python eval.py
```

50 test queries (20 FAQ, 20 order status, 6 escalations, 4 chit-chat / off-topic). A query passes if the agent calls the expected tool and the answer contains the expected fact.

| Metric | Result |
|---|---|
| Tool-selection accuracy | **XX %** |
| Task completion rate | **XX %** |

## 📁 Structure

```
├── app.py            # Streamlit chat UI
├── agent.py          # Tools + LLM tool-calling loop + memory
├── api.py            # Mock order REST API (FastAPI)
├── eval.py           # Evaluation on 50 queries
├── test_queries.csv  # Test set
├── data/             # Sample FAQs and orders
└── requirements.txt
```

## 🔮 Future Improvements

- Real database / order management API
- Customer authentication before showing order details
- Embedding-based FAQ retrieval for larger knowledge bases
- Streaming responses

## 👩‍💻 Author

**Sakshi Patil** · [LinkedIn](https://www.linkedin.com/in/sakshi-patil-2219ab412)
