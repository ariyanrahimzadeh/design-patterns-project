"""Game engine coordinating combat, GoF patterns, and reversible commands."""

from __future__ import annotations

import random
from typing import Any

from src.character_factory import CharacterFactoryRegistry, TrollFactory
from src.characters import CharacterComponent, CharacterObserver, Troll
from src.decorators import (
    CharacterDecorator,
    HealingElixirDecorator,
    MagicAuraDecorator,
    ShieldDecorator,
)
from src.patterns.adapter import ExternalTelemetrySink, TelemetryObserverAdapter
from src.patterns.command import (
    ApplyDecoratorCommand,
    AttackCommand,
    CommandInvoker,
    CommandResult,
    EquipWeaponCommand,
    RageAttackCommand,
    StateCommand,
    WeaponComboTracker,
)
from src.weapons import (
    AxeBehavior,
    BowAndArrowBehavior,
    KnifeBehavior,
    SwordBehavior,
    ValkyrieSpearBehavior,
)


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
        self.heroes: dict[str, CharacterComponent] = {}
        self.dead_heroes: set[str] = set()
        self.auto_switched_from: str | None = None
        self.enemy: CharacterComponent
        self.hud: WebHealthHUD
        self.telemetry_sink = ExternalTelemetrySink()
        self.telemetry = TelemetryObserverAdapter(self.telemetry_sink)
        self.command_invoker = CommandInvoker()
        self.combo_tracker = WeaponComboTracker()
        self.last_is_critical = False
        self.special_hits = 0
        self.attacks_landed = 0
        self.healing_elixir_used = False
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
        hero_names = {"knight": "Arthur", "valkyrie": "Valkyrie", "ragnar": "Ragnar"}
        self.heroes = {
            role: self.registry.get_factory(role).spawn_character(hero_names[role], observers=observers)
            for role in self.registry.available_heroes()
        }
        self.dead_heroes.clear()
        self.auto_switched_from = None
        self.player = self.heroes["knight"]
        self.enemy = TrollFactory().spawn_character("Grag the Troll", observers=observers)
        self.shield_broken_now = False
        self._shield_broken_targets.clear()
        self.combo_tracker.reset()
        self.last_is_critical = False
        self.special_hits = 0
        self.attacks_landed = 0
        self.healing_elixir_used = False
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
        return not self.enemy.is_alive or not self.alive_heroes

    @property
    def alive_heroes(self) -> list[str]:
        return [
            role
            for role in self.registry.available_heroes()
            if role not in self.dead_heroes and self.heroes[role].is_alive
        ]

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

    def _set_active_player(self, character: CharacterComponent) -> None:
        self.player = character
        if character.role in self.heroes:
            self.heroes[character.role] = character

    def _next_alive_hero(self, current_role: str) -> str | None:
        roles = self.registry.available_heroes()
        start = roles.index(current_role)
        for offset in range(1, len(roles) + 1):
            role = roles[(start + offset) % len(roles)]
            if role in self.alive_heroes:
                return role
        return None

    def _handle_hero_death(self, role: str, hero_name: str) -> str:
        self.heroes[role] = self.player
        self.dead_heroes.add(role)
        self.combo_tracker.reset()
        self.special_hits = 0
        next_role = self._next_alive_hero(role)
        self.auto_switched_from = role
        if next_role is None:
            return f"{hero_name} died! No heroes remain."
        self.player = self.heroes[next_role]
        return f"{hero_name} died! Switching to {next_role.title()}..."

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
            "heroes": dict(self.heroes),
            "hero_nodes": {
                role: self._character_snapshot(hero)
                for role, hero in self.heroes.items()
            },
            "dead_heroes": set(self.dead_heroes),
            "auto_switched_from": self.auto_switched_from,
            "enemy": self.enemy,
            "enemy_nodes": self._character_snapshot(self.enemy),
            "hud_events": list(self.hud.events),
            "telemetry_events": telemetry_events,
            "telemetry_ingested": ingested,
            "shield_broken_now": self.shield_broken_now,
            "shield_broken_targets": list(self._shield_broken_targets),
            "combo": self.combo_tracker.snapshot(),
            "last_is_critical": self.last_is_critical,
            "special_hits": self.special_hits,
            "attacks_landed": self.attacks_landed,
            "healing_elixir_used": self.healing_elixir_used,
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
        self.heroes = dict(snapshot["heroes"])
        for nodes in snapshot["hero_nodes"].values():
            self._restore_nodes(nodes)
        self.dead_heroes = set(snapshot["dead_heroes"])
        self.auto_switched_from = snapshot["auto_switched_from"]
        self.enemy = snapshot["enemy"]
        self._restore_nodes(snapshot["enemy_nodes"])
        self.hud.events[:] = snapshot["hud_events"]
        self.telemetry.events[:] = snapshot["telemetry_events"]
        self.telemetry_sink.ingested_events[:] = snapshot["telemetry_ingested"]
        self.shield_broken_now = snapshot["shield_broken_now"]
        self._shield_broken_targets[:] = snapshot["shield_broken_targets"]
        self.combo_tracker.restore(snapshot["combo"])
        self.last_is_critical = snapshot["last_is_critical"]
        self.special_hits = snapshot["special_hits"]
        self.attacks_landed = snapshot["attacks_landed"]
        self.healing_elixir_used = snapshot["healing_elixir_used"]
        self._troll_shield_cooldown = snapshot["troll_shield_cooldown"]
        self.last_ai_action = snapshot["last_ai_action"]
        self.rng.setstate(snapshot["rng_state"])

    def get_status(self, log_message: str = "", pattern_used: str = "") -> dict:
        player_hp = self.player.health
        enemy_hp = self.enemy.health
        alive_heroes = self.alive_heroes
        outcome = "victory" if enemy_hp <= 0 else "defeat" if not alive_heroes else None
        shield = self._find_decorator(self.player, ShieldDecorator)
        weapon_names = {
            "Sword": "sword",
            "Knife": "knife",
            "Bow": "bow",
            "Spear": "spear",
            "Troll Club": "club",
            "Axe": "axe",
        }
        special_weapons = {"knight": "Sword", "valkyrie": "Spear", "ragnar": "Axe"}
        available_weapons = ["knife", "bow", {
            "Sword": "sword",
            "Spear": "spear",
            "Axe": "axe",
        }[special_weapons[self.player.role]]]
        elixir = self._find_decorator(self.player, HealingElixirDecorator)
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
            "alive_heroes": alive_heroes,
            "dead_heroes": [
                role for role in self.registry.available_heroes() if role in self.dead_heroes
            ],
            "auto_switched_from": self.auto_switched_from,
            "attack_damage": self.player.preview_attack_damage(self.enemy.armor),
            "combo_streak": self.special_hits,
            "combo_threshold": self.combo_tracker.threshold,
            "special_hits": self.special_hits,
            "rage_unlocked": self.special_hits >= 2,
            "attacks_landed": self.attacks_landed,
            "healing_elixir_unlocked": (
                self.attacks_landed >= 3 and not self.healing_elixir_used
            ),
            "healing_elixir_used": self.healing_elixir_used,
            "healing_elixir_active": elixir is not None,
            "available_weapons": available_weapons,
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
        special_weapon = {"knight": "Sword", "valkyrie": "Spear", "ragnar": "Axe"}[
            self.player.role
        ]
        is_critical = False
        if weapon_key == special_weapon:
            self.special_hits += 1
            is_critical = self.combo_tracker.record_attack(weapon_key)
        else:
            self.special_hits = 0
            self.combo_tracker.reset()
        self.attacks_landed += 1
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
            {
                "damage": damage,
                "weapon_key": WeaponComboTracker.normalize_key(weapon_key),
                "special_hits": self.special_hits,
            },
        )

    def _troll_ai_turn(self) -> str:
        self.last_ai_action = "attack"
        return self._perform_troll_attack()[0]

    def player_attack(self) -> dict:
        if self._game_is_over():
            return self.get_status()
        command = AttackCommand(self, self._execute_player_attack)
        result = self.command_invoker.execute_command(command)
        return self.get_status(result.message, "Command + Strategy + Decorator + Observer")

    def _execute_rage_attack(self) -> CommandResult:
        if self.special_hits < 2:
            raise ValueError("Rage Attack is not charged.")
        bonus = 10 if self.player.has_decorator(MagicAuraDecorator) else 0
        damage = 20 + bonus
        self.special_hits = 0
        self.combo_tracker.reset()
        self.attacks_landed += 1
        self.enemy.take_damage(damage)
        enemy_shield = self._find_decorator(self.enemy, ShieldDecorator)
        if enemy_shield is not None and enemy_shield.remaining_hits == 0:
            self.enemy = self.enemy.unwrap_decorator(ShieldDecorator)
            self._mark_shield_broken("enemy")
            self._troll_shield_cooldown = 2
        message = f"{self.player.name} unleashes a Rage Attack for {damage} damage!"
        if self._game_is_over():
            self.last_ai_action = "none"
        else:
            message += f" {self._troll_ai_turn()}"
        return CommandResult("rage_attack", message, metadata={"damage": damage})

    def rage_attack(self) -> dict:
        if self._game_is_over() or self.special_hits < 2:
            return self.get_status("Rage Attack is not charged.", "Command")
        result = self.command_invoker.execute_command(
            RageAttackCommand(self, self._execute_rage_attack)
        )
        return self.get_status(result.message, "Command + Strategy + Decorator + Observer")

    def _perform_troll_attack(self) -> tuple[str, int]:
        troll = self._troll_character()
        troll.guard_active = False
        attacked_hero = self.player
        attacked_role = self.player.role
        result = self.enemy.attack(attacked_hero)
        shield = self._find_decorator(self.player, ShieldDecorator)
        message = f"{self.enemy.name} counter-attacks: {result.message}"
        if shield is not None and shield.remaining_hits == 0:
            self._mark_shield_broken("player")
            self._set_active_player(self.player.unwrap_decorator(ShieldDecorator))
            message += " Iron Shield shattered."
        if not attacked_hero.is_alive:
            message += f" {self._handle_hero_death(attacked_role, attacked_hero.name)}"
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
            "spear": ValkyrieSpearBehavior,
            "knife": KnifeBehavior,
            "bow": BowAndArrowBehavior,
            "axe": AxeBehavior,
        }
        special_by_role = {"knight": "sword", "valkyrie": "spear", "ragnar": "axe"}
        weapon_type = weapons.get(weapon_name)
        if weapon_name in weapons and weapon_name not in ("knife", "bow"):
            if special_by_role[self.player.role] != weapon_name:
                weapon_type = None
        if weapon_type is None or self._game_is_over():
            return self.get_status("Unknown weapon." if weapon_type is None else "", "")

        def equip() -> CommandResult:
            self.player.set_weapon(weapon_type())
            self.combo_tracker.reset()
            self.special_hits = 0
            self.last_is_critical = False
            return CommandResult("equip_weapon", f"{self.player.name} switched weapon to {weapon_name.upper()}!")

        result = self.command_invoker.execute_command(EquipWeaponCommand(self, equip, weapon_name))
        return self.get_status(result.message, "Command + Strategy + Adapter")

    def apply_decorator(self, buff: str, remove: bool = False) -> dict:
        if self._game_is_over():
            return self.get_status()
        decorators = {
            "shield": ShieldDecorator,
            "aura": MagicAuraDecorator,
            "elixir": HealingElixirDecorator,
        }
        decorator_type = decorators.get(buff)
        if decorator_type is None:
            return self.get_status("Unknown buff.", "Decorator")
        if buff == "elixir" and remove:
            return self.get_status("Healing Elixir cannot be removed.", "Decorator")
        if buff == "elixir" and self.attacks_landed < 3:
            return self.get_status("Healing Elixir unlocks after 3 landed attacks.", "Decorator")
        if buff == "elixir" and self.healing_elixir_used:
            return self.get_status("Healing Elixir has already been used.", "Decorator")
        active = self.player.has_decorator(decorator_type)
        if remove and not active:
            return self.get_status("Buff not active!", "Decorator")
        if not remove and active:
            return self.get_status("Buff already active!", "Decorator")

        def apply() -> CommandResult:
            if remove:
                self._set_active_player(self.player.unwrap_decorator(decorator_type))
                message = f"Removed {buff}."
            else:
                decorator = decorator_type(self.player)
                self._set_active_player(decorator)
                if buff == "elixir":
                    if not isinstance(decorator, HealingElixirDecorator):
                        raise TypeError("Healing Elixir decorator could not be created.")
                    healed = decorator.drink()
                    self.healing_elixir_used = True
                    message = f"{self.player.name} drinks a Healing Elixir and recovers {healed} HP."
                else:
                    message = f"Applied {buff}."
            if self.enemy.is_alive:
                message += f" {self._troll_ai_turn()}"
            return CommandResult(
                "remove_decorator" if remove else "apply_decorator",
                message,
                metadata={"decorator": buff},
            )

        result = self.command_invoker.execute_command(ApplyDecoratorCommand(self, apply, buff))
        return self.get_status(result.message, "Command + Decorator + Observer")

    def switch_character(self, role: str) -> dict:
        try:
            normalized_role = role.strip().lower()
        except AttributeError as error:
            raise ValueError(f"Unknown hero role: {role}") from error
        available_roles = self.registry.available_heroes()
        if normalized_role not in available_roles:
            raise ValueError(f"Unknown hero role: {role}")
        if not self.enemy.is_alive or normalized_role not in self.alive_heroes:
            return self.get_status("That hero cannot rejoin this battle.", "Factory Method")
        if normalized_role == self.player.role:
            return self.get_status()

        def switch() -> CommandResult:
            self.player = self.heroes[normalized_role]
            special_weapon = {
                "knight": SwordBehavior,
                "valkyrie": ValkyrieSpearBehavior,
                "ragnar": AxeBehavior,
            }[normalized_role]
            self.player.set_weapon(special_weapon())
            self.combo_tracker.reset()
            self.special_hits = 0
            self.last_is_critical = False
            return CommandResult("switch_character", f"Switched hero class to {normalized_role}.")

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
