from src.character_factory import KnightFactory, TrollFactory
from src.weapons import KnifeBehavior
from src.characters import CharacterObserver
from src.decorators import ShieldDecorator, MagicAuraDecorator

# Pattern: Observer | Role: ConcreteObserver
class HealthHUD(CharacterObserver):
    def update(self, character_name: str, health: int) -> None:
        print(f"[HUD UPDATE] {character_name}'s current health: {health}")

def main():
    print("=== Game Character Engine Started ===")

    # 1. Factory Method
    knight_factory = KnightFactory()
    arthur = knight_factory.create_character("Arthur")

    # 2. Observer
    hud = HealthHUD()
    arthur.register_observer(hud)

    # 3. Strategy
    print(arthur.describe())
    print(arthur.perform_attack())

    # 4. Strategy dynamic switch
    print("\n--- Arthur switches weapon ---")
    arthur.set_weapon(KnifeBehavior())
    print(arthur.perform_attack())

    # 5. Decorator (wrapping with Shield and Magic Aura at runtime)
    print("\n--- Arthur gets buffs (Decorator Pattern) ---")
    buffed_arthur = ShieldDecorator(arthur)
    buffed_arthur = MagicAuraDecorator(buffed_arthur)

    print(buffed_arthur.describe())
    print(buffed_arthur.perform_attack())

    # 6. Taking damage (Shield absorbs 5 dmg: 25 -> 20, remaining health: 80)
    print("\n--- Arthur takes damage (Shield absorbs 5 dmg) ---")
    buffed_arthur.take_damage(25)

if __name__ == "__main__":
    main()