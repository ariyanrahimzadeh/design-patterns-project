import unittest

from app import create_app
from src.character_factory import (
    ArcherFactory,
    CharacterFactoryRegistry,
    KnightFactory,
    RogueFactory,
    TrollFactory,
)
from src.characters import Archer, CharacterObserver, Knight, Rogue, Troll
from src.decorators import MagicAuraDecorator, ShieldDecorator
from src.engine import GameEngine
from src.patterns.adapter import (
    ExternalTelemetrySink,
    LegacySiegeCannon,
    TelemetryObserverAdapter,
    WeaponAdapter,
)
from src.patterns.command import WeaponComboTracker
from src.weapons import (
    BowAndArrowBehavior,
    ClubBehavior,
    KnifeBehavior,
    SwordBehavior,
)


class MockObserver(CharacterObserver):
    def __init__(self):
        self.updates = []

    def update(self, character_name: str, health: int) -> None:
        self.updates.append((character_name, health))


class TestFactoriesAndCharacters(unittest.TestCase):
    def test_factory_rejects_empty_name(self):
        with self.assertRaises(ValueError):
            KnightFactory().spawn_character("  ")

    def test_factory_trims_character_name(self):
        self.assertEqual(KnightFactory().spawn_character("  Arthur  ").name, "Arthur")

    def test_factory_rejects_level_below_one(self):
        with self.assertRaises(ValueError):
            KnightFactory().spawn_character("Arthur", level=0)

    def test_factory_level_scales_max_health_health_and_armor(self):
        character = KnightFactory().spawn_character("Arthur", level=4)
        self.assertEqual((character.health, character.max_health, character.armor), (150, 150, 7))

    def test_factory_notifies_observers_on_initial_spawn(self):
        observer = MockObserver()
        character = KnightFactory().spawn_character("Arthur", observers=[observer])
        self.assertEqual(observer.updates, [("Arthur", 120)])
        self.assertIn(observer, character.observers)

    def test_knight_factory_defaults(self):
        character = KnightFactory().spawn_character("Arthur")
        self.assertIsInstance(character, Knight)
        self.assertEqual((character.role, character.health, character.armor), ("knight", 120, 4))
        self.assertIsInstance(character.weapon, SwordBehavior)

    def test_archer_factory_defaults(self):
        character = ArcherFactory().spawn_character("Robin")
        self.assertIsInstance(character, Archer)
        self.assertEqual((character.role, character.health, character.armor), ("archer", 95, 2))
        self.assertIsInstance(character.weapon, BowAndArrowBehavior)

    def test_rogue_factory_defaults(self):
        character = RogueFactory().spawn_character("Shade")
        self.assertIsInstance(character, Rogue)
        self.assertEqual((character.role, character.health, character.armor), ("rogue", 90, 1))
        self.assertIsInstance(character.weapon, KnifeBehavior)

    def test_troll_factory_defaults(self):
        character = TrollFactory().spawn_character("Grag")
        self.assertIsInstance(character, Troll)
        self.assertEqual((character.role, character.health, character.armor), ("troll", 130, 3))
        self.assertIsInstance(character.weapon, ClubBehavior)

    def test_concrete_character_defaults_are_distinct(self):
        characters = [Knight("K"), Archer("A"), Rogue("R"), Troll("T")]
        self.assertEqual(
            [(item.health, item.armor, item.role) for item in characters],
            [(120, 4, "knight"), (95, 2, "archer"), (90, 1, "rogue"), (130, 3, "troll")],
        )

    def test_character_decorator_delegates_role(self):
        archer = MagicAuraDecorator(ArcherFactory().spawn_character("Robin"))
        self.assertEqual(archer.role, "archer")

    def test_registry_gets_roles_case_insensitively(self):
        registry = CharacterFactoryRegistry()
        self.assertIsInstance(registry.get_factory("ARCHER"), ArcherFactory)

    def test_registry_rejects_unknown_role(self):
        with self.assertRaises(ValueError):
            CharacterFactoryRegistry().get_factory("wizard")

    def test_available_heroes_excludes_enemy_type(self):
        self.assertEqual(CharacterFactoryRegistry().available_heroes(), ["knight", "archer", "rogue"])

    def test_switch_character_preserves_name_and_observers(self):
        observer = MockObserver()
        current = KnightFactory().spawn_character("Arthur", observers=[observer])
        switched = CharacterFactoryRegistry().switch_character(current, "rogue", level=2)
        self.assertEqual((switched.name, switched.role, switched.health), ("Arthur", "rogue", 100))
        self.assertIs(switched.observers[0], observer)
        self.assertEqual(observer.updates[-1], ("Arthur", 100))

    def test_club_stats_and_damage(self):
        club = ClubBehavior()
        self.assertEqual((club.name, club.attack_type, club.base_damage, club.armor_penetration),
                         ("Heavy Club", "melee", 16, 1))
        self.assertEqual(club.calculate_damage(4), 13)

    def test_existing_weapon_damage_behavior(self):
        self.assertEqual(SwordBehavior().calculate_damage(4), 13)
        self.assertEqual(BowAndArrowBehavior().calculate_damage(4), 14)

    def test_aura_attack_uses_decorator_damage(self):
        player = MagicAuraDecorator(KnightFactory().spawn_character("Arthur"))
        target = TrollFactory().spawn_character("Grag")
        result = player.attack(target)
        self.assertEqual(result.damage_dealt, 24)
        self.assertEqual(target.health, target.max_health - 24)

    def test_shield_decorator_caps_three_hits(self):
        player = ShieldDecorator(KnightFactory().spawn_character("Arthur"))
        for expected in (115, 110, 105):
            player.take_damage(20)
            self.assertEqual(player.health, expected)
        self.assertEqual(player.remaining_hits, 0)


