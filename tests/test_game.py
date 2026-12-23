import unittest
import random

from app import create_app
from src.character_factory import (
    ArcherFactory,
    CharacterFactoryRegistry,
    KnightFactory,
    RagnarFactory,
    RogueFactory,
    TrollFactory,
    ValkyrieFactory,
)
from src.characters import Archer, CharacterObserver, Knight, Ragnar, Rogue, Troll, Valkyrie
from src.decorators import HealingElixirDecorator, MagicAuraDecorator, ShieldDecorator
from src.engine import GameEngine
from src.patterns.adapter import (
    ExternalTelemetrySink,
    LegacySiegeCannon,
    TelemetryObserverAdapter,
    WeaponAdapter,
)
from src.patterns.command import WeaponComboTracker
from src.weapons import (
    AxeBehavior,
    BowAndArrowBehavior,
    ClubBehavior,
    KnifeBehavior,
    SwordBehavior,
    ValkyrieSpearBehavior,
    WarhammerBehavior,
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

    def test_factory_registers_observers_without_emitting_hud_events(self):
        observer = MockObserver()
        character = KnightFactory().spawn_character("Arthur", observers=[observer])
        self.assertEqual(observer.updates, [])
        self.assertIn(observer, character.observers)
        character.take_damage(1)
        self.assertEqual(observer.updates, [("Arthur", 119)])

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
        self.assertEqual((character.role, character.health, character.max_health, character.armor),
                         ("troll", 300, 300, 3))
        self.assertIsInstance(character.weapon, ClubBehavior)

    def test_valkyrie_factory_defaults(self):
        character = ValkyrieFactory().spawn_character("Astrid")
        self.assertIsInstance(character, Valkyrie)
        self.assertEqual((character.role, character.health, character.armor), ("valkyrie", 108, 3))
        self.assertIsInstance(character.weapon, ValkyrieSpearBehavior)

    def test_ragnar_factory_defaults(self):
        character = RagnarFactory().spawn_character("Ragnar")
        self.assertIsInstance(character, Ragnar)
        self.assertEqual((character.role, character.health, character.armor), ("ragnar", 160, 7))
        self.assertIsInstance(character.weapon, AxeBehavior)

    def test_concrete_character_defaults_are_distinct(self):
        characters = [Knight("K"), Valkyrie("V"), Ragnar("R"), Archer("A"), Rogue("Q"), Troll("T")]
        self.assertEqual(
            [(item.health, item.armor, item.role) for item in characters],
            [
                (120, 4, "knight"), (108, 3, "valkyrie"), (160, 7, "ragnar"),
                (95, 2, "archer"), (90, 1, "rogue"), (300, 3, "troll"),
            ],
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
        self.assertEqual(CharacterFactoryRegistry().available_heroes(), ["knight", "valkyrie", "ragnar"])
        with self.assertRaises(ValueError):
            CharacterFactoryRegistry().get_factory("troll")

    def test_initial_heroes_have_distinct_default_names(self):
        engine = GameEngine()
        self.assertEqual(
            {role: hero.name for role, hero in engine.heroes.items()},
            {"knight": "Arthur", "valkyrie": "Valkyrie", "ragnar": "Ragnar"},
        )

    def test_switch_character_uses_role_name_and_preserves_observers(self):
        observer = MockObserver()
        current = KnightFactory().spawn_character("Arthur", observers=[observer])
        switched = CharacterFactoryRegistry().switch_character(current, "valkyrie", level=2)
        self.assertEqual((switched.name, switched.role, switched.health), ("Valkyrie", "valkyrie", 118))
        self.assertIs(switched.observers[0], observer)
        self.assertEqual(observer.updates, [])
        switched.take_damage(1)
        self.assertEqual(observer.updates[-1], ("Valkyrie", 117))

    def test_club_stats_and_damage(self):
        club = ClubBehavior()
        self.assertEqual((club.name, club.attack_type, club.base_damage, club.armor_penetration),
                         ("Troll Club", "melee", 20, 20))
        self.assertEqual(club.calculate_damage(7), 20)

    def test_roster_special_weapons_and_troll_damage(self):
        troll = TrollFactory().spawn_character("Grag")
        heroes = [
            KnightFactory().spawn_character("Arthur"),
            ValkyrieFactory().spawn_character("Astrid"),
            RagnarFactory().spawn_character("Ragnar"),
        ]
        self.assertEqual([hero.role for hero in heroes], ["knight", "valkyrie", "ragnar"])
        self.assertEqual([hero.weapon.name for hero in heroes], ["Sword", "Spear", "Axe"])
        self.assertEqual([hero.weapon.base_damage for hero in heroes], [10, 10, 10])
        self.assertEqual(troll.max_health, 300)

        for hero in heroes:
            troll_damage = troll.get_attack_damage(hero.armor)
            hero_damage = hero.get_attack_damage(troll.armor)
            self.assertEqual((troll_damage, hero_damage), (20, 10))

    def test_existing_weapon_damage_behavior(self):
        self.assertEqual(SwordBehavior().calculate_damage(4), 9)
        self.assertEqual(BowAndArrowBehavior().calculate_damage(4), 10)
        self.assertEqual(KnifeBehavior().base_damage, 10)
        self.assertEqual(AxeBehavior().name, "Axe")

    def test_aura_attack_uses_decorator_damage(self):
        player = MagicAuraDecorator(KnightFactory().spawn_character("Arthur"))
        target = TrollFactory().spawn_character("Grag")
        result = player.attack(target)
        self.assertEqual(result.damage_dealt, 20)
        self.assertEqual(target.health, target.max_health - 20)

    def test_healing_elixir_caps_health_and_notifies_observers(self):
        observer = MockObserver()
        hero = KnightFactory().spawn_character("Arthur", observers=[observer])
        hero.take_damage(30)
        elixir = HealingElixirDecorator(hero)
        healed = elixir.drink()
        self.assertEqual((healed, hero.health), (30, hero.max_health))
        self.assertEqual(observer.updates[-1], ("Arthur", 120))
        with self.assertRaises(ValueError):
            elixir.drink()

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
        self.assertEqual(data["enemy_max_hp"], 300)
        self.assertEqual(data["hero_role"], "knight")
        self.assertEqual(data["available_heroes"], ["knight", "valkyrie", "ragnar"])
        self.assertEqual(data["alive_heroes"], ["knight", "valkyrie", "ragnar"])
        self.assertEqual(data["dead_heroes"], [])
        self.assertEqual(data["attack_damage"], 10)
        self.assertEqual(data["available_weapons"], ["knife", "bow", "sword"])
        self.assertEqual(data["player_name"], "Arthur")
        self.assertIn("hud_events", data)
        self.assertIn("outcome_message", data)

    def test_weapon_endpoint_switches_strategy(self):
        data = self.client.post("/api/weapon", json={"weapon": "bow"}).get_json()
        self.assertEqual(data["weapon"], "bow")
        self.assertEqual(self.engine.player.weapon.name, "Bow")
        self.assertEqual(self.engine.player.weapon.base_damage, 10)

    def test_decorate_endpoint_adds_shield(self):
        data = self.client.post("/api/decorate", json={"buff": "shield"}).get_json()
        self.assertTrue(data["has_shield"])
        self.assertEqual(data["shield_hits_left"], 2)
        self.assertEqual(data["player_hp"], 115)

    def test_decorate_endpoint_adds_aura(self):
        data = self.client.post("/api/decorate", json={"buff": "aura"}).get_json()
        self.assertTrue(data["has_aura"])
        self.assertEqual(data["player_hp"], 100)

    def test_attack_endpoint_uses_aura_bonus_from_decorator(self):
        self.client.post("/api/decorate", json={"buff": "aura"})
        data = self.client.post("/api/attack", json={}).get_json()
        self.assertEqual(data["attack_damage"], 20)
        self.assertEqual(data["enemy_hp"], 280)

    def test_enemy_attack_uses_troll_club_strategy(self):
        data = self.client.post("/api/enemy_attack", json={}).get_json()
        self.assertEqual((data["player_hp"], data["hero_role"]), (100, "knight"))
        self.assertEqual(data["log"].split(":")[0], "Grag the Troll counter-attacks")

    def test_enemy_attack_breaks_and_unwraps_shield(self):
        self.client.post("/api/decorate", json={"buff": "shield"})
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

    def test_switch_character_endpoint_uses_distinct_name_and_preserves_observers(self):
        data = self.client.post("/api/switch_character", json={"role": "valkyrie"}).get_json()
        self.assertEqual((data["player_name"], data["hero_role"]), ("Valkyrie", "valkyrie"))
        self.assertIsInstance(self.engine.player, Valkyrie)
        self.assertIn(self.engine.hud, self.engine.player.observers)
        self.assertEqual(data["hud_events"], [])
        self.assertEqual(data["weapon"], "spear")
        ragnar = self.client.post("/api/switch_character", json={"role": "ragnar"}).get_json()
        self.assertEqual((ragnar["player_name"], ragnar["weapon"]), ("Ragnar", "axe"))

    def test_switch_character_rejects_unknown_role(self):
        response = self.client.post("/api/switch_character", json={"role": "wizard"})
        self.assertEqual(response.status_code, 400)

    def test_reset_restores_initial_characters_and_status(self):
        for _ in range(3):
            self.client.post("/api/attack", json={})
        self.client.post("/api/decorate", json={"buff": "elixir"})
        self.client.post("/api/switch_character", json={"role": "ragnar"})
        data = self.client.post("/api/reset", json={}).get_json()
        self.assertEqual((data["hero_role"], data["player_hp"], data["enemy_hp"]), ("knight", 120, 300))
        self.assertFalse(data["has_aura"])
        self.assertFalse(data["has_shield"])
        self.assertFalse(data["healing_elixir_used"])
        self.assertFalse(data["healing_elixir_unlocked"])
        self.assertEqual(data["attacks_landed"], 0)

    def test_victory_status_and_game_over_guard(self):
        self.engine.enemy.health = 10
        data = self.client.post("/api/attack", json={}).get_json()
        self.assertEqual((data["outcome"], data["outcome_message"]), ("victory", "You saved the town"))
        self.assertTrue(data["game_over"])

    def test_defeat_status_and_game_over_guard(self):
        for hero in self.engine.heroes.values():
            hero.health = 1
        for _ in range(3):
            data = self.client.post("/api/enemy_attack", json={}).get_json()
        self.assertEqual((data["outcome"], data["outcome_message"]), ("defeat", "Game Over"))
        self.assertEqual(data["dead_heroes"], ["knight", "valkyrie", "ragnar"])
        self.assertEqual(data["alive_heroes"], [])
        guarded = self.client.post("/api/enemy_attack", json={}).get_json()
        self.assertEqual(guarded["outcome"], "defeat")
        self.assertEqual(guarded["enemy_hp"], data["enemy_hp"])
        restored = self.client.post("/api/undo", json={}).get_json()
        self.assertEqual((restored["outcome"], restored["hero_role"]), (None, "ragnar"))
        self.assertEqual(restored["alive_heroes"], ["ragnar"])

    def test_root_endpoint_renders_game_page(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        page = response.get_data(as_text=True)
        self.assertIn('data-hero-role="valkyrie"', page)
        self.assertIn('data-hero-role="ragnar"', page)
        self.assertIn('id="valkyrie-art"', page)
        self.assertIn('id="ragnar-art"', page)
        self.assertIn("Switch to Valkyrie", page)
        self.assertIn("weapon:'axe'", page)
        self.assertIn("weapon:'spear'", page)
        self.assertIn("Rage Attack", page)
        self.assertIn("Elixir +40 HP", page)
        self.assertNotIn("weapon:'cannon'", page)
        self.assertNotIn("Troll Attacks", page)

    def test_special_two_hit_unlock_rage_damage_and_counter(self):
        self.engine.player.max_health = 500
        self.engine.player.health = 500
        self.client.post("/api/decorate", json={"buff": "aura"})
        first = self.client.post("/api/attack", json={}).get_json()
        self.assertEqual(first["special_hits"], 1)
        self.assertFalse(first["rage_unlocked"])
        second = self.client.post("/api/attack", json={}).get_json()
        self.assertEqual(second["special_hits"], 2)
        self.assertTrue(second["rage_unlocked"])
        self.assertTrue(second["last_is_critical"])
        before_hp = second["enemy_hp"]
        rage = self.client.post("/api/rage_attack", json={}).get_json()
        self.assertEqual(before_hp - rage["enemy_hp"], 30)
        self.assertEqual(rage["special_hits"], 0)
        self.assertFalse(rage["rage_unlocked"])
        self.assertEqual(rage["player_hp"], 420)

    def test_healing_elixir_unlock_heal_counter_and_one_time_use(self):
        self.engine.player.max_health = 200
        self.engine.player.health = 200
        locked = self.client.post("/api/decorate", json={"buff": "elixir"}).get_json()
        self.assertFalse(locked["healing_elixir_unlocked"])
        self.assertEqual(locked["player_hp"], 200)
        for _ in range(3):
            unlocked = self.client.post("/api/attack", json={}).get_json()
        self.assertEqual(unlocked["attacks_landed"], 3)
        self.assertTrue(unlocked["healing_elixir_unlocked"])
        used = self.client.post("/api/decorate", json={"buff": "elixir"}).get_json()
        self.assertTrue(used["healing_elixir_used"])
        self.assertFalse(used["healing_elixir_unlocked"])
        self.assertEqual(used["player_hp"], 160)
        self.assertTrue(any("Arthur HP updated -> 180" in event for event in used["hud_events"]))
        before_hp = used["player_hp"]
        reused = self.client.post("/api/decorate", json={"buff": "elixir"}).get_json()
        self.assertEqual(reused["player_hp"], before_hp)
        self.assertIn("already been used", reused["log"])

    def test_basic_weapons_do_not_build_special_hits_or_combo(self):
        self.client.post("/api/weapon", json={"weapon": "knife"})
        knife = self.client.post("/api/attack", json={}).get_json()
        self.assertEqual((knife["enemy_hp"], knife["special_hits"]), (290, 0))
        self.client.post("/api/weapon", json={"weapon": "bow"})
        bow = self.client.post("/api/attack", json={}).get_json()
        self.assertEqual((bow["enemy_hp"], bow["special_hits"]), (280, 0))
        self.assertFalse(bow["last_is_critical"])

    def test_undo_restores_equipment_decorator_and_game_over(self):
        self.client.post("/api/weapon", json={"weapon": "bow"})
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
        broken = self.client.post("/api/enemy_attack", json={}).get_json()
        self.assertTrue(broken["shield_broken_now"])
        restored = self.client.post("/api/undo", json={}).get_json()
        self.assertTrue(restored["has_shield"])
        self.assertEqual(restored["shield_hits_left"], 1)
        self.assertFalse(restored["shield_broken_now"])

    def test_cannon_is_not_a_playable_weapon(self):
        data = self.client.post("/api/weapon", json={"weapon": "cannon"}).get_json()
        self.assertEqual(data["weapon"], "sword")
        self.assertEqual(data["log"], "Unknown weapon.")

    def test_every_player_action_triggers_fixed_troll_counterattack(self):
        attack = self.client.post("/api/attack", json={}).get_json()
        self.assertEqual(attack["last_ai_action"], "attack")
        self.assertEqual(attack["player_hp"], 100)
        self.assertEqual(self.engine.enemy.get_attack_damage(self.engine.player.armor), 20)

    def test_command_undo_restores_fixed_counterattack_state(self):
        engine = GameEngine(random.Random(5))
        self.app.config["GAME_ENGINE"] = engine
        switched = self.client.post("/api/switch_character", json={"role": "ragnar"}).get_json()
        self.assertEqual(switched["hero_role"], "ragnar")
        self.assertEqual(switched["player_max_hp"], 160)
        self.assertIn(engine.hud, engine.player.observers)

        guarded = self.client.post("/api/attack", json={}).get_json()
        self.assertEqual(guarded["player_hp"], 140)
        undone = self.client.post("/api/undo", json={}).get_json()
        self.assertEqual(undone["hero_role"], "ragnar")
        self.assertEqual(undone["enemy_hp"], 300)
        self.assertFalse(undone["enemy_guard_active"])
        redone = self.client.post("/api/redo", json={}).get_json()
        self.assertFalse(redone["enemy_guard_active"])
        self.assertEqual(redone["player_hp"], guarded["player_hp"])

    def test_ko_auto_switches_and_undo_restores_roster_state(self):
        self.engine.player.health = 20
        fallen = self.client.post("/api/enemy_attack", json={}).get_json()
        self.assertEqual((fallen["hero_role"], fallen["player_hp"], fallen["outcome"]),
                         ("valkyrie", 108, None))
        self.assertEqual((fallen["dead_heroes"], fallen["auto_switched_from"]), (["knight"], "knight"))

        restored = self.client.post("/api/undo", json={}).get_json()
        self.assertEqual((restored["hero_role"], restored["player_hp"], restored["outcome"]),
                         ("knight", 20, None))
        self.assertEqual(restored["dead_heroes"], [])
        redone = self.client.post("/api/redo", json={}).get_json()
        self.assertEqual((redone["hero_role"], redone["dead_heroes"]), ("valkyrie", ["knight"]))

    def test_player_attack_can_trigger_auto_switch_and_undo_exactly(self):
        self.engine.rng = random.Random(1)
        self.engine.player.health = 20
        attacked = self.client.post("/api/attack", json={}).get_json()
        self.assertEqual(attacked["last_ai_action"], "attack")
        self.assertEqual((attacked["hero_role"], attacked["dead_heroes"]), ("valkyrie", ["knight"]))
        self.assertIn("Arthur died! Switching to Valkyrie...", attacked["log"])
        undone = self.client.post("/api/undo", json={}).get_json()
        self.assertEqual((undone["hero_role"], undone["player_hp"], undone["enemy_hp"]), ("knight", 20, 300))
        self.assertEqual(undone["dead_heroes"], [])

    def test_special_weapons_are_exclusive_and_re_equip_on_switch(self):
        self.client.post("/api/switch_character", json={"role": "valkyrie"})
        self.assertEqual(
            self.client.get("/api/state").get_json()["available_weapons"],
            ["knife", "bow", "spear"],
        )
        valkyrie = self.client.post("/api/weapon", json={"weapon": "axe"}).get_json()
        self.assertEqual(valkyrie["weapon"], "spear")
        self.client.post("/api/switch_character", json={"role": "ragnar"})
        self.assertEqual(self.client.get("/api/state").get_json()["weapon"], "axe")
        self.client.post("/api/weapon", json={"weapon": "knife"})
        self.client.post("/api/switch_character", json={"role": "knight"})
        self.assertEqual(self.client.get("/api/state").get_json()["weapon"], "sword")
        self.client.post("/api/switch_character", json={"role": "valkyrie"})
        self.assertEqual(self.client.get("/api/state").get_json()["weapon"], "spear")
        self.client.post("/api/switch_character", json={"role": "ragnar"})
        self.assertEqual(self.client.get("/api/state").get_json()["weapon"], "axe")
        self.assertIsInstance(self.engine.heroes["valkyrie"].weapon, ValkyrieSpearBehavior)
        self.assertIsInstance(self.engine.heroes["ragnar"].weapon, AxeBehavior)
        self.assertIsNot(self.engine.heroes["valkyrie"].weapon, self.engine.heroes["ragnar"].weapon)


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
