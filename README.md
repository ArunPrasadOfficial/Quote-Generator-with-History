# Quote Generator

Fetches random quotes from https://dummyjson.com/quotes/random through the Flask backend
(5 second timeout) and saves unique ones in SQLite. The browser never calls the external API.
An internet connection is needed for new quotes; saved history works without it.

| Route | Purpose |
|---|---|
| `GET /quotes` | Latest saved quote and the last 10 |
| `POST /quotes/fetch` | Fetch and save a quote; returns 502 with a friendly message on failure |

A repeated quote is shown but not saved again, so it keeps its original time and history position.
The tests mock the external API.

## Setup and run (Python 3.9+)

```bash
cd quote-generator
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5005 in a browser. Press Ctrl+C to stop.
The SQLite file `quotes.db` is created automatically; delete it to reset the data.

## Tests

```bash
python -m unittest -v
```

`app.py` uses Flask's development server, intended for local use.