class TestGameAPI(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.client = self.app.test_client()
        self.engine = self.app.config["GAME_ENGINE"]

    def test_state_endpoint_exposes_required_and_added_fields(self):
        response = self.client.get("/api/state")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["player_max_hp"], 120)
        self.assertEqual(data["enemy_max_hp"], 130)
        self.assertEqual(data["hero_role"], "knight")
        self.assertEqual(data["available_heroes"], ["knight", "archer", "rogue"])
        self.assertEqual(data["attack_damage"], 14)
        self.assertIn("hud_events", data)
        self.assertIn("outcome_message", data)

    def test_weapon_endpoint_switches_strategy(self):
        data = self.client.post("/api/weapon", json={"weapon": "bow"}).get_json()
        self.assertEqual(data["weapon"], "bow")
        self.assertEqual(self.engine.player.weapon.name, "Bow & Arrow")

    def test_decorate_endpoint_adds_shield(self):
        data = self.client.post("/api/decorate", json={"buff": "shield"}).get_json()
        self.assertTrue(data["has_shield"])
        self.assertEqual(data["shield_hits_left"], 3)

    def test_decorate_endpoint_adds_aura(self):
        data = self.client.post("/api/decorate", json={"buff": "aura"}).get_json()
        self.assertTrue(data["has_aura"])

    def test_attack_endpoint_uses_aura_bonus_from_decorator(self):
        self.client.post("/api/decorate", json={"buff": "aura"})
        data = self.client.post("/api/attack", json={}).get_json()
        self.assertEqual(data["attack_damage"], 24)
        self.assertEqual(data["enemy_hp"], 106)

    def test_enemy_attack_uses_troll_club_strategy(self):
        data = self.client.post("/api/enemy_attack", json={}).get_json()
        self.assertEqual(data["player_hp"], 107)

    def test_enemy_attack_breaks_and_unwraps_shield(self):
        self.client.post("/api/decorate", json={"buff": "shield"})
        for _ in range(2):
            self.client.post("/api/enemy_attack", json={})
        data = self.client.post("/api/enemy_attack", json={}).get_json()
        self.assertTrue(data["shield_broken_now"])
        self.assertFalse(data["has_shield"])
        self.assertNotIn("Iron Shield", data["player_desc"])
        self.assertFalse(self.engine.player.has_decorator(ShieldDecorator))

    def test_shield_unwrap_preserves_other_decorators(self):
        self.client.post("/api/decorate", json={"buff": "aura"})
        self.client.post("/api/decorate", json={"buff": "shield"})
        for _ in range(3):
            data = self.client.post("/api/enemy_attack", json={}).get_json()
        self.assertTrue(data["has_aura"])
        self.assertTrue(self.engine.player.has_decorator(MagicAuraDecorator))
        self.assertFalse(self.engine.player.has_decorator(ShieldDecorator))

    def test_switch_character_endpoint_preserves_name_and_hud(self):
        data = self.client.post("/api/switch_character", json={"role": "archer"}).get_json()
        self.assertEqual((data["player_name"], data["hero_role"]), ("Arthur", "archer"))
        self.assertIsInstance(self.engine.player, Archer)
        self.assertTrue(any("Arthur HP updated" in event for event in data["hud_events"]))

    def test_switch_character_rejects_unknown_role(self):
        response = self.client.post("/api/switch_character", json={"role": "wizard"})
        self.assertEqual(response.status_code, 400)

    def test_reset_restores_initial_characters_and_status(self):
        self.client.post("/api/switch_character", json={"role": "rogue"})
        data = self.client.post("/api/reset", json={}).get_json()
        self.assertEqual((data["hero_role"], data["player_hp"], data["enemy_hp"]), ("knight", 120, 130))
        self.assertFalse(data["has_aura"])
        self.assertFalse(data["has_shield"])

    def test_victory_status_and_game_over_guard(self):
        self.engine.enemy.health = 14
        data = self.client.post("/api/attack", json={}).get_json()
        self.assertEqual((data["outcome"], data["outcome_message"]), ("victory", "You saved the town"))
        self.assertTrue(data["game_over"])

    def test_defeat_status_and_game_over_guard(self):
        self.engine.player.health = 1
        data = self.client.post("/api/enemy_attack", json={}).get_json()
        self.assertEqual((data["outcome"], data["outcome_message"]), ("defeat", "Game Over"))

    def test_root_endpoint_renders_game_page(self):
        self.assertEqual(self.client.get("/").status_code, 200)

    def test_two_hit_combo_and_weapon_switch_isolation(self):
        first = self.client.post("/api/attack", json={}).get_json()
        self.assertEqual(first["combo_streak"], 1)
        self.assertFalse(first["last_is_critical"])

        self.client.post("/api/weapon", json={"weapon": "bow"})
        switched_attack = self.client.post("/api/attack", json={}).get_json()
        self.assertEqual(switched_attack["combo_streak"], 1)
        self.assertFalse(switched_attack["last_is_critical"])

        self.client.post("/api/weapon", json={"weapon": "sword"})
        isolated_attack = self.client.post("/api/attack", json={}).get_json()
        self.assertEqual(isolated_attack["combo_streak"], 1)
        self.assertFalse(isolated_attack["last_is_critical"])
        critical = self.client.post("/api/attack", json={}).get_json()
        self.assertTrue(critical["last_is_critical"])
        self.assertIn("CRITICAL HIT", critical["log"])
        self.assertEqual(critical["combo_streak"], 0)

    def test_undo_restores_equipment_decorator_and_game_over(self):
        self.client.post("/api/weapon", json={"weapon": "cannon"})
        self.client.post("/api/decorate", json={"buff": "aura"})
        without_aura = self.client.post("/api/undo", json={}).get_json()
        self.assertFalse(without_aura["has_aura"])
        restored_weapon = self.client.post("/api/undo", json={}).get_json()
        self.assertEqual(restored_weapon["weapon"], "sword")

        self.engine.enemy.health = 1
        victory = self.client.post("/api/attack", json={}).get_json()
        self.assertTrue(victory["game_over"])
        restored = self.client.post("/api/undo", json={}).get_json()
        self.assertEqual((restored["enemy_hp"], restored["game_over"]), (1, False))
        redone = self.client.post("/api/redo", json={}).get_json()
        self.assertTrue(redone["game_over"])

    def test_decorator_removal_is_order_independent_and_undoable(self):
        self.client.post("/api/decorate", json={"buff": "aura"})
        self.client.post("/api/decorate", json={"buff": "shield"})
        removed = self.client.post("/api/decorate", json={"buff": "aura", "remove": True}).get_json()
        self.assertFalse(removed["has_aura"])
        self.assertTrue(removed["has_shield"])
        restored = self.client.post("/api/undo", json={}).get_json()
        self.assertTrue(restored["has_aura"])
        self.assertTrue(restored["has_shield"])

    def test_undo_restores_shield_durability_and_broken_state(self):
        self.client.post("/api/decorate", json={"buff": "shield"})
        self.client.post("/api/enemy_attack", json={})
        self.client.post("/api/enemy_attack", json={})
        broken = self.client.post("/api/enemy_attack", json={}).get_json()
        self.assertTrue(broken["shield_broken_now"])
        restored = self.client.post("/api/undo", json={}).get_json()
        self.assertTrue(restored["has_shield"])
        self.assertEqual(restored["shield_hits_left"], 1)
        self.assertFalse(restored["shield_broken_now"])

    def test_adapted_cannon_and_telemetry_are_connected_end_to_end(self):
        data = self.client.post("/api/weapon", json={"weapon": "cannon"}).get_json()
        self.assertEqual(data["weapon"], "cannon")
        attack = self.client.post("/api/attack", json={}).get_json()
        self.assertEqual(attack["enemy_hp"], 100)
        self.assertTrue(any("Grag the Troll HP -> 100" in event for event in attack["telemetry_events"]))
        self.assertEqual(self.engine.telemetry_sink.ingested_events[-1][1], 100)


