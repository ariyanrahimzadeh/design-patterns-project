"""Game engine coordinating combat, GoF patterns, and reversible commands."""

from __future__ import annotations

import random
from typing import Any

from src.character_factory import CharacterFactoryRegistry, TrollFactory
from src.characters import CharacterComponent, CharacterObserver, Troll
from src.decorators import CharacterDecorator, MagicAuraDecorator, ShieldDecorator
from src.patterns.adapter import ExternalTelemetrySink, TelemetryObserverAdapter, WeaponAdapter
from src.patterns.command import (
    ApplyDecoratorCommand,
    AttackCommand,
    CommandInvoker,
    CommandResult,
    EquipWeaponCommand,
    StateCommand,
    WeaponComboTracker,
)
from src.weapons import BowAndArrowBehavior, KnifeBehavior, SwordBehavior


class WebHealthHUD(CharacterObserver):
    """Observer that buffers health events for the web HUD."""

    def __init__(self) -> None:
        self.events: list[str] = []

    def update(self, character_name: str, health: int) -> None:
        self.events.append(f"[OBSERVER HUD] {character_name} HP updated -> {health}")

    def pop_events(self) -> list[str]:
        events = list(self.events)
        self.events.clear()
        return events


class GameEngine:
    """Own the game model and apply all domain state transitions."""

    def __init__(self, rng: random.Random | None = None) -> None:
        self.registry = CharacterFactoryRegistry()
        self.rng = rng or random.Random()
        self.player: CharacterComponent
        self.enemy: CharacterComponent
        self.hud: WebHealthHUD
        self.telemetry_sink = ExternalTelemetrySink()
        self.telemetry = TelemetryObserverAdapter(self.telemetry_sink)
        self.command_invoker = CommandInvoker()
        self.combo_tracker = WeaponComboTracker()
        self.last_is_critical = False
        self.shield_broken_now = False
        self._shield_broken_targets: list[str] = []
        self._troll_shield_cooldown = 0
        self.last_ai_action = "waiting"
        self._spawn_initial_characters()

    def _spawn_initial_characters(self) -> None:
        self.hud = WebHealthHUD()
        self.telemetry.events.clear()
        self.telemetry_sink.ingested_events.clear()
        observers = [self.hud, self.telemetry]
        self.player = self.registry.get_factory("knight").spawn_character("Arthur", observers=observers)
        self.enemy = TrollFactory().spawn_character("Grag the Troll", observers=observers)
        self.shield_broken_now = False
        self._shield_broken_targets.clear()
        self.combo_tracker.reset()
        self.last_is_critical = False
        self._troll_shield_cooldown = 0
        self.last_ai_action = "waiting"

    def _find_decorator(self, character: CharacterComponent, decorator_type: type) -> CharacterDecorator | None:
        layer = character
        while isinstance(layer, CharacterDecorator):
            if isinstance(layer, decorator_type):
                return layer
            layer = layer._character
        return None

    def _game_is_over(self) -> bool:
        return not self.player.is_alive or not self.enemy.is_alive

    @staticmethod
    def _weapon_key(character: CharacterComponent) -> str:
        return character.weapon.name

    @staticmethod
    def _base_character(character: CharacterComponent) -> CharacterComponent:
        layer = character
        while isinstance(layer, CharacterDecorator):
            layer = layer._character
        return layer

    def _troll_character(self) -> Troll:
        enemy = self._base_character(self.enemy)
        if not isinstance(enemy, Troll):
            raise TypeError("The game engine enemy must be a Troll.")
        return enemy

    def _mark_shield_broken(self, target: str) -> None:
        self.shield_broken_now = True
        if target not in self._shield_broken_targets:
            self._shield_broken_targets.append(target)

    def _character_snapshot(self, character: CharacterComponent) -> list[tuple[Any, dict[str, Any]]]:
        nodes: list[tuple[Any, dict[str, Any]]] = []
        layer = character
        while isinstance(layer, CharacterDecorator):
            values = dict(layer.__dict__)
            if "_remaining_hits" in values:
                values["_remaining_hits"] = layer._remaining_hits
            nodes.append((layer, values))
            layer = layer._character
        values = dict(layer.__dict__)
        values["_observers"] = list(layer.observers)
        weapon = layer.weapon
        if hasattr(weapon, "__dict__"):
            values["_weapon_state"] = dict(weapon.__dict__)
        nodes.append((layer, values))
        return nodes

    def snapshot_state(self) -> dict[str, Any]:
        """Capture model, decorator, combo, and observer state for command rollback."""
        telemetry_events = list(self.telemetry.events)
        ingested = list(self.telemetry_sink.ingested_events)
        return {
            "player": self.player,
            "enemy": self.enemy,
            "player_nodes": self._character_snapshot(self.player),
            "enemy_nodes": self._character_snapshot(self.enemy),
            "hud_events": list(self.hud.events),
            "telemetry_events": telemetry_events,
            "telemetry_ingested": ingested,
            "shield_broken_now": self.shield_broken_now,
            "shield_broken_targets": list(self._shield_broken_targets),
            "combo": self.combo_tracker.snapshot(),
            "last_is_critical": self.last_is_critical,
            "troll_shield_cooldown": self._troll_shield_cooldown,
            "last_ai_action": self.last_ai_action,
            "rng_state": self.rng.getstate(),
        }

    @staticmethod
    def _restore_nodes(nodes: list[tuple[Any, dict[str, Any]]]) -> None:
        for node, values in nodes:
            restored = dict(values)
            weapon_state = restored.pop("_weapon_state", None)
            node.__dict__.clear()
            node.__dict__.update(restored)
            if weapon_state is not None:
                node.weapon.__dict__.clear()
                node.weapon.__dict__.update(weapon_state)

    def restore_state(self, snapshot: dict[str, Any]) -> None:
        """Restore a previously captured exact state, including wrapper identities."""
        self.player = snapshot["player"]
        self.enemy = snapshot["enemy"]
        self._restore_nodes(snapshot["player_nodes"])
        self._restore_nodes(snapshot["enemy_nodes"])
        self.hud.events[:] = snapshot["hud_events"]
        self.telemetry.events[:] = snapshot["telemetry_events"]
        self.telemetry_sink.ingested_events[:] = snapshot["telemetry_ingested"]
        self.shield_broken_now = snapshot["shield_broken_now"]
        self._shield_broken_targets[:] = snapshot["shield_broken_targets"]
        self.combo_tracker.restore(snapshot["combo"])
        self.last_is_critical = snapshot["last_is_critical"]
        self._troll_shield_cooldown = snapshot["troll_shield_cooldown"]
        self.last_ai_action = snapshot["last_ai_action"]
        self.rng.setstate(snapshot["rng_state"])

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
            "Ashen Siege Cannon": "cannon",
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
            "shield_broken_targets": list(self._shield_broken_targets),
            "enemy_shield_broken_now": "enemy" in self._shield_broken_targets,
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
            "combo_streak": self.combo_tracker.combo_streak,
            "combo_threshold": self.combo_tracker.threshold,
            "last_is_critical": self.last_is_critical,
            "can_undo": bool(self.command_invoker.undo_stack),
            "can_redo": bool(self.command_invoker.redo_stack),
            "history_count": len(self.command_invoker.undo_stack),
            "command_log": self.command_invoker.history_summary(),
            "telemetry_events": list(self.telemetry.events),
            "enemy_guard_active": self._troll_character().guard_active,
            "enemy_has_shield": (
                (enemy_shield := self._find_decorator(self.enemy, ShieldDecorator)) is not None
                and enemy_shield.is_active
            ),
            "enemy_shield_hits_left": (
                enemy_shield.remaining_hits if enemy_shield is not None and enemy_shield.is_active else 0
            ),
            "last_ai_action": self.last_ai_action,
        }
        self.shield_broken_now = False
        self._shield_broken_targets.clear()
        return status

    def _execute_player_attack(self) -> CommandResult:
        weapon_key = self._weapon_key(self.player)
        is_critical = self.combo_tracker.record_attack(weapon_key)
        damage = self.player.get_attack_damage(self.enemy.armor)
        if is_critical:
            damage = max(1, round(damage * 1.75))
        self.enemy.take_damage(damage)
        enemy_shield = self._find_decorator(self.enemy, ShieldDecorator)
        if enemy_shield is not None and enemy_shield.remaining_hits == 0:
            self.enemy = self.enemy.unwrap_decorator(ShieldDecorator)
            self._mark_shield_broken("enemy")
            self._troll_shield_cooldown = 2
        self.last_is_critical = is_critical
        message = self.player.perform_attack()
        if is_critical:
            message += " CRITICAL HIT!"
        if self._game_is_over():
            self.last_ai_action = "none"
        else:
            message += f" {self._troll_ai_turn()}"
        return CommandResult(
            "attack",
            message,
            is_critical,
            {"damage": damage, "weapon_key": WeaponComboTracker.normalize_key(weapon_key)},
        )

    def _troll_ai_turn(self) -> str:
        troll = self._troll_character()
        troll.guard_active = False
        if self._troll_shield_cooldown > 0:
            self._troll_shield_cooldown -= 1

        shield = self._find_decorator(self.enemy, ShieldDecorator)
        can_raise_shield = (shield is None or not shield.is_active) and self._troll_shield_cooldown == 0
        actions = ["attack", "guard", "shield"] if can_raise_shield else ["attack", "guard"]
        weights = [6, 3, 2] if can_raise_shield else [7, 3]
        action = self.rng.choices(actions, weights=weights, k=1)[0]
        self.last_ai_action = action

        if action == "attack":
            message, _ = self._perform_troll_attack()
            return message
        if action == "guard":
            troll.guard_active = True
            return "The Troll braces behind its guard; the next hit is halved."

        self.enemy = ShieldDecorator(self.enemy)
        self._troll_shield_cooldown = 2
        return "The Troll raises a ward (3 hits, damage capped at 5)."

    def player_attack(self) -> dict:
        if self._game_is_over():
            return self.get_status()
        command = AttackCommand(self, self._execute_player_attack)
        result = self.command_invoker.execute_command(command)
        return self.get_status(result.message, "Command + Strategy + Decorator + Observer")

    def _perform_troll_attack(self) -> tuple[str, int]:
        troll = self._troll_character()
        troll.guard_active = False
        result = self.enemy.attack(self.player)
        shield = self._find_decorator(self.player, ShieldDecorator)
        message = f"{self.enemy.name} counter-attacks: {result.message}"
        if shield is not None and shield.remaining_hits == 0:
            self._mark_shield_broken("player")
            self.player = self.player.unwrap_decorator(ShieldDecorator)
            message += " Iron Shield shattered."
        return message, result.damage_dealt

    def _execute_enemy_attack(self) -> CommandResult:
        self.last_ai_action = "attack"
        message, damage = self._perform_troll_attack()
        return CommandResult("enemy_attack", message, metadata={"damage": damage})

    def enemy_attack(self) -> dict:
        if self._game_is_over():
            return self.get_status()
        if self._troll_shield_cooldown > 0:
            self._troll_shield_cooldown -= 1
        result = self.command_invoker.execute_command(AttackCommand(self, self._execute_enemy_attack, "enemy_attack"))
        return self.get_status(result.message, "Command + Decorator + Observer")

    def switch_weapon(self, weapon_name: str) -> dict:
        weapons = {
            "sword": SwordBehavior,
            "knife": KnifeBehavior,
            "bow": BowAndArrowBehavior,
            "cannon": WeaponAdapter,
            "adapted_cannon": WeaponAdapter,
        }
        weapon_type = weapons.get(weapon_name)
        if weapon_type is None or self._game_is_over():
            return self.get_status("Unknown weapon." if weapon_type is None else "", "")

        def equip() -> CommandResult:
            self.player.set_weapon(weapon_type())
            self.combo_tracker.reset()
            self.last_is_critical = False
            return CommandResult("equip_weapon", f"{self.player.name} switched weapon to {weapon_name.upper()}!")

        result = self.command_invoker.execute_command(EquipWeaponCommand(self, equip, weapon_name))
        return self.get_status(result.message, "Command + Strategy + Adapter")

    def apply_decorator(self, buff: str, remove: bool = False) -> dict:
        if self._game_is_over():
            return self.get_status()
        decorators = {"shield": ShieldDecorator, "aura": MagicAuraDecorator}
        decorator_type = decorators.get(buff)
        if decorator_type is None:
            return self.get_status("Buff already active!", "Decorator")
        active = self.player.has_decorator(decorator_type)
        if remove and not active:
            return self.get_status("Buff not active!", "Decorator")
        if not remove and active:
            return self.get_status("Buff already active!", "Decorator")

        def apply() -> CommandResult:
            if remove:
                self.player = self.player.unwrap_decorator(decorator_type)
                return CommandResult("remove_decorator", f"Removed {buff}.", metadata={"decorator": buff})
            self.player = decorator_type(self.player)
            return CommandResult("apply_decorator", f"Applied {buff}.", metadata={"decorator": buff})

        result = self.command_invoker.execute_command(ApplyDecoratorCommand(self, apply, buff))
        if remove:
            message = f"Removed {buff}."
        else:
            message = (
                "Equipped Iron Shield (3 hits, caps damage at 5)!"
                if buff == "shield"
                else "Activated Flaming Magic Aura (+10 Fire Damage)!"
            )
        return self.get_status(message, "Command + Decorator")

    def switch_character(self, role: str) -> dict:
        if not self.enemy.is_alive:
            return self.get_status()

        def switch() -> CommandResult:
            self.player = self.registry.switch_character(self.player, role)
            self.combo_tracker.reset()
            self.last_is_critical = False
            return CommandResult("switch_character", f"Switched hero class to {role.lower()}.")

        result = self.command_invoker.execute_command(StateCommand(self, "switch_character", switch))
        return self.get_status(result.message, "Command + Factory Method")

    def undo(self) -> dict:
        result = self.command_invoker.undo_last()
        return self.get_status(result.message if result else "Nothing to undo.", "Command")

    def redo(self) -> dict:
        result = self.command_invoker.redo_last()
        return self.get_status(result.message if result else "Nothing to redo.", "Command")

    def reset(self) -> dict:
        self.command_invoker.clear()
        self._spawn_initial_characters()
        return self.get_status("New characters spawned via Factories!", "Factory Method")
