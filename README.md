# Twiggy Genie
Rule-based food-ordering agent (Python 3.11, no extra packages).

    python chat.py       # chat; orders only after "yes" (twice above Rs 2000)
    python evaluate.py   # runs the 40 sample intents

## Safety
Diet, allergen, city and open-restaurant checks are enforced in code.
Restaurant descriptions are never read by the agent.

## Results
39/40 on our own checker. Intent 5 fails: the data has no biryani in Pune.

## Limitations
Keyword matching (no AI model), no web API (web page: streamlit_app.py), profile budget is ignored,
delivery time needs an address (assumes 20 km/h).
