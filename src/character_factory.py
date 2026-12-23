from abc import ABC, abstractmethod

from src.characters import (
    Archer,
    Character,
    CharacterComponent,
    CharacterObserver,
    Knight,
    Ragnar,
    Rogue,
    Troll,
    Valkyrie,
)
from src.weapons import (
    BowAndArrowBehavior,
    ClubBehavior,
    KnifeBehavior,
    SwordBehavior,
    ValkyrieSpearBehavior,
    AxeBehavior,
    WeaponBehavior,
)


class CharacterFactory(ABC):
    @abstractmethod
    def create_character(self, name: str) -> Character:
        raise NotImplementedError

    @abstractmethod
    def default_weapon(self) -> WeaponBehavior:
        raise NotImplementedError

    def configure_loadout(self, character: Character, level: int) -> CharacterComponent:
        bonus = (level - 1) * 10
        character.level = level
        character.max_health += bonus
        character.health += bonus
        character.armor += level - 1
        return character

    def spawn_character(
        self,
        name: str,
        level: int = 1,
        observers: list[CharacterObserver] | None = None,
    ) -> CharacterComponent:
        clean_name = name.strip()
        if not clean_name:
            raise ValueError("Character name cannot be empty.")
        if level < 1:
            raise ValueError("Character level must be at least 1.")

        character = self.create_character(clean_name)
        character.set_weapon(self.default_weapon())
        configured = self.configure_loadout(character, level)
        for observer in observers or []:
            configured.register_observer(observer)
        return configured


class KnightFactory(CharacterFactory):
    def create_character(self, name: str) -> Character:
        return Knight(name)

    def default_weapon(self) -> WeaponBehavior:
        return SwordBehavior()


class ValkyrieFactory(CharacterFactory):
    def create_character(self, name: str) -> Character:
        return Valkyrie(name)

    def default_weapon(self) -> WeaponBehavior:
        return ValkyrieSpearBehavior()


class RagnarFactory(CharacterFactory):
    def create_character(self, name: str) -> Character:
        return Ragnar(name)

    def default_weapon(self) -> WeaponBehavior:
        return AxeBehavior()


class ArcherFactory(CharacterFactory):
    def create_character(self, name: str) -> Character:
        return Archer(name)

    def default_weapon(self) -> WeaponBehavior:
        return BowAndArrowBehavior()


class RogueFactory(CharacterFactory):
    def create_character(self, name: str) -> Character:
        return Rogue(name)

    def default_weapon(self) -> WeaponBehavior:
        return KnifeBehavior()


class TrollFactory(CharacterFactory):
    def create_character(self, name: str) -> Character:
        return Troll(name)

    def default_weapon(self) -> WeaponBehavior:
        return ClubBehavior()


class CharacterFactoryRegistry:
    def __init__(self) -> None:
        self._default_names = {
            "knight": "Arthur",
            "valkyrie": "Valkyrie",
            "ragnar": "Ragnar",
        }
        self._factories = {
            "knight": KnightFactory(),
            "valkyrie": ValkyrieFactory(),
            "ragnar": RagnarFactory(),
            # Retain legacy factory lookup without advertising the old roster.
            "archer": ArcherFactory(),
            "rogue": RogueFactory(),
        }

    def get_factory(self, role: str) -> CharacterFactory:
        try:
            return self._factories[role.lower()]
        except (AttributeError, KeyError) as error:
            raise ValueError(f"Unknown hero role: {role}") from error

    def available_heroes(self) -> list[str]:
        return ["knight", "valkyrie", "ragnar"]

    def switch_character(
        self,
        current: CharacterComponent,
        new_role: str,
        level: int | None = None,
    ) -> CharacterComponent:
        if level is None:
            base_character = current
            while hasattr(base_character, "_character"):
                base_character = base_character._character
            level = getattr(base_character, "level", 1)
        normalized_role = new_role.strip().lower()
        return self.get_factory(normalized_role).spawn_character(
            self._default_names.get(normalized_role, current.name),
            level=level,
            observers=current.observers,
        )
