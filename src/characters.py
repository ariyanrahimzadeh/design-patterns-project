from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Type

from src.weapons import (
    BowAndArrowBehavior,
    AxeBehavior,
    ClubBehavior,
    KnifeBehavior,
    SwordBehavior,
    ValkyrieSpearBehavior,
    WeaponBehavior,
)


@dataclass(frozen=True)
class AttackResult:
    """Outcome of a character attack."""

    attacker_name: str
    target_name: str
    weapon_name: str
    damage_dealt: int
    target_remaining_hp: int
    message: str


class CharacterObserver(ABC):
    """Observer notified when a character's health changes."""

    @abstractmethod
    def update(self, character_name: str, health: int) -> None:
        """Receive a health update."""


class CharacterComponent(ABC):
    """Interface shared by characters and their decorators."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Return the character name."""

    @property
    @abstractmethod
    def health(self) -> int:
        """Return current health."""

    @property
    @abstractmethod
    def max_health(self) -> int:
        """Return maximum health."""

    @max_health.setter
    @abstractmethod
    def max_health(self, value: int) -> None:
        """Set maximum health."""

    @property
    @abstractmethod
    def armor(self) -> int:
        """Return armor rating."""

    @armor.setter
    @abstractmethod
    def armor(self, value: int) -> None:
        """Set armor rating."""

    @property
    @abstractmethod
    def role(self) -> str:
        """Return the character's hero role."""

    @property
    @abstractmethod
    def weapon(self) -> WeaponBehavior:
        """Return the current weapon strategy."""

    @property
    @abstractmethod
    def observers(self) -> List[CharacterObserver]:
        """Return registered observers."""

    @property
    @abstractmethod
    def is_alive(self) -> bool:
        """Return whether the character has health remaining."""

    @abstractmethod
    def register_observer(self, observer: CharacterObserver) -> None:
        """Register a health observer."""

    @abstractmethod
    def remove_observer(self, observer: CharacterObserver) -> None:
        """Remove a health observer."""

    @abstractmethod
    def _notify_observers(self) -> None:
        """Notify observers of the current health."""

    @abstractmethod
    def set_weapon(self, weapon: WeaponBehavior) -> None:
        """Replace the current weapon strategy."""

    @abstractmethod
    def get_attack_damage(self, target_armor: int = 0) -> int:
        """Calculate attack damage against target armor."""

    @abstractmethod
    def preview_attack_damage(self, target_armor: int = 0) -> int:
        """Preview attack damage without changing weapon state."""

    @abstractmethod
    def perform_attack(self) -> str:
        """Describe an attack action."""

    @abstractmethod
    def attack(self, target: "CharacterComponent") -> AttackResult:
        """Attack a target and return the result."""

    @abstractmethod
    def take_damage(self, amount: int) -> None:
        """Apply incoming damage."""

    @abstractmethod
    def heal(self, amount: int) -> None:
        """Restore health and notify observers."""

    @abstractmethod
    def describe(self) -> str:
        """Describe the character."""

    @abstractmethod
    def has_decorator(self, cls: Type["CharacterDecorator"]) -> bool:
        """Return whether this character has a decorator of the given type."""

    @abstractmethod
    def unwrap_decorator(self, cls: Type["CharacterDecorator"]) -> "CharacterComponent":
        """Remove decorators of the given type while retaining other layers."""


class Character(CharacterComponent):
    """Base character with the single source of combat state."""

    def __init__(
        self,
        name: str,
        health: int,
        weapon: WeaponBehavior,
        armor: int = 0,
        max_health: int | None = None,
    ) -> None:
        self._name = name
        self._health = health
        self._max_health = health if max_health is None else max_health
        self._armor = armor
        self._weapon = weapon
        self._observers: List[CharacterObserver] = []
        self._role = type(self).__name__.lower()
        self.level: int = 1

    @property
    def name(self) -> str:
        return self._name

    @property
    def health(self) -> int:
        return self._health

    @health.setter
    def health(self, value: int) -> None:
        self._health = max(0, min(value, self.max_health))

    @property
    def max_health(self) -> int:
        return self._max_health

    @max_health.setter
    def max_health(self, value: int) -> None:
        self._max_health = value
        self.health = self.health

    @property
    def armor(self) -> int:
        return self._armor

    @armor.setter
    def armor(self, value: int) -> None:
        self._armor = value

    @property
    def role(self) -> str:
        return self._role

    @property
    def weapon(self) -> WeaponBehavior:
        return self._weapon

    @property
    def observers(self) -> List[CharacterObserver]:
        return self._observers

    @property
    def is_alive(self) -> bool:
        return self.health > 0

    def register_observer(self, observer: CharacterObserver) -> None:
        if observer not in self._observers:
            self._observers.append(observer)

    def remove_observer(self, observer: CharacterObserver) -> None:
        self._observers.remove(observer)

    def _notify_observers(self) -> None:
        for observer in tuple(self._observers):
            observer.update(self.name, self.health)

    def set_weapon(self, weapon: WeaponBehavior) -> None:
        self._weapon = weapon

    def get_attack_damage(self, target_armor: int = 0) -> int:
        return self._weapon.calculate_damage(target_armor)

    def preview_attack_damage(self, target_armor: int = 0) -> int:
        return self._weapon.preview_damage(target_armor)

    def perform_attack(self) -> str:
        return f"{self.name} -> {self._weapon.use_weapon()}"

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
        self.health = self.health - max(0, amount)
        self._notify_observers()

    def heal(self, amount: int) -> None:
        self.health = self.health + max(0, amount)
        self._notify_observers()

    def describe(self) -> str:
        return f"{self.name} (Health: {self.health})"

    def has_decorator(self, cls: Type["CharacterDecorator"]) -> bool:
        return False

    def unwrap_decorator(self, cls: Type["CharacterDecorator"]) -> CharacterComponent:
        return self


class Knight(Character):
    def __init__(self, name: str, health: int = 120, weapon: WeaponBehavior | None = None,
                 armor: int = 4, max_health: int | None = None) -> None:
        super().__init__(name, health, weapon or SwordBehavior(), armor, max_health)
        self._role = "knight"

    def describe(self) -> str:
        return f"Knight {self.name} (Health: {self.health})"


class Valkyrie(Character):
    def __init__(self, name: str, health: int = 108, weapon: WeaponBehavior | None = None,
                 armor: int = 3, max_health: int | None = None) -> None:
        super().__init__(name, health, weapon or ValkyrieSpearBehavior(), armor, max_health)
        self._role = "valkyrie"

    def describe(self) -> str:
        return f"Valkyrie {self.name} (Health: {self.health})"


class Ragnar(Character):
    def __init__(self, name: str, health: int = 160, weapon: WeaponBehavior | None = None,
                 armor: int = 7, max_health: int | None = None) -> None:
        super().__init__(name, health, weapon or AxeBehavior(), armor, max_health)
        self._role = "ragnar"

    def describe(self) -> str:
        return f"Ragnar {self.name} (Health: {self.health})"


class Archer(Character):
    def __init__(self, name: str, health: int = 95, weapon: WeaponBehavior | None = None,
                 armor: int = 2, max_health: int | None = None) -> None:
        super().__init__(name, health, weapon or BowAndArrowBehavior(), armor, max_health)
        self._role = "archer"

    def describe(self) -> str:
        return f"Archer {self.name} (Health: {self.health})"


class Rogue(Character):
    def __init__(self, name: str, health: int = 90, weapon: WeaponBehavior | None = None,
                 armor: int = 1, max_health: int | None = None) -> None:
        super().__init__(name, health, weapon or KnifeBehavior(), armor, max_health)
        self._role = "rogue"

    def describe(self) -> str:
        return f"Rogue {self.name} (Health: {self.health})"


class Troll(Character):
    def __init__(self, name: str, health: int = 300, weapon: WeaponBehavior | None = None,
                 armor: int = 3, max_health: int | None = None) -> None:
        super().__init__(name, health, weapon or ClubBehavior(), armor, max_health)
        self._role = "troll"
        self.guard_active = False

    def take_damage(self, amount: int) -> None:
        incoming = max(0, amount)
        if self.guard_active:
            self.guard_active = False
            if incoming:
                incoming = max(1, (incoming + 1) // 2)
        super().take_damage(incoming)

    def describe(self) -> str:
        return f"Troll {self.name} (Health: {self.health})"
