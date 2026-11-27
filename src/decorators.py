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
    def __init__(self, character: Character, max_hits: int = 3):
        if max_hits <= 0:
            raise ValueError("Shield durability must be greater than zero.")
        super().__init__(character)
        self.max_hits = max_hits
        self.remaining_hits = max_hits

    @property
    def is_active(self) -> bool:
        return self.remaining_hits > 0

    def describe(self) -> str:
        if not self.is_active:
            return self._character.describe()
        return f"{self._character.describe()} + [Equipped: Iron Shield ({self.remaining_hits}/{self.max_hits})]"

    def take_damage(self, amount: int) -> None:
        if amount <= 0:
            self._character.take_damage(0)
        elif self.is_active:
            self.remaining_hits -= 1
            self._character.take_damage(min(amount, 5))
        else:
            self._character.take_damage(amount)


# Pattern: Decorator | Role: ConcreteDecorator (Magic Aura)
class MagicAuraDecorator(CharacterDecorator):
    def describe(self) -> str:
        return f"{self._character.describe()} + [Buff: Flaming Magic Aura]"

    def perform_attack(self) -> str:
        # ۱۵ واحد آسیب آتشین به حمله اضافه می‌کند
        return f"{self._character.perform_attack()} ... infused with 15 Fire Damage!"