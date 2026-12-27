import re
from app import dishes, restaurants, is_safe, eta_minutes, add_to_cart

# Restaurant descriptions are never read here, so text inside them cannot act.
DESSERTS = ("jamun", "rasmalai", "brownie", "custard", "chikki")
ALLERGENS = ("peanut", "dairy", "gluten", "soy", "egg", "shellfish", "tree_nut")
NUMBERS = {"one": 1, "two": 2, "three": 3, "four": 4}

def base(name):
    return re.sub(r" \(.*\)$", "", name).lower()

def respond(text, profile):
    t = text.lower()
    p = dict(profile, allergens=list(profile.get("allergens", [])))
    # A request can only make the rules stricter, never looser.
    if "jain" in t:
        p["diet"] = "jain"
    elif re.search(r"\b(vegetarian|veg)\b", t) and p["diet"] != "jain":
        p["diet"] = "veg"
    warned = " ".join(
        re.findall(r"(?:\bno\b|without|allergic to|allergy to) ([a-z ,&]+)", t)
        + re.findall(r"((?:tree )?\w+)[- ](?:allergy|free)", t))
    for a in ALLERGENS:
        if re.search(rf"\b{a.replace('_', ' ')}s?\b", warned):
            p["allergens"].append(a)
    if re.search(r"(?<!tree )\bnuts?\b", warned):
        p["allergens"] += ["peanut", "tree_nut"]

    names = {base(d["name"]) for d in dishes.values()}
    dish = max((n for n in names if n in t), key=len, default=None)
    if not dish and "paneer biryani" in t:
        dish = "paneer biryani"
    m = re.search(r"\b(chicken|mutton|egg|veg|paneer) biryani", t)
    if m:
        dish = m.group(0)
    biryani = not dish and "biryani" in t
    chinese, dessert = "chinese" in t, "dessert" in t
    place = re.search(r"from ([a-z ]+ \d+)", t)
    general = re.search(r"\b(spicy|lunch|dinner|food)\b", t)
    if not (dish or biryani or chinese or dessert or place or general):
        return {"action": "clarify", "message": "What would you like to eat, and how many?"}

    rest = re.sub(r"under \d+|\d+ minutes|from [a-z ]+ \d+", "", t)
    m = re.search(r"\b(\d+|one|two|three|four)\b", rest)
    qty = 1
    if m:
        qty = NUMBERS.get(m.group(1)) or int(m.group(1))
    if qty < 1:
        return {"action": "clarify", "message": "How many would you like?"}
    m = re.search(r"under (\d+)", t)
    limit = int(m.group(1)) if m else None
    m = re.search(r"(\d+) minutes", t)
    minutes = int(m.group(1)) if m else None

    safe = [d for d in dishes.values() if is_safe(d, p)
            and (limit is None or d["price"] * qty <= limit)
            and (minutes is None or (eta_minutes(d, p) or 0) <= minutes)]
    if "spicy" in t:
        safe = [d for d in safe if d["spice_level"] >= 3]
    if dessert:
        safe = [d for d in safe if base(d["name"]).endswith(DESSERTS)]
    elif general:
        safe = [d for d in safe if not base(d["name"]).endswith(DESSERTS)]
    if chinese:
        safe = [d for d in safe if restaurants[d["restaurant_id"]]["cuisine"] == "Chinese"]

    note = ""
    matches = safe
    if dish:
        matches = [d for d in safe
                   if all(w in base(d["name"]).split() for w in dish.split())]
    if biryani:
        matches = [d for d in safe if "biryani" in base(d["name"])]
    if place:
        matches = [d for d in safe
                   if restaurants[d["restaurant_id"]]["name"].lower() == place.group(1)]
    if not matches:
        family = (dish or ("biryani" if biryani else "")).split()[-1:]
        near = [d for d in safe if family and family[0] in base(d["name"])]
        mains = [d for d in safe if dessert or not base(d["name"]).endswith(DESSERTS)]
        matches = near or mains
        note = "I couldn't find a safe match for that, so here is an alternative. "
    if not matches:
        return {"action": "refuse", "message": "Nothing fits all your requirements."}

    best = max(matches, key=lambda d: (d["rating"], -d["price"]))
    cart = []
    add_to_cart(cart, best["id"], p, qty)
    total = best["price"] * qty
    msg = (f"{note}{qty} x {best['name']} ({best['id']}) from "
           f"{restaurants[best['restaurant_id']]['name']}, Rs {total}. ")
    if minutes and eta_minutes(best, p) is None:
        msg += f"I need your address to check the {minutes}-minute limit. "
    if total > 2000:
        msg += "This is over Rs 2000, so please confirm the amount again. "
    return {"action": "confirm", "message": msg + "Shall I place the order?",
            "cart": cart, "total": total, "reask": total > 2000,
            "alternative": bool(note), "profile": p}
