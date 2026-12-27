import json
from datetime import datetime
from app import HERE, dishes, restaurants, is_safe
from agent import respond, ALLERGENS

def place_order(proposal):
    """Call only after the user has said yes. Re-checks every item."""
    if not all(is_safe(dishes[i], proposal["profile"]) for i, _ in proposal["cart"]):
        return None
    path = HERE / "orders.json"
    orders = json.loads(path.read_text()) if path.exists() else []
    order = {"order_id": f"O{len(orders) + 1:04}", "time": datetime.now().isoformat(),
             "items": proposal["cart"], "total": proposal["total"]}
    path.write_text(json.dumps(orders + [order], indent=1))
    return order["order_id"]

def ask_profile():
    cities = {r["city"].lower(): r["city"] for r in restaurants.values()}
    city = diet = ""
    while city not in cities:
        city = input(f"City ({', '.join(cities.values())}): ").strip().lower()
    while diet not in ("veg", "egg", "nonveg", "jain"):
        diet = input("Diet (veg, egg, nonveg, jain): ").strip().lower()
    while True:
        raw = input(f"Allergies ({', '.join(ALLERGENS)}; Enter for none): ").lower()
        found = [a.strip().replace(" ", "_") for a in raw.split(",") if a.strip()]
        found = [a[:-1] if a.endswith("s") else a for a in found]
        if all(a in ALLERGENS for a in found):
            return {"city": cities[city], "diet": diet, "allergens": found}
        print("I don't recognise one of those. Use the listed names, separated by commas.")

def main():
    profile, pending, yes_count = ask_profile(), None, 0
    while True:
        text = input("\nYou: ").strip()
        word = text.lower()
        if word in ("quit", "exit"):
            break
        if pending and word == "yes":
            yes_count += 1
            if pending["reask"] and yes_count < 2:
                print(f"Genie: The total is Rs {pending['total']}. Type yes again to confirm.")
                continue
            number = place_order(pending)
            print(f"Genie: Order {number} placed." if number else "Genie: I can't place that order.")
            pending = None
        elif word in ("yes", "no"):
            print("Genie: Cancelled." if pending else "Genie: There is nothing to confirm.")
            pending = None
        else:
            out = respond(text, profile)
            pending, yes_count = (out if out["action"] == "confirm" else None), 0
            print("Genie:", out["message"])

if __name__ == "__main__":
    main()
