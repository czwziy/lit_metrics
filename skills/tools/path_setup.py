"""
Shared path setup utility for all skill scripts.

This module provides a centralized function for robustly locating and
adding the tools directory to sys.path, regardless of how the script is run.
"""

import os
import sys
from typing import Optional


def setup_tools_import(signature_file: str = "llm_manager.py") -> str:
    """
    Robust path setup for tools import across all skill scripts.

    Searches for the tools directory by walking up from current script location.
    Handles multiple project structures:
    1. Sibling 'tools' folder (common in skills dir)
    2. .agent/skills/tools structure (from project root)

    Args:
        signature_file: Name of a file that must exist in tools directory
                       to verify correct location (default: llm_manager.py)

    Returns:
        The path that was added to sys.path, or empty string if not found.
    """
    current_dir = os.path.dirname(os.path.abspath(__file__))
    d = current_dir
    found = False
    added_path = ""

    while d != os.path.dirname(d):  # Stop at filesystem root
        # Check sibling 'tools' folder (common in skills dir)
        potential_tools = os.path.join(d, "tools")
        if os.path.isdir(potential_tools) and os.path.exists(
            os.path.join(potential_tools, signature_file)
        ):
            if potential_tools not in sys.path:
                sys.path.insert(0, potential_tools)
            found = True
            added_path = potential_tools
            break

        # Check .agent/skills/tools structure (from project root)
        potential_nested = os.path.join(d, ".agent", "skills", "tools")
        if os.path.isdir(potential_nested) and os.path.exists(
            os.path.join(potential_nested, signature_file)
        ):
            if potential_nested not in sys.path:
                sys.path.insert(0, potential_nested)
            found = True
            added_path = potential_nested
            break

        d = os.path.dirname(d)

    if not found:
        # Fallback to legacy relative path
        legacy_path = os.path.abspath(os.path.join(current_dir, "..", "..", "tools"))
        if legacy_path not in sys.path:
            sys.path.append(legacy_path)
        added_path = legacy_path

    return added_path


def get_tools_path(signature_file: str = "llm_manager.py") -> Optional[str]:
    """
    Get the tools directory path without modifying sys.path.

    Args:
        signature_file: Name of a file that must exist in tools directory.

    Returns:
        The path to the tools directory, or None if not found.
    """
    current_dir = os.path.dirname(os.path.abspath(__file__))
    d = current_dir

    while d != os.path.dirname(d):
        # Check sibling 'tools' folder
        potential_tools = os.path.join(d, "tools")
        if os.path.isdir(potential_tools) and os.path.exists(
            os.path.join(potential_tools, signature_file)
        ):
            return potential_tools

        # Check .agent/skills/tools structure
        potential_nested = os.path.join(d, ".agent", "skills", "tools")
        if os.path.isdir(potential_nested) and os.path.exists(
            os.path.join(potential_nested, signature_file)
        ):
            return potential_nested

        d = os.path.dirname(d)

    return None
