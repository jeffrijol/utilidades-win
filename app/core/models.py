from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class PageRange:
    start: int
    end: int

    def __post_init__(self) -> None:
        if self.start < 1 or self.end < 1:
            raise ValueError("Los números de página deben ser mayores o iguales a 1.")
        if self.start > self.end:
            raise ValueError(f"El inicio del rango ({self.start}) no puede ser mayor que el fin ({self.end}).")

    @property
    def page_count(self) -> int:
        return self.end - self.start + 1

    def __str__(self) -> str:
        if self.start == self.end:
            return str(self.start)
        return f"{self.start}-{self.end}"


@dataclass(frozen=True)
class SplitJob:
    source: Path
    dest_dir: Path
    page_ranges: tuple[PageRange, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class SplitResult:
    output_files: tuple[Path, ...] = field(default_factory=tuple)