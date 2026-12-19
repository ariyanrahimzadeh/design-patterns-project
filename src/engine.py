from src.character_factory import CharacterFactoryRegistry, TrollFactory
from src.characters import CharacterComponent, CharacterObserver
from src.decorators import CharacterDecorator, MagicAuraDecorator, ShieldDecorator
from src.weapons import BowAndArrowBehavior, KnifeBehavior, SwordBehavior


class WebHealthHUD(CharacterObserver):
    def __init__(self) -> None:
        self.events: list[str] = []

    def update(self, character_name: str, health: int) -> None:
        self.events.append(f"[OBSERVER HUD] {character_name} HP updated -> {health}")

    def pop_events(self) -> list[str]:
        events = list(self.events)
        self.events.clear()
        return events


class GameEngine:
    def __init__(self) -> None:
        self.registry = CharacterFactoryRegistry()
        self.player: CharacterComponent
        self.enemy: CharacterComponent
        self.hud: WebHealthHUD
        self.shield_broken_now = False
        self._spawn_initial_characters()

    def _spawn_initial_characters(self) -> None:
        self.hud = WebHealthHUD()
        self.player = self.registry.get_factory("knight").spawn_character("Arthur", observers=[self.hud])
        self.enemy = TrollFactory().spawn_character("Grag the Troll", observers=[self.hud])
        self.shield_broken_now = False

    def _find_decorator(self, character: CharacterComponent, decorator_type: type) -> CharacterDecorator | None:
        layer = character
        while isinstance(layer, CharacterDecorator):
            if isinstance(layer, decorator_type):
                return layer
            layer = layer._character
        return None

    def _game_is_over(self) -> bool:
        return not self.player.is_alive or not self.enemy.is_alive

    def get_status(self, log_message: str = "", pattern_used: str = "") -> dict:
        player_hp = self.player.health
        enemy_hp = self.enemy.health
        outcome = "defeat" if player_hp <= 0 else "victory" if enemy_hp <= 0 else None
        shield = self._find_decorator(self.player, ShieldDecorator)
        weapon_names = {
            "Sword": "sword",
            "Knife": "knife",
            "Bow & Arrow": "bow",
            "Heavy Club": "club",
        }
        status = {
            "player_name": self.player.name,
            "player_desc": self.player.describe(),
            "player_hp": player_hp,
            "player_max_hp": self.player.max_health,
            "enemy_name": self.enemy.name,
            "enemy_hp": enemy_hp,
            "enemy_max_hp": self.enemy.max_health,
            "weapon": weapon_names.get(self.player.weapon.name, "sword"),
            "has_shield": shield is not None and shield.is_active,
            "shield_hits_left": shield.remaining_hits if shield is not None and shield.is_active else 0,
            "shield_broken_now": self.shield_broken_now,
            "has_aura": self.player.has_decorator(MagicAuraDecorator),
            "game_over": outcome is not None,
            "outcome": outcome,
            "outcome_message": "Game Over" if outcome == "defeat" else "You saved the town" if outcome == "victory" else "",
            "log": log_message,
            "pattern": pattern_used,
            "hud_events": self.hud.pop_events(),
            "hero_role": self.player.role,
            "available_heroes": self.registry.available_heroes(),
            "attack_damage": self.player.preview_attack_damage(self.enemy.armor),
        }
        self.shield_broken_now = False
        return status

    def player_attack(self) -> dict:
        if self._game_is_over():
            return self.get_status()
        result = self.player.attack(self.enemy)
        return self.get_status(result.message, "Strategy + Decorator + Observer")

    def enemy_attack(self) -> dict:
        if self._game_is_over():
            return self.get_status()
        result = self.enemy.attack(self.player)
        shield = self._find_decorator(self.player, ShieldDecorator)
        message = f"{self.enemy.name} counter-attacks: {result.message}"
        if shield is not None and shield.remaining_hits == 0:
            self.shield_broken_now = True
            self.player = self.player.unwrap_decorator(ShieldDecorator)
            message += " Iron Shield shattered."
        return self.get_status(message, "Decorator + Observer")

    def switch_weapon(self, weapon_name: str) -> dict:
        weapons = {
            "sword": SwordBehavior,
            "knife": KnifeBehavior,
            "bow": BowAndArrowBehavior,
        }
        weapon_type = weapons.get(weapon_name)
        if weapon_type is None or self._game_is_over():
            return self.get_status("Unknown weapon." if weapon_type is None else "", "")
        self.player.set_weapon(weapon_type())
        return self.get_status(f"{self.player.name} switched weapon to {weapon_name.upper()}!", "Strategy")

    def apply_decorator(self, buff: str) -> dict:
        if self._game_is_over():
            return self.get_status()
        if buff == "shield" and not self.player.has_decorator(ShieldDecorator):
            self.player = ShieldDecorator(self.player)
            return self.get_status("Equipped Iron Shield (3 hits, caps damage at 5)!", "Decorator")
        if buff == "aura" and not self.player.has_decorator(MagicAuraDecorator):
            self.player = MagicAuraDecorator(self.player)
            return self.get_status("Activated Flaming Magic Aura (+10 Fire Damage)!", "Decorator")
        return self.get_status("Buff already active!", "Decorator")

    def switch_character(self, role: str) -> dict:
        if self._game_is_over():
            return self.get_status()
        self.player = self.registry.switch_character(self.player, role)
        return self.get_status(f"Switched hero class to {role.lower()}.", "Factory Method")

    def reset(self) -> dict:
        self._spawn_initial_characters()
        return self.get_status("New characters spawned via Factories!", "Factory Method")
