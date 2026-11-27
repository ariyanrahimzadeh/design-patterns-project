from flask import Flask, render_template, jsonify, request
from src.character_factory import KnightFactory, TrollFactory
from src.weapons import SwordBehavior, KnifeBehavior, BowAndArrowBehavior
from src.characters import CharacterObserver
from src.decorators import ShieldDecorator, MagicAuraDecorator

app = Flask(__name__)

# Pattern: Observer | Role: ConcreteObserver (برای ارسال آپدیت‌ها به رابط کاربری وب)
class WebHealthHUD(CharacterObserver):
    def __init__(self):
        self.events = []

    def update(self, character_name: str, health: int) -> None:
        self.events.append(f"[OBSERVER HUD] {character_name} HP updated -> {health}")

    def pop_events(self):
        msgs = list(self.events)
        self.events.clear()
        return msgs


# وضعیت فعلی بازی (Model State)
state = {}

def init_game():
    # Pattern: Factory Method
    arthur = KnightFactory().create_character("Arthur")
    troll = TrollFactory().create_character("Grag the Troll")

    hud = WebHealthHUD()
    arthur.register_observer(hud)
    troll.register_observer(hud)

    state["player"] = arthur
    state["enemy"] = troll
    state["hud"] = hud
    state["weapon"] = "sword"
    state["has_shield"] = False
    state["has_aura"] = False

init_game()

def get_status(log_message="", pattern_used=""):
    return {
        "player_name": state["player"].name,
        "player_desc": state["player"].describe(),
        "player_hp": state["player"].health,
        "enemy_name": state["enemy"].name,
        "enemy_hp": state["enemy"].health,
        "weapon": state["weapon"],
        "has_shield": state["has_shield"],
        "has_aura": state["has_aura"],
        "log": log_message,
        "pattern": pattern_used,
        "hud_events": state["hud"].pop_events(),
    }

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/state")
def api_state():
    return jsonify(get_status("Battle Arena Ready!", "Factory Method"))

@app.route("/api/attack", methods=["POST"])
def api_attack():
    if state["player"].health <= 0 or state["enemy"].health <= 0:
        return jsonify(get_status("Battle is over! Click Reset to play again.", ""))

    # Pattern: Strategy (+ Decorator if MagicAura is active)
    attack_msg = state["player"].perform_attack()
    dmg = 25 if state["has_aura"] else 15
    state["enemy"].take_damage(dmg)
    return jsonify(get_status(attack_msg, "Strategy + Decorator + Observer"))

@app.route("/api/weapon", methods=["POST"])
def api_weapon():
    w = request.json.get("weapon", "sword")
    weapons_map = {
        "sword": SwordBehavior(),
        "knife": KnifeBehavior(),
        "bow": BowAndArrowBehavior(),
    }
    if w in weapons_map:
        # Pattern: Strategy (Dynamic runtime switch)
        state["player"].set_weapon(weapons_map[w])
        state["weapon"] = w
        return jsonify(get_status(f"Arthur switched weapon to {w.upper()}!", "Strategy"))
    return jsonify(get_status("Unknown weapon.", ""))

@app.route("/api/decorate", methods=["POST"])
def api_decorate():
    buff = request.json.get("buff")
    if buff == "shield" and not state["has_shield"]:
        # Pattern: Decorator
        state["player"] = ShieldDecorator(state["player"])
        state["has_shield"] = True
        return jsonify(get_status("Equipped Iron Shield (-5 incoming damage)!", "Decorator"))
    elif buff == "aura" and not state["has_aura"]:
        # Pattern: Decorator
        state["player"] = MagicAuraDecorator(state["player"])
        state["has_aura"] = True
        return jsonify(get_status("Activated Flaming Magic Aura (+15 Fire Damage)!", "Decorator"))
    return jsonify(get_status("Buff already active!", "Decorator"))

@app.route("/api/enemy_attack", methods=["POST"])
def api_enemy_attack():
    if state["player"].health <= 0 or state["enemy"].health <= 0:
        return jsonify(get_status("Battle is over! Click Reset to play again.", ""))

    enemy_msg = state["enemy"].perform_attack()
    # اگر ShieldDecorator فعال باشد، خودکار ۵ واحد از ۲۰ آسیب را کم می‌کند
    state["player"].take_damage(20)
    return jsonify(get_status(f"Troll counter-attacks: {enemy_msg}", "Decorator + Observer"))

@app.route("/api/reset", methods=["POST"])
def api_reset():
    init_game()
    return jsonify(get_status("New characters spawned via Factories!", "Factory Method"))

if __name__ == "__main__":
    app.run(debug=True)