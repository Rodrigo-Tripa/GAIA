"""Default GAIA module registry."""

from gaia.core.modules.registry import ModuleRegistry
from gaia.modules.demo import EchoModule, PrefixModule


def create_registry() -> ModuleRegistry:
    registry = ModuleRegistry(api_version="1.0")
    registry.register(EchoModule)
    registry.register(PrefixModule)
    return registry
