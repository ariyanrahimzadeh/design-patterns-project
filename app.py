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
    state["shield"] = None
    state["shield_hits_left"] = 0
    state["shield_broken_now"] = False
    state["has_aura"] = False

init_game()

def game_is_over():
    return state["player"].health <= 0 or state["enemy"].health <= 0

def remove_shield(character):
    if isinstance(character, ShieldDecorator):
        return remove_shield(character._character)
    if isinstance(character, MagicAuraDecorator):
        character._character = remove_shield(character._character)
    return character

def get_status(log_message="", pattern_used=""):
    player_health = state["player"].health
    enemy_health = state["enemy"].health
    game_over = player_health <= 0 or enemy_health <= 0
    outcome = "defeat" if player_health <= 0 else "victory" if enemy_health <= 0 else None
    status = {
        "player_name": state["player"].name,
        "player_desc": state["player"].describe(),
        "player_hp": player_health,
        "enemy_name": state["enemy"].name,
        "enemy_hp": enemy_health,
        "weapon": state["weapon"],
        "has_shield": state["has_shield"] and state["shield"] is not None and state["shield"].is_active,
        "shield_hits_left": state["shield_hits_left"],
        "shield_broken_now": state["shield_broken_now"],
        "has_aura": state["has_aura"],
        "game_over": game_over,
        "outcome": outcome,
        "outcome_message": "Game Over" if outcome == "defeat" else "You saved the town" if outcome == "victory" else "",
        "log": log_message,
        "pattern": pattern_used,
        "hud_events": state["hud"].pop_events(),
    }
    state["shield_broken_now"] = False
    return status

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/state")
def api_state():
    return jsonify(get_status("Battle Arena Ready!", "Factory Method"))

@app.route("/api/attack", methods=["POST"])
def api_attack():
    if game_is_over():
        return jsonify(get_status())

    # Pattern: Strategy (+ Decorator if MagicAura is active)
    attack_msg = state["player"].perform_attack()
    dmg = 25 if state["has_aura"] else 15
    state["enemy"].take_damage(dmg)
    return jsonify(get_status(attack_msg, "Strategy + Decorator + Observer"))

@app.route("/api/weapon", methods=["POST"])
def api_weapon():
    if game_is_over():
        return jsonify(get_status())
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
    if game_is_over():
        return jsonify(get_status())
    buff = request.json.get("buff")
    if buff == "shield" and not state["has_shield"]:
        # Pattern: Decorator
        shield = ShieldDecorator(state["player"])
        state["player"] = shield
        state["shield"] = shield
        state["shield_hits_left"] = shield.remaining_hits
        state["has_shield"] = True
        return jsonify(get_status("Equipped Iron Shield (3 hits, caps damage at 5)!", "Decorator"))
    elif buff == "aura" and not state["has_aura"]:
        # Pattern: Decorator
        state["player"] = MagicAuraDecorator(state["player"])
        state["has_aura"] = True
        return jsonify(get_status("Activated Flaming Magic Aura (+15 Fire Damage)!", "Decorator"))
    return jsonify(get_status("Buff already active!", "Decorator"))

@app.route("/api/enemy_attack", methods=["POST"])
def api_enemy_attack():
    if game_is_over():
        return jsonify(get_status())

    enemy_msg = state["enemy"].perform_attack()
    shield = state["shield"]
    state["player"].take_damage(20)
    combat_log = f"Troll counter-attacks: {enemy_msg}"
    if shield is not None:
        state["shield_hits_left"] = shield.remaining_hits
        if not shield.is_active:
            state["has_shield"] = False
            state["shield_hits_left"] = 0
            state["shield_broken_now"] = True
            state["player"] = remove_shield(state["player"])
            state["shield"] = None
            combat_log += " Iron Shield shattered."
    return jsonify(get_status(combat_log, "Decorator + Observer"))

@app.route("/api/reset", methods=["POST"])
def api_reset():
    init_game()
    return jsonify(get_status("New characters spawned via Factories!", "Factory Method"))

if __name__ == "__main__":
    app.run(debug=True)