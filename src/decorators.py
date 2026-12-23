from __future__ import annotations

from typing import List, Type

from src.characters import AttackResult, CharacterComponent, CharacterObserver
from src.weapons import WeaponBehavior


class CharacterDecorator(CharacterComponent):
    """Base decorator that delegates character state and behavior."""

    def __init__(self, character: CharacterComponent) -> None:
        self._character = character

    @property
    def name(self) -> str:
        return self._character.name

    @property
    def health(self) -> int:
        return self._character.health

    @health.setter
    def health(self, value: int) -> None:
        self._character.health = value

    @property
    def armor(self) -> int:
        return self._character.armor

    @armor.setter
    def armor(self, value: int) -> None:
        self._character.armor = value

    @property
    def role(self) -> str:
        return self._character.role

    @property
    def max_health(self) -> int:
        return self._character.max_health

    @max_health.setter
    def max_health(self, value: int) -> None:
        self._character.max_health = value

    @property
    def weapon(self) -> WeaponBehavior:
        return self._character.weapon

    @property
    def observers(self) -> List[CharacterObserver]:
        return self._character.observers

    @property
    def is_alive(self) -> bool:
        return self._character.is_alive

    def register_observer(self, observer: CharacterObserver) -> None:
        self._character.register_observer(observer)

    def remove_observer(self, observer: CharacterObserver) -> None:
        self._character.remove_observer(observer)

    def _notify_observers(self) -> None:
        self._character._notify_observers()

    def set_weapon(self, weapon: WeaponBehavior) -> None:
        self._character.set_weapon(weapon)

    def get_attack_damage(self, target_armor: int = 0) -> int:
        return self._character.get_attack_damage(target_armor)

    def preview_attack_damage(self, target_armor: int = 0) -> int:
        return self._character.preview_attack_damage(target_armor)

    def perform_attack(self) -> str:
        return self._character.perform_attack()

    def attack(self, target: CharacterComponent) -> AttackResult:
        damage = self.get_attack_damage(target.armor)
        target.take_damage(damage)
        return AttackResult(
            attacker_name=self.name,
            target_name=target.name,
            weapon_name=self.weapon.name,
            damage_dealt=damage,
            target_remaining_hp=target.health,
            message=self.perform_attack(),
        )

    def take_damage(self, amount: int) -> None:
        self._character.take_damage(amount)

    def heal(self, amount: int) -> None:
        self._character.heal(amount)

    def describe(self) -> str:
        return self._character.describe()

    def has_decorator(self, cls: Type[CharacterDecorator]) -> bool:
        return isinstance(self, cls) or self._character.has_decorator(cls)

    def unwrap_decorator(self, cls: Type[CharacterDecorator]) -> CharacterComponent:
        unwrapped_inner = self._character.unwrap_decorator(cls)
        if isinstance(self, cls):
            return unwrapped_inner
        self._character = unwrapped_inner
        return self


class ShieldDecorator(CharacterDecorator):
    """Reduce incoming damage for a limited number of hits."""

    def __init__(
        self,
        character: CharacterComponent,
        max_hits: int = 3,
        damage_cap: int = 5,
    ) -> None:
        if max_hits <= 0:
            raise ValueError("max_hits must be greater than zero.")
        if damage_cap < 0:
            raise ValueError("damage_cap cannot be negative.")
        super().__init__(character)
        self.max_hits = max_hits
        self._remaining_hits = max_hits
        self._damage_cap = damage_cap

    @property
    def remaining_hits(self) -> int:
        return self._remaining_hits

    @property
    def is_active(self) -> bool:
        return self.remaining_hits > 0

    def take_damage(self, amount: int) -> None:
        if self.is_active:
            self._remaining_hits -= 1
            self._character.take_damage(min(amount, self._damage_cap))
        else:
            self._character.take_damage(amount)

    def describe(self) -> str:
        if not self.is_active:
            return self._character.describe()
        return (
            f"{self._character.describe()} + "
            f"[Equipped: Iron Shield ({self.remaining_hits}/{self.max_hits})]"
        )


class MagicAuraDecorator(CharacterDecorator):
    """Add elemental damage to attacks."""

    def __init__(
        self,
        character: CharacterComponent,
        bonus_damage: int = 10,
        element: str = "Fire",
    ) -> None:
        if bonus_damage <= 0:
            raise ValueError("bonus_damage must be greater than zero.")
        super().__init__(character)
        self._bonus_damage = bonus_damage
        self._element = element

    def get_attack_damage(self, target_armor: int = 0) -> int:
        return self._character.get_attack_damage(target_armor) + self._bonus_damage

    def preview_attack_damage(self, target_armor: int = 0) -> int:
        return self._character.preview_attack_damage(target_armor) + self._bonus_damage

    def perform_attack(self) -> str:
        return (
            f"{self._character.perform_attack()} ... infused with "
            f"{self._bonus_damage} {self._element} Damage!"
        )

    def describe(self) -> str:
        aura_name = "Flaming Magic Aura" if self._element == "Fire" else f"{self._element} Magic Aura"
        return f"{self._character.describe()} + [Buff: {aura_name}]"


class HealingElixirDecorator(CharacterDecorator):
    """One-use healing effect that notifies the character's observers."""

    healing_amount = 40

    def __init__(self, character: CharacterComponent) -> None:
        super().__init__(character)
        self._used = False

    @property
    def used(self) -> bool:
        return self._used

    def drink(self) -> int:
        if self._used:
            raise ValueError("Healing Elixir has already been used.")
        self._used = True
        before = self.health
        self._character.heal(self.healing_amount)
        return self.health - before
