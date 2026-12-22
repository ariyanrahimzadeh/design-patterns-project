"""Object adapters for legacy weapons and external combat telemetry."""

from __future__ import annotations

from src.characters import CharacterObserver
from src.weapons import WeaponBehavior


class LegacySiegeCannon:
    """Legacy artillery adaptee with its original, incompatible API."""

    model = "Ashen Siege Cannon"
    caliber = 90

    def calculate_blast(self) -> int:
        return 30


class WeaponAdapter(WeaponBehavior):
    """Object adapter translating artillery into the weapon strategy contract."""

    def __init__(self, artillery: LegacySiegeCannon | None = None) -> None:
        self.artillery = artillery or LegacySiegeCannon()

    @property
    def name(self) -> str:
        return self.artillery.model

    @property
    def attack_type(self) -> str:
        return "siege"

    @property
    def base_damage(self) -> int:
        return self.artillery.calculate_blast()

    @property
    def armor_penetration(self) -> int:
        return 8

    def calculate_damage(self, target_armor: int = 0) -> int:
        effective_armor = max(0, target_armor - self.armor_penetration)
        return max(1, self.base_damage - effective_armor)

    def use_weapon(self) -> str:
        return f"fired the {self.name}!"


class ExternalTelemetrySink:
    """External telemetry adaptee with a legacy ingestion API."""

    def __init__(self) -> None:
        self.ingested_events: list[tuple[str, int, str]] = []

    def ingest_combat_event(self, actor_label: str, current_hp: int, severity: str) -> None:
        self.ingested_events.append((actor_label, current_hp, severity))


class TelemetryObserverAdapter(CharacterObserver):
    """Object adapter from CharacterObserver updates to telemetry ingestion."""

    def __init__(self, sink: ExternalTelemetrySink | None = None) -> None:
        self.sink = sink or ExternalTelemetrySink()
        self.events: list[str] = []

    def update(self, character_name: str, health: int) -> None:
        severity = "critical" if health <= 25 else "normal"
        self.sink.ingest_combat_event(character_name, health, severity)
        self.events.append(f"[TELEMETRY {severity.upper()}] {character_name} HP -> {health}")
