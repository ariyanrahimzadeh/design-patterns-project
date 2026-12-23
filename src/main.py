from src.character_factory import CharacterFactoryRegistry
from src.characters import CharacterObserver
from src.decorators import MagicAuraDecorator, ShieldDecorator
from src.weapons import AxeBehavior, KnifeBehavior


class HealthHUD(CharacterObserver):
    def update(self, character_name: str, health: int) -> None:
        print(f"[HUD UPDATE] {character_name}'s current health: {health}")


def main() -> None:
    print("=== Game Character Engine Started ===")
    registry = CharacterFactoryRegistry()
    hud = HealthHUD()
    arthur = registry.get_factory("knight").spawn_character("Arthur", observers=[hud])

    print(arthur.describe())
    print(arthur.perform_attack())
    arthur.set_weapon(KnifeBehavior())
    print("\n--- Arthur switches weapon ---")
    print(arthur.perform_attack())

    print("\n--- Arthur gets buffs (Decorator Pattern) ---")
    buffed_arthur = MagicAuraDecorator(ShieldDecorator(arthur))
    print(buffed_arthur.describe())
    print(buffed_arthur.perform_attack())
    print("\n--- Arthur takes damage ---")
    buffed_arthur.take_damage(25)

    print("\n--- Runtime Valkyrie switch ---")
    switched_hero = registry.switch_character(buffed_arthur, "valkyrie")
    print(switched_hero.describe())
    switched_hero.take_damage(5)

    print("\n--- Runtime Ragnar switch ---")
    switched_hero = registry.switch_character(switched_hero, "ragnar")
    print(switched_hero.describe())
    switched_hero.set_weapon(AxeBehavior())
    print("Ragnar equips an axe:", switched_hero.perform_attack())


if __name__ == "__main__":
    main()
