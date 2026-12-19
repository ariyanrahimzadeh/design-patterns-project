from abc import ABC, abstractmethod

from src.characters import Archer, Character, CharacterComponent, CharacterObserver, Knight, Rogue, Troll
from src.weapons import (
    BowAndArrowBehavior,
    ClubBehavior,
    KnifeBehavior,
    SwordBehavior,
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
        configured.notify_observers()
        return configured


class KnightFactory(CharacterFactory):
    def create_character(self, name: str) -> Character:
        return Knight(name)

    def default_weapon(self) -> WeaponBehavior:
        return SwordBehavior()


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
        self._factories = {
            "knight": KnightFactory(),
            "archer": ArcherFactory(),
            "rogue": RogueFactory(),
            "troll": TrollFactory(),
        }

    def get_factory(self, role: str) -> CharacterFactory:
        try:
            return self._factories[role.lower()]
        except (AttributeError, KeyError) as error:
            raise ValueError(f"Unknown hero role: {role}") from error

    def available_heroes(self) -> list[str]:
        return ["knight", "archer", "rogue"]

    def switch_character(
        self,
        current: CharacterComponent,
        new_role: str,
        level: int = 1,
    ) -> CharacterComponent:
        return self.get_factory(new_role).spawn_character(
            current.name,
            level=level,
            observers=current.observers,
        )
