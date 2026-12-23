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
        return 10

    @property
    def armor_penetration(self) -> int:
        return 3

    def use_weapon(self) -> str:
        return "slashed with a sharp sword!"


class KnifeBehavior(_StandardWeaponBehavior):
    @property
    def name(self) -> str:
        return "Knife"

    @property
    def attack_type(self) -> str:
        return "stealth"

    @property
    def base_damage(self) -> int:
        return 10

    @property
    def armor_penetration(self) -> int:
        return 4

    def use_weapon(self) -> str:
        return "made a swift strike with a dagger!"


class BowAndArrowBehavior(_StandardWeaponBehavior):
    @property
    def name(self) -> str:
        return "Bow"

    @property
    def attack_type(self) -> str:
        return "ranged"

    @property
    def base_damage(self) -> int:
        return 10

    @property
    def armor_penetration(self) -> int:
        return 5

    def use_weapon(self) -> str:
        return "shot an arrow with high precision!"


class ClubBehavior(_StandardWeaponBehavior):
    @property
    def name(self) -> str:
        return "Troll Club"

    @property
    def attack_type(self) -> str:
        return "melee"

    @property
    def base_damage(self) -> int:
        return 20

    @property
    def armor_penetration(self) -> int:
        return 20

    def use_weapon(self) -> str:
        return "smashed with a heavy club!"


class ValkyrieSpearBehavior(_StandardWeaponBehavior):
    """Fast spear strategy used by the agile Valkyrie."""

    @property
    def name(self) -> str:
        return "Spear"

    @property
    def attack_type(self) -> str:
        return "agile melee"

    @property
    def base_damage(self) -> int:
        return 10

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


class AxeBehavior(_StandardWeaponBehavior):
    """Exclusive battle-axe strategy used by Ragnar."""

    @property
    def name(self) -> str:
        return "Axe"

    @property
    def attack_type(self) -> str:
        return "heavy melee"

    @property
    def base_damage(self) -> int:
        return 10

    @property
    def armor_penetration(self) -> int:
        return 3

    def use_weapon(self) -> str:
        return "hewed through the air with a battle axe!"
