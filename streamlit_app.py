import streamlit as st
from app import dishes, restaurants, is_safe, add_to_cart, get_menu
from agent import respond, ALLERGENS
from chat import place_order

MARK = {"veg": "🟢", "egg": "🟡", "nonveg": "🔴"}
st.set_page_config(page_title="Twiggy Genie", page_icon="🍛")
s = st.session_state

def api_key():
    try:
        return st.secrets.get("ANTHROPIC_API_KEY")
    except FileNotFoundError:
        return None

with st.sidebar:
    st.header("Your preferences")
    city = st.selectbox("City", sorted({r["city"] for r in restaurants.values()}))
    diet = st.selectbox("Diet", ["veg", "egg", "nonveg", "jain"])
    allergens = st.multiselect("Allergies", list(ALLERGENS))
profile = {"city": city, "diet": diet, "allergens": allergens}
if s.get("profile") != profile:  # new rules, so start a fresh cart and chat
    s.profile, s.cart, s.log, s.history, s.asked = profile, [], [], [], 0

st.title("Twiggy Genie")
st.caption("Demo app. No real food is ordered.")
if "done" in s:
    st.success(s.pop("done"))
menu_tab, ai_tab, cart_tab = st.tabs(["Menu", "Assistant", "Cart"])

with menu_tab:
    open_here = {r["id"]: r for r in restaurants.values()
                 if any(is_safe(d, profile) for d in get_menu(r["id"]))}
    if not open_here:
        st.info("Nothing matches these preferences in this city.")
    else:
        rid = st.selectbox("Restaurant", sorted(open_here, key=lambda i: -open_here[i]["rating"]),
                           format_func=lambda i: f"{open_here[i]['name']} ({open_here[i]['cuisine']}, ★ {open_here[i]['rating']})")
        for d in get_menu(rid):
            if is_safe(d, profile):
                left, right = st.columns([4, 1])
                left.write(f"{MARK[d['veg_type']]} **{d['name']}**, Rs {d['price']}, ★ {d['rating']}")
                if right.button("Add", key=d["id"]):
                    add_to_cart(s.cart, d["id"], profile)
                    st.toast(f"Added {d['name']}")

with ai_tab:
    key = api_key()
    if not key:
        st.info("Basic mode. Add an API key to turn on the AI assistant.")
    for who, message in s.log:
        st.chat_message(who).write(message)
    text = st.chat_input("Try: something spicy under 300")
    if text:
        s.log.append(("user", text))
        if key and s.asked < 20:
            s.asked += 1
            try:
                import anthropic
                from assistant import chat
                reply = chat(anthropic.Anthropic(api_key=key), s.history, text, profile, s.cart)
            except Exception as error:
                reply = f"The assistant is unavailable ({type(error).__name__}). Please use the Menu tab."
        else:
            out = respond(text, profile)
            for dish_id, qty in out.get("cart", []):
                add_to_cart(s.cart, dish_id, profile, qty)
            reply = out["message"].replace("Shall I place the order?", "Added to your cart.")
        s.log.append(("assistant", reply))
        st.rerun()

with cart_tab:
    if not s.cart:
        st.write("Your cart is empty. Add dishes from the Menu or ask the Assistant.")
    else:
        total = 0
        for n, (dish_id, qty) in enumerate(s.cart):
            d = dishes[dish_id]
            total += d["price"] * qty
            left, right = st.columns([4, 1])
            left.write(f"{qty} x {d['name']} ({restaurants[d['restaurant_id']]['name']}), Rs {d['price'] * qty}")
            if right.button("Remove", key=f"remove{n}"):
                s.cart.pop(n)
                st.rerun()
        st.subheader(f"Total: Rs {total}")
        sure = total <= 2000 or st.checkbox(f"This is over Rs 2000. I confirm Rs {total}.", key=f"sure{total}")
        if st.button("Place order", type="primary", disabled=not sure):
            number = place_order({"cart": s.cart, "profile": profile, "total": total})
            if number:
                s.cart, s.done = [], f"Order {number} placed."
                st.rerun()
            st.error("Something in your cart is no longer available.")
