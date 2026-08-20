from abc import ABC
from typing import Any


class ModulePlugin(ABC):
    id: str = ""
    name: str = ""
    icon: str = ""
    is_enabled: bool = False

    def view_class(self) -> Any:
        raise NotImplementedError


class ModuleRegistry:
    def __init__(self) -> None:
        self._plugins: list[ModulePlugin] = []

    def register(self, plugin: ModulePlugin) -> None:
        self._plugins.append(plugin)

    def plugins(self) -> list[ModulePlugin]:
        return list(self._plugins)