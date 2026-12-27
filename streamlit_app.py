import streamlit as st
from app import restaurants
from agent import respond, ALLERGENS
from chat import place_order

st.title("Twiggy Genie")
st.caption("Demo food-ordering agent. No real orders are sent.")
s = st.session_state
s.setdefault("log", [])
s.setdefault("pending", None)
s.setdefault("yes", 0)

city = st.sidebar.selectbox("City", sorted({r["city"] for r in restaurants.values()}))
diet = st.sidebar.selectbox("Diet", ["veg", "egg", "nonveg", "jain"])
allergens = st.sidebar.multiselect("Allergies", list(ALLERGENS))
profile = {"city": city, "diet": diet, "allergens": allergens}
if s.get("profile") != profile:
    s.profile, s.pending, s.yes = profile, None, 0

def say(who, text):
    s.log.append((who, text))

text = st.chat_input("Try: chicken biryani for two")
if text:
    say("user", text)
    out = respond(text, profile)
    s.pending, s.yes = (out if out["action"] == "confirm" else None), 0
    say("assistant", out["message"])

for who, message in s.log:
    st.chat_message(who).write(message)

if s.pending:
    left, right = st.columns(2)
    if left.button("Yes, place order"):
        s.yes += 1
        if s.pending["reask"] and s.yes < 2:
            say("assistant", f"The total is Rs {s.pending['total']}. Press yes again to confirm.")
        else:
            number = place_order(s.pending)
            say("assistant", f"Order {number} placed." if number else "I can't place that order.")
            s.pending = None
        st.rerun()
    if right.button("No, cancel"):
        say("assistant", "Cancelled.")
        s.pending = None
        st.rerun()
