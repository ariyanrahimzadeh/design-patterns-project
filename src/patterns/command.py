"""Command pattern and deterministic combat history."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Callable

if TYPE_CHECKING:
    from src.engine import GameEngine


@dataclass
class CommandResult:
    """Serializable outcome returned by a command."""

    action: str
    message: str = ""
    is_critical: bool = False
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "action": self.action,
            "message": self.message,
            "is_critical": self.is_critical,
            "metadata": dict(self.metadata),
        }


class Command(ABC):
    """Command role: encapsulate an operation and its reversible state."""

    @abstractmethod
    def execute(self) -> CommandResult:
        """Execute this command."""

    @abstractmethod
    def undo(self) -> CommandResult:
        """Restore the state captured before execution."""

    def redo(self) -> CommandResult:
        """Restore the state captured after the original execution."""
        raise NotImplementedError


class WeaponComboTracker:
    """Track two consecutive attacks using the same normalized weapon key."""

    threshold = 2

    def __init__(self) -> None:
        self._weapon_key: str | None = None
        self._streaks: dict[str, int] = {}

    @staticmethod
    def normalize_key(weapon_key: str) -> str:
        return "_".join(weapon_key.strip().lower().split())

    @property
    def combo_streak(self) -> int:
        if self._weapon_key is None:
            return 0
        return self._streaks.get(self._weapon_key, 0)

    def record_attack(self, weapon_key: str) -> bool:
        key = self.normalize_key(weapon_key)
        if self._weapon_key != key:
            self._streaks.clear()
            self._weapon_key = key
        streak = self._streaks.get(key, 0) + 1
        if streak >= self.threshold:
            self._streaks[key] = 0
            return True
        self._streaks[key] = streak
        return False

    def reset(self) -> None:
        self._weapon_key = None
        self._streaks.clear()

    def snapshot(self) -> tuple[str | None, dict[str, int]]:
        return self._weapon_key, dict(self._streaks)

    def restore(self, snapshot: tuple[str | None, dict[str, int]]) -> None:
        self._weapon_key, streaks = snapshot
        self._streaks = dict(streaks)


class _EngineCommand(Command):
    """Base command role storing exact before/after engine snapshots."""

    def __init__(
        self,
        engine: GameEngine,
        action: str,
        operation: Callable[[], CommandResult],
    ) -> None:
        self.engine = engine
        self.action = action
        self._operation = operation
        self._before: dict[str, Any] | None = None
        self._after: dict[str, Any] | None = None
        self.result: CommandResult | None = None

    def execute(self) -> CommandResult:
        self._before = self.engine.snapshot_state()
        try:
            self.result = self._operation()
            self._after = self.engine.snapshot_state()
            return self.result
        except Exception:
            self.engine.restore_state(self._before)
            raise

    def undo(self) -> CommandResult:
        if self._before is None:
            raise RuntimeError("Cannot undo a command that has not been executed.")
        self.engine.restore_state(self._before)
        return CommandResult(action=f"undo:{self.action}", message=f"Undid {self.action}.")

    def redo(self) -> CommandResult:
        if self._after is None:
            raise RuntimeError("Cannot redo a command that has not been executed.")
        self.engine.restore_state(self._after)
        return CommandResult(action=f"redo:{self.action}", message=f"Redid {self.action}.")


class AttackCommand(_EngineCommand):
    """Concrete command role for player or enemy attacks."""

    def __init__(
        self,
        engine: GameEngine,
        operation: Callable[[], CommandResult],
        action: str = "attack",
    ) -> None:
        super().__init__(engine, action, operation)


class RageAttackCommand(AttackCommand):
    """Concrete command role for a charged special-weapon strike."""

    def __init__(self, engine: GameEngine, operation: Callable[[], CommandResult]) -> None:
        super().__init__(engine, operation, action="rage_attack")


class EquipWeaponCommand(_EngineCommand):
    """Concrete command role for changing the player's weapon strategy."""

    def __init__(
        self,
        engine: GameEngine,
        operation: Callable[[], CommandResult],
        weapon_key: str,
    ) -> None:
        super().__init__(engine, "equip_weapon", operation)
        self.weapon_key = WeaponComboTracker.normalize_key(weapon_key)


class ApplyDecoratorCommand(_EngineCommand):
    """Concrete command role for reversible decorator-stack changes."""

    def __init__(
        self,
        engine: GameEngine,
        operation: Callable[[], CommandResult],
        decorator_name: str,
    ) -> None:
        super().__init__(engine, "apply_decorator", operation)
        self.decorator_name = decorator_name


class StateCommand(_EngineCommand):
    """Command for other engine state transitions that belong in history."""


class CommandInvoker:
    """Invoker role: execute commands and maintain deterministic undo/redo."""

    def __init__(self) -> None:
        self.undo_stack: list[Command] = []
        self.redo_stack: list[Command] = []

    def execute_command(self, command: Command) -> CommandResult:
        result = command.execute()
        self.undo_stack.append(command)
        self.redo_stack.clear()
        return result

    def undo_last(self) -> CommandResult | None:
        if not self.undo_stack:
            return None
        command = self.undo_stack.pop()
        result = command.undo()
        self.redo_stack.append(command)
        return result

    def redo_last(self) -> CommandResult | None:
        if not self.redo_stack:
            return None
        command = self.redo_stack.pop()
        result = command.redo()
        self.undo_stack.append(command)
        return result

    def clear(self) -> None:
        self.undo_stack.clear()
        self.redo_stack.clear()

    def history_summary(self) -> list[dict[str, Any]]:
        summary = []
        for command in self.undo_stack:
            item: dict[str, Any] = {"action": command.action}
            if command.result is not None:
                item.update(command.result.to_dict())
            summary.append(item)
        return summary