class TestCommandsAndAdapters(unittest.TestCase):
    def test_combo_tracker_normalizes_weapon_keys_and_resets_streak(self):
        tracker = WeaponComboTracker()
        self.assertFalse(tracker.record_attack(" Ashen Siege Cannon "))
        self.assertTrue(tracker.record_attack("ashen siege cannon"))
        self.assertEqual(tracker.combo_streak, 0)
        self.assertFalse(tracker.record_attack("sword"))
        self.assertEqual(tracker.combo_streak, 1)

    def test_weapon_adapter_obeys_strategy_contract(self):
        adapter = WeaponAdapter(LegacySiegeCannon())
        self.assertEqual(adapter.name, "Ashen Siege Cannon")
        self.assertEqual(adapter.base_damage, 30)
        self.assertEqual(adapter.calculate_damage(10), 28)
        self.assertIn("fired", adapter.use_weapon())

    def test_telemetry_observer_adapter_ingests_and_formats_events(self):
        sink = ExternalTelemetrySink()
        observer = TelemetryObserverAdapter(sink)
        observer.update("Arthur", 20)
        self.assertEqual(sink.ingested_events, [("Arthur", 20, "critical")])
        self.assertIn("TELEMETRY CRITICAL", observer.events[0])

    def test_new_command_clears_redo_history(self):
        engine = GameEngine()
        engine.player_attack()
        self.assertIsNotNone(engine.command_invoker.undo_last())
        engine.switch_weapon("bow")
        self.assertEqual(engine.command_invoker.redo_stack, [])

    def test_command_history_summary_is_serializable(self):
        engine = GameEngine()
        engine.player_attack()
        self.assertEqual(engine.get_status()["history_count"], 1)
        self.assertEqual(engine.command_invoker.history_summary()[0]["action"], "attack")


if __name__ == "__main__":
    unittest.main()
