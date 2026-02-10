import re
import json
import logging
import time
import os

logger = logging.getLogger(__name__)


def repair_and_parse_json(content: str, source_info: str = "unknown") -> any:
    """
    Robustly parse JSON from LLM output, handling common issues like:
    - Markdown code blocks (```json ... ```)
    - <think> tags (DeepSeek style)
    - Concatenated strings
    - Truncated JSON

    Args:
        content: The raw string output from LLM.
        source_info: Optional context info for logging (e.g. provider name).

    Returns:
        parsed JSON object (dict or list), or None if parsing failed.
    """
    if not content or not content.strip():
        logger.warning(f"[{source_info}] Content is empty.")
        return None

    original_content = content
    content = content.strip()

    # 1. Remove <think> blocks (DeepSeek R1 style)
    if "<think>" in content:
        content = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL)
        content = content.replace("<think>", "").replace("</think>", "").strip()

    # 2. Handle Markdown Code Blocks
    code_block_pattern = r"```(?:json)?\s*\n?(.*?)\n?```"
    match = re.search(code_block_pattern, content, re.DOTALL | re.IGNORECASE)
    if match:
        content = match.group(1).strip()

    # NEW: Clean Control Characters (often cause issues in Windows/LLM output)
    content = re.sub(
        r"[\x00-\x1f\x7f]", " ", content
    )  # Remove null/control chars except newline?
    # Actually, default JSON allows \n \t.
    # Let's target strictly non-printable that aren't whitespace.
    # But usually just ensuring it's valid string.

    # NEW: remove trailing commas in objects/arrays (common LLM error)
    content = re.sub(r",\s*}", "}", content)
    content = re.sub(r",\s*]", "]", content)

    # 3. Direct Parse Attempt
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        pass

    # 4. Iterative Candidate Search (Extract all valid JSON objects)
    candidates = _extract_valid_json_objs(content)
    if candidates:
        # Strategy: Prefer the candidate that looks like our target (dict with keys, or list)
        # For now, return the one with the most characters (heuristic for "most information")
        best_cand = max(candidates, key=lambda x: len(str(x)))
        return best_cand

    # 5. Regex Fallback (Handling unescaped newlines in strings)
    # The LLM might output: "reason": "text \n with newline" which is invalid JSON.
    try:
        score_match = re.search(r'"score"\s*:\s*(\d+)', content)
        # Match reason non-greedily until the last quote (or next quote if we can)
        # But reasons might contain escaped quotes. Let's try simple first.
        # This regex matches "reason": " <anything including newlines> "
        # We rely on the fact that it ends with " or "} or ",
        reason_match = re.search(r'"reason"\s*:\s*"(.*?)(?<!\\)"', content, re.DOTALL)

        if score_match and reason_match:
            return {
                "score": int(score_match.group(1)),
                "reason": reason_match.group(1).strip(),
            }
    except Exception:
        pass

    # 6. Last Resort: Try to find the first { and last } (Naive substring)
    try:
        start_idx = content.find("{")
        end_idx = content.rfind("}")
        if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
            json_str = content[start_idx : end_idx + 1]
            return json.loads(json_str)
    except json.JSONDecodeError:
        pass

    # 6. Logging on failure
    logger.error(
        f"[{source_info}] Failed to parse JSON. Content snippet: {original_content[:200]}..."
    )
    _save_failed_log(original_content, source_info)

    return None


def _extract_valid_json_objs(text):
    """
    Scan text for ANY valid JSON objects (dicts or lists).
    Returns a list of parsed objects.
    """
    valid_objs = []
    # Find all potential start positions
    starts = [i for i, char in enumerate(text) if char in ["{", "["]]

    for start_idx in starts:
        # Attempt to find balanced end for this start
        stack = []
        in_string = False
        escape_next = False
        string_char = None

        for i in range(start_idx, len(text)):
            char = text[i]

            # Handle escapes
            if escape_next:
                escape_next = False
                continue

            if char == "\\":
                escape_next = True
                continue

            # Handle strings
            if char in ['"', "'"]:
                if not in_string:
                    in_string = True
                    string_char = char
                elif char == string_char:
                    in_string = False
                    string_char = None
                continue

            # Handle brackets (only outside strings)
            if not in_string:
                if char in ["{", "["]:
                    stack.append(char)
                elif char in ["}", "]"]:
                    if not stack:
                        break
                    last = stack[-1]
                    if (char == "}" and last == "{") or (char == "]" and last == "["):
                        stack.pop()
                        if not stack:
                            candidate = text[start_idx : i + 1]
                            try:
                                obj = json.loads(candidate)
                                valid_objs.append(obj)
                                break  # Found a valid obj starting at start_idx
                            except json.JSONDecodeError:
                                pass
                    else:
                        break  # Mismatched brackets

    return valid_objs


def _save_failed_log(content, source_info):
    try:
        log_dir = os.path.join(os.getcwd(), "logs", "llm_errors")
        os.makedirs(log_dir, exist_ok=True)
        timestamp = int(time.time())
        sanitized_source = "".join(
            x for x in str(source_info) if x.isalnum() or x in "-_"
        )
        log_file = os.path.join(log_dir, f"FAIL_{timestamp}_{sanitized_source}.txt")
        with open(log_file, "w", encoding="utf-8") as f:
            f.write(f"Source: {source_info}\nTime: {time.ctime()}\n")
            f.write("-" * 40 + "\n\n")
            f.write(content)
    except Exception:
        pass
