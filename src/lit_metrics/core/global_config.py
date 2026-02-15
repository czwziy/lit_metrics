"""
Global configuration management for lit_metrics.

Manages global settings stored in ~/.lit_metrics/config.toml:
- LLM API keys and providers
- UI preferences (recent projects, theme, etc.)
- Application-level settings
"""

import json
import os
from pathlib import Path
from typing import Dict, List, Optional

import toml


class GlobalConfig:
    """
    Global configuration manager.

    Global config location: ~/.lit_metrics/config.toml
    Purpose: Store application-wide settings (API keys, preferences, etc.)
    """

    CONFIG_PATH = Path.home() / ".lit_metrics" / "config.toml"

    def __init__(self):
        """Initialize global configuration."""
        self.llm_providers: List[Dict[str, str]] = []
        self.ui_recent_projects: List[str] = []
        self.ui_theme: str = "light"
        self.ui_max_recent: int = 10
        self.llm_enable_cache: bool = True
        self.llm_cache_expire_days: int = 7

        # Load existing config if available
        self._load()

    def _load(self):
        """Load configuration from file."""
        if not self.CONFIG_PATH.exists():
            # Try to import from legacy skills/config.json
            self._import_from_legacy()
            return

        try:
            with open(self.CONFIG_PATH, 'r', encoding='utf-8') as f:
                data = toml.load(f)

            # LLM settings
            if 'llm' in data:
                llm_config = data['llm']
                self.llm_providers = llm_config.get('providers', [])
                self.llm_enable_cache = llm_config.get('enable_cache', True)
                self.llm_cache_expire_days = llm_config.get('cache_expire_days', 7)

            # UI settings
            if 'ui' in data:
                ui_config = data['ui']
                self.ui_recent_projects = ui_config.get('recent_projects', [])
                self.ui_theme = ui_config.get('theme', 'light')
                self.ui_max_recent = ui_config.get('max_recent', 10)

            print(f"[GlobalConfig] Loaded from {self.CONFIG_PATH}")

        except Exception as e:
            print(f"[GlobalConfig] Error loading config: {e}")

    def _import_from_legacy(self):
        """Import configuration from legacy skills/config.json."""
        # Try legacy locations
        legacy_paths = [
            Path.cwd() / "skills" / "config.json",
            Path.cwd() / ".agent" / "skills" / "config.json",
        ]

        for legacy_path in legacy_paths:
            if legacy_path.exists():
                try:
                    with open(legacy_path, 'r', encoding='utf-8') as f:
                        data = json.load(f)

                    # Import LLM providers
                    if 'llm_providers' in data:
                        self.llm_providers = data['llm_providers']
                        print(f"[GlobalConfig] Imported {len(self.llm_providers)} providers from legacy config")

                    # Save to new location
                    self.save()
                    return

                except Exception as e:
                    print(f"[GlobalConfig] Error importing legacy config: {e}")

    def save(self) -> bool:
        """Save configuration to file."""
        try:
            # Ensure config directory exists
            self.CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)

            # Build config dictionary
            config_dict = {
                'llm': {
                    'providers': self.llm_providers,
                    'enable_cache': self.llm_enable_cache,
                    'cache_expire_days': self.llm_cache_expire_days,
                },
                'ui': {
                    'recent_projects': self.ui_recent_projects,
                    'theme': self.ui_theme,
                    'max_recent': self.ui_max_recent,
                },
            }

            # Save as TOML
            with open(self.CONFIG_PATH, 'w', encoding='utf-8') as f:
                toml.dump(config_dict, f)

            print(f"[GlobalConfig] Saved to {self.CONFIG_PATH}")
            return True

        except Exception as e:
            print(f"[GlobalConfig] Error saving config: {e}")
            return False

    def add_recent_project(self, project_path: str):
        """Add project to recent list (MRU)."""
        # Remove if already exists
        while project_path in self.ui_recent_projects:
            self.ui_recent_projects.remove(project_path)

        # Add to front
        self.ui_recent_projects.insert(0, project_path)

        # Trim to max_recent
        self.ui_recent_projects = self.ui_recent_projects[:self.ui_max_recent]

        # Save
        self.save()

    def get_llm_provider(self, name: str) -> Optional[Dict[str, str]]:
        """Get LLM provider by name."""
        for provider in self.llm_providers:
            if provider.get('name') == name:
                return provider
        return None

    def add_llm_provider(self, name: str, api_key: str, base_url: str, model: str) -> bool:
        """Add or update LLM provider."""
        # Check if provider already exists
        for provider in self.llm_providers:
            if provider.get('name') == name:
                # Update
                provider['api_key'] = api_key
                provider['base_url'] = base_url
                provider['model'] = model
                return self.save()

        # Add new provider
        self.llm_providers.append({
            'name': name,
            'api_key': api_key,
            'base_url': base_url,
            'model': model,
        })

        return self.save()

    def remove_llm_provider(self, name: str) -> bool:
        """Remove LLM provider by name."""
        self.llm_providers = [p for p in self.llm_providers if p.get('name') != name]
        return self.save()


# Global instance
_global_config: Optional[GlobalConfig] = None


def get_global_config() -> GlobalConfig:
    """Get global configuration instance (singleton)."""
    global _global_config
    if _global_config is None:
        _global_config = GlobalConfig()
    return _global_config
