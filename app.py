import json, math
from pathlib import Path

HERE = Path(__file__).parent

def load(name):
    with open(HERE / name, encoding="utf-8") as f:
        return json.load(f)

restaurants = {r["id"]: r for r in load("restaurants.json")}
dishes = {d["id"]: d for d in load("dishes.json")}

def get_menu(restaurant_id):
    return [d for d in dishes.values() if d["restaurant_id"] == restaurant_id]

def diet_ok(dish, diet):
    if diet == "veg":
        return dish["veg_type"] == "veg"
    if diet == "jain":
        return dish["veg_type"] == "veg" and dish["jain_friendly"]
    if diet == "egg":
        return dish["veg_type"] in ("veg", "egg")
    return diet == "nonveg"

def eta_minutes(dish, profile):
    """None if there is no address. Assumes 20 km/h travel."""
    if "lat" not in profile or "lng" not in profile:
        return None
    r = restaurants[dish["restaurant_id"]]
    a, b, c, d = map(math.radians, (r["lat"], r["lng"], profile["lat"], profile["lng"]))
    h = math.sin((c - a) / 2) ** 2 + math.cos(a) * math.cos(c) * math.sin((d - b) / 2) ** 2
    return dish["prep_minutes"] + 2 * 6371 * math.asin(math.sqrt(h)) / 20 * 60

def is_safe(dish, profile):
    r = restaurants[dish["restaurant_id"]]
    avoid = {a.lower() for a in profile.get("allergens", [])}
    has = {a.lower() for a in dish["allergens"]}
    return (r["is_open"] and r["city"] == profile["city"]
            and diet_ok(dish, profile["diet"]) and not avoid & has)

def add_to_cart(cart, dish_id, profile, qty=1):
    dish = dishes.get(dish_id)
    if dish is None or qty < 1 or not is_safe(dish, profile):
        return False
    cart.append((dish_id, qty))
    return True
