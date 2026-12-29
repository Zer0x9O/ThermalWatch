"""One format for the terminal, browser and future CPU providers."""
from dataclasses import dataclass, field
from typing import Protocol


@dataclass(frozen=True)
class Reading:
    label: str
    value: float | int | str | None
    unit: str = ""
    # A missing reading carries a reason. A real zero remains a valid value.
    error: str = ""


@dataclass
class Device:
    label: str
    name: str
    # Each device needs a separate list, even when two adapters share a model name.
    readings: list[Reading] = field(default_factory=list)
    error: str = ""


@dataclass
class Snapshot:
    source: str
    timestamp: str
    # Keep one scan together so consumers never combine devices from different polls.
    devices: list[Device]
    error: str = ""


# ADR 0003: consumers can use any provider that produces the shared snapshot.
class Provider(Protocol):
    # Future providers can implement this method without inheriting driver code.
    def sample(self) -> Snapshot: ...
