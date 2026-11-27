from abc import abstractmethod
from src.characters import Character, CharacterObserver
from src.weapons import WeaponBehavior

# Pattern: Decorator | Role: Decorator (Abstract Decorator)
class CharacterDecorator(Character):
    def __init__(self, character: Character):
        self._character = character
        super().__init__(character.name, character.health, character._weapon)

    @property
    def health(self) -> int:
        return self._character.health

    @health.setter
    def health(self, value: int) -> None:
        self._character.health = value

    def set_weapon(self, weapon: WeaponBehavior) -> None:
        self._character.set_weapon(weapon)

    def register_observer(self, observer: CharacterObserver) -> None:
        self._character.register_observer(observer)

    def take_damage(self, amount: int) -> None:
        self._character.take_damage(amount)

    def perform_attack(self) -> str:
        return self._character.perform_attack()

    @abstractmethod
    def describe(self) -> str:
        pass


# Pattern: Decorator | Role: ConcreteDecorator (Shield)
class ShieldDecorator(CharacterDecorator):
    def describe(self) -> str:
        return f"{self._character.describe()} + [Equipped: Iron Shield]"

    def take_damage(self, amount: int) -> None:
        # سپر ۵ واحد از آسیب ورودی را جذب می‌کند
        reduced_damage = max(0, amount - 5)
        self._character.take_damage(reduced_damage)


# Pattern: Decorator | Role: ConcreteDecorator (Magic Aura)
class MagicAuraDecorator(CharacterDecorator):
    def describe(self) -> str:
        return f"{self._character.describe()} + [Buff: Flaming Magic Aura]"

    def perform_attack(self) -> str:
        # ۱۵ واحد آسیب آتشین به حمله اضافه می‌کند
        return f"{self._character.perform_attack()} ... infused with 15 Fire Damage!"