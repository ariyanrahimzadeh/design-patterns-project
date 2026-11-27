import unittest
import app as game_app
from src.character_factory import KnightFactory, TrollFactory
from src.weapons import KnifeBehavior
from src.characters import CharacterObserver
from src.decorators import ShieldDecorator, MagicAuraDecorator

class MockObserver(CharacterObserver):
    def __init__(self):
        self.last_health = None

    def update(self, character_name: str, health: int) -> None:
        self.last_health = health

class TestGameEngine(unittest.TestCase):
    def test_factory_method_creates_knight(self):
        factory = KnightFactory()
        knight = factory.create_character("Lancelot")
        self.assertEqual(knight.health, 100)
        self.assertIn("Knight", knight.describe())

    def test_strategy_attack_and_switch(self):
        factory = TrollFactory()
        troll = factory.create_character("Grag")
        self.assertIn("arrow", troll.perform_attack())

        troll.set_weapon(KnifeBehavior())
        self.assertIn("dagger", troll.perform_attack())

    def test_observer_notified_on_damage(self):
        factory = KnightFactory()
        knight = factory.create_character("Galahad")
        observer = MockObserver()
        knight.register_observer(observer)

        knight.take_damage(30)
        self.assertEqual(knight.health, 70)
        self.assertEqual(observer.last_health, 70)

    def test_decorator_enhances_attack_and_defense(self):
        factory = KnightFactory()
        knight = factory.create_character("Arthur")
        observer = MockObserver()
        knight.register_observer(observer)

        magical_knight = MagicAuraDecorator(knight)
        self.assertIn("Fire Damage", magical_knight.perform_attack())

        shielded_knight = ShieldDecorator(knight)
        shielded_knight.take_damage(30)
        self.assertEqual(knight.health, 95)
        self.assertEqual(observer.last_health, 95)

    def test_decorator_stacking_preserves_shield_damage_cap(self):
        for decorate in (
            lambda character: ShieldDecorator(MagicAuraDecorator(character)),
            lambda character: MagicAuraDecorator(ShieldDecorator(character)),
        ):
            knight = KnightFactory().create_character("Arthur")
            decorated_knight = decorate(knight)
            decorated_knight.take_damage(30)
            self.assertEqual(knight.health, 95)

    def test_shield_caps_first_three_hits_then_breaks(self):
        knight = KnightFactory().create_character("Arthur")
        observer = MockObserver()
        knight.register_observer(observer)
        shield = ShieldDecorator(knight)

        for expected_health, expected_hits in ((95, 2), (90, 1), (85, 0)):
            shield.take_damage(30)
            self.assertEqual(knight.health, expected_health)
            self.assertEqual(shield.remaining_hits, expected_hits)
            self.assertEqual(observer.last_health, expected_health)

        self.assertFalse(shield.is_active)
        self.assertNotIn("Iron Shield", shield.describe())
        shield.take_damage(30)
        self.assertEqual(knight.health, 55)
        self.assertEqual(observer.last_health, 55)

    def test_fresh_shield_restores_three_hits_after_break(self):
        knight = KnightFactory().create_character("Arthur")
        spent_shield = ShieldDecorator(knight)
        for _ in range(3):
            spent_shield.take_damage(20)
        self.assertFalse(spent_shield.is_active)

        fresh_shield = ShieldDecorator(knight)
        self.assertEqual(fresh_shield.remaining_hits, 3)
        fresh_shield.take_damage(20)
        self.assertEqual(knight.health, 80)
        self.assertEqual(fresh_shield.remaining_hits, 2)


class TestGameAPI(unittest.TestCase):
    def setUp(self):
        game_app.init_game()
        self.client = game_app.app.test_client()

    def test_shield_break_status_and_reactivation(self):
        self.client.post("/api/decorate", json={"buff": "shield"})
        for _ in range(2):
            response = self.client.post("/api/enemy_attack", json={}).get_json()
            self.assertTrue(response["has_shield"])
            self.assertFalse(response["shield_broken_now"])

        broken = self.client.post("/api/enemy_attack", json={}).get_json()
        self.assertFalse(broken["has_shield"])
        self.assertEqual(broken["shield_hits_left"], 0)
        self.assertTrue(broken["shield_broken_now"])
        self.assertIn("Iron Shield", broken["log"])
        self.assertNotIn("Iron Shield", broken["player_desc"])

        reactivated = self.client.post("/api/decorate", json={"buff": "shield"}).get_json()
        self.assertTrue(reactivated["has_shield"])
        self.assertEqual(reactivated["shield_hits_left"], 3)
        hit = self.client.post("/api/enemy_attack", json={}).get_json()
        self.assertEqual(hit["player_hp"], broken["player_hp"] - 5)
        self.assertEqual(hit["shield_hits_left"], 2)

    def test_shield_break_preserves_aura_in_both_decorator_orders(self):
        for buffs in (("shield", "aura"), ("aura", "shield")):
            game_app.init_game()
            client = game_app.app.test_client()
            for buff in buffs:
                client.post("/api/decorate", json={"buff": buff})
            for _ in range(3):
                result = client.post("/api/enemy_attack", json={}).get_json()

            self.assertTrue(result["shield_broken_now"])
            self.assertTrue(result["has_aura"])
            self.assertIn("Flaming Magic Aura", result["player_desc"])
            client.post("/api/decorate", json={"buff": "shield"})
            attack = client.post("/api/attack", json={}).get_json()
            self.assertEqual(attack["enemy_hp"], 125)

    def test_defeat_clamps_health_and_guards_mutations(self):
        game_app.state["player"].health = 10
        defeat = self.client.post("/api/enemy_attack", json={}).get_json()
        self.assertEqual(defeat["player_hp"], 0)
        self.assertTrue(defeat["game_over"])
        self.assertEqual(defeat["outcome"], "defeat")
        self.assertEqual(defeat["outcome_message"], "Game Over")

        weapon = self.client.post("/api/weapon", json={"weapon": "bow"}).get_json()
        shield = self.client.post("/api/decorate", json={"buff": "shield"}).get_json()
        attack = self.client.post("/api/attack", json={}).get_json()
        enemy_attack = self.client.post("/api/enemy_attack", json={}).get_json()
        self.assertEqual(weapon["weapon"], "sword")
        self.assertFalse(shield["has_shield"])
        self.assertEqual(attack["enemy_hp"], 150)
        self.assertEqual(enemy_attack["player_hp"], 0)
        self.assertEqual(enemy_attack["outcome"], "defeat")

    def test_victory_status_and_attack_guard(self):
        game_app.state["enemy"].health = 15
        victory = self.client.post("/api/attack", json={}).get_json()
        self.assertEqual(victory["enemy_hp"], 0)
        self.assertTrue(victory["game_over"])
        self.assertEqual(victory["outcome"], "victory")
        self.assertEqual(victory["outcome_message"], "You saved the town")
        guarded = self.client.post("/api/attack", json={}).get_json()
        self.assertEqual(guarded["enemy_hp"], 0)
        self.assertEqual(guarded["outcome"], "victory")

if __name__ == "__main__":
    unittest.main()