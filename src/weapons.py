from abc import ABC, abstractmethod


class WeaponBehavior(ABC):
    """Strategy interface for weapon attacks."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Return the weapon name."""

    @property
    @abstractmethod
    def attack_type(self) -> str:
        """Return the weapon's attack style."""

    @property
    @abstractmethod
    def base_damage(self) -> int:
        """Return the weapon's base damage."""

    @property
    @abstractmethod
    def armor_penetration(self) -> int:
        """Return the weapon's armor penetration."""

    @abstractmethod
    def calculate_damage(self, target_armor: int = 0) -> int:
        """Calculate damage after armor mitigation."""

    def preview_damage(self, target_armor: int = 0) -> int:
        effective_armor = max(0, target_armor - self.armor_penetration)
        return max(1, self.base_damage - effective_armor)

    @abstractmethod
    def use_weapon(self) -> str:
        """Return an attack action message."""


class _StandardWeaponBehavior(WeaponBehavior):
    def calculate_damage(self, target_armor: int = 0) -> int:
        effective_armor = max(0, target_armor - self.armor_penetration)
        return max(1, self.base_damage - effective_armor)


class SwordBehavior(_StandardWeaponBehavior):
    @property
    def name(self) -> str:
        return "Sword"

    @property
    def attack_type(self) -> str:
        return "melee"

    @property
    def base_damage(self) -> int:
        return 15

    @property
    def armor_penetration(self) -> int:
        return 2

    def use_weapon(self) -> str:
        return "slashed with a sharp sword!"


class KnifeBehavior(_StandardWeaponBehavior):
    def __init__(self) -> None:
        self._strike_count = 0

    @property
    def name(self) -> str:
        return "Knife"

    @property
    def attack_type(self) -> str:
        return "stealth"

    @property
    def base_damage(self) -> int:
        return 12

    @property
    def armor_penetration(self) -> int:
        return 4

    def calculate_damage(self, target_armor: int = 0) -> int:
        self._strike_count += 1
        damage = super().calculate_damage(target_armor)
        return damage + 6 if self._strike_count % 3 == 0 else damage

    def preview_damage(self, target_armor: int = 0) -> int:
        damage = super().preview_damage(target_armor)
        return damage + 6 if (self._strike_count + 1) % 3 == 0 else damage

    def use_weapon(self) -> str:
        return "made a swift strike with a dagger!"


class BowAndArrowBehavior(_StandardWeaponBehavior):
    @property
    def name(self) -> str:
        return "Bow & Arrow"

    @property
    def attack_type(self) -> str:
        return "ranged"

    @property
    def base_damage(self) -> int:
        return 14

    @property
    def armor_penetration(self) -> int:
        return 5

    def use_weapon(self) -> str:
        return "shot an arrow with high precision!"


class ClubBehavior(_StandardWeaponBehavior):
    @property
    def name(self) -> str:
        return "Heavy Club"

    @property
    def attack_type(self) -> str:
        return "melee"

    @property
    def base_damage(self) -> int:
        return 88

    @property
    def armor_penetration(self) -> int:
        return 4

    def use_weapon(self) -> str:
        return "smashed with a heavy club!"


class ValkyrieSpearBehavior(_StandardWeaponBehavior):
    """Fast spear strategy used by the agile Valkyrie."""

    @property
    def name(self) -> str:
        return "Valkyrie Spear"

    @property
    def attack_type(self) -> str:
        return "agile melee"

    @property
    def base_damage(self) -> int:
        return 16

    @property
    def armor_penetration(self) -> int:
        return 4

    def use_weapon(self) -> str:
        return "drove her spear forward in a swift thrust!"


class WarhammerBehavior(_StandardWeaponBehavior):
    """Heavy weapon strategy used by Ragnar."""

    @property
    def name(self) -> str:
        return "Ragnar's Warhammer"

    @property
    def attack_type(self) -> str:
        return "heavy melee"

    @property
    def base_damage(self) -> int:
        return 21

    @property
    def armor_penetration(self) -> int:
        return 2

    def use_weapon(self) -> str:
        return "brought his warhammer down with crushing force!"
