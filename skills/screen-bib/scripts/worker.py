import logging
import json
import sys
import os

# Ensure tools are importable
current_dir = os.path.dirname(os.path.abspath(__file__))
tools_dir = os.path.abspath(os.path.join(current_dir, "..", "..", "tools"))
if tools_dir not in sys.path:
    sys.path.insert(0, tools_dir)

from llm_manager import LLMManager
from json_repair import repair_and_parse_json

logger = logging.getLogger(__name__)


class ScreeningWorker:
    def __init__(self, config, llm_manager: LLMManager):
        self.config = config
        self.llm_manager = llm_manager

    def evaluate_paper_single_mode(self, paper: dict) -> dict:
        """
        Evaluate a single paper using ANY available provider (Round Robin / First Success).
        Used in 'single' mode.
        """
        paper_id = paper.get("ID", "unknown")
        title = paper.get("title", "No Title")
        abstract = paper.get("abstract", "No Abstract")

        prompt = self._build_prompt(title, abstract)
        messages = [{"role": "user", "content": prompt}]

        results = {}

        # Resolve target providers
        targets = self._resolve_targets()

        # Single Mode: Rotate/Try until one succeeds
        for t in targets:
            p_name = t["name"]
            p_model = t.get("model")
            res = self._call_provider(p_name, p_model, messages)
            if res:
                key = p_name
                if p_model:
                    key = f"{p_name}_{p_model}"
                results[key] = res
                break  # Stop after first success

        return {"id": paper_id, "title": title, "abstract": abstract, "scores": results}

    def evaluate_paper_specific_provider(
        self, paper: dict, provider_config: dict
    ) -> dict:
        """
        Evaluate a paper using ONLY ONE specific provider.
        (Kept for backward compatibility or single-item fallback)
        """
        batch_result = self.evaluate_batch([paper], provider_config)
        if batch_result:
            return batch_result[0]
        return None

    def evaluate_batch(self, papers: list, provider_config: dict) -> list:
        """
        Evaluate a batch of papers in a single LLM call.
        Returns a list of result dicts: [{id, score_data, provider_key}, ...]
        """
        if not papers:
            return []

        # Build prompt with placeholder IDs and get mapping
        prompt, id_mapping = self._build_batch_prompt(papers)
        messages = [{"role": "user", "content": prompt}]

        p_name = provider_config["name"]
        p_model = provider_config.get("model")
        p_key = self._get_provider_key(p_name, p_model)

        # Call LLM
        # We expect a JSON LIST as response
        try:
            response = self.llm_manager.call_provider_api(
                p_name,
                messages,
                model_name=p_model,
                temperature=0.0,
                max_retries=2,
                max_tokens=getattr(self.config, "max_tokens", 4096),
            )

            content = response.get("content")
            if not content:
                logger.warning(
                    f"[{p_key}] Received empty content. Raw response: {response}"
                )
                return []

            parsed = repair_and_parse_json(content, source_info=p_name)

            # Validate list structure and map placeholder IDs back to real IDs
            results = []
            if isinstance(parsed, list):
                for item in parsed:
                    if isinstance(item, dict) and "id" in item and "score" in item:
                        # Map placeholder ID (P0001) back to real ID
                        placeholder_id = item["id"]
                        real_id = id_mapping.get(placeholder_id, placeholder_id)

                        results.append(
                            {
                                "id": real_id,
                                "score_data": {
                                    "score": item.get("score"),
                                    "reason": item.get("reason", "No reason provided"),
                                    "custom_result": item.get("custom_result"),
                                    "model": response["model"],
                                },
                                "provider_key": p_key,
                            }
                        )
            elif isinstance(parsed, dict) and "id" in parsed:
                # Handle single object return by mistake
                placeholder_id = parsed["id"]
                real_id = id_mapping.get(placeholder_id, placeholder_id)
                results.append(
                    {
                        "id": real_id,
                        "score_data": {
                            "score": parsed.get("score"),
                            "reason": parsed.get("reason", "No reason provided"),
                            "custom_result": parsed.get("custom_result"),
                            "model": response["model"],
                        },
                        "provider_key": p_key,
                    }
                )

            # Check for missing items
            if len(results) != len(papers):
                req_ids = set(p.get("ID", "").lower() for p in papers)
                res_ids = set(r["id"].lower() for r in results)
                missing = req_ids - res_ids
                if missing:
                    logger.warning(
                        f"[{p_key}] Batch incomplete. Sent {len(papers)}, got {len(results)}. Missing: {list(missing)}"
                    )

            return results

        except Exception as e:
            logger.warning(f"[{p_key}] Batch call failed: {e}")
            return []

    def _get_core_instructions(self):
        """
        Returns the core instructions shared by both Batch and Single prompts.
        """
        criterion_str = ""
        if self.config.criterion:
            criterion_str = (
                f"\nEvaluation Reference Criteria: {', '.join(self.config.criterion)}"
            )

        lang_instruction = ""
        if getattr(self.config, "language", "Chinese") == "Chinese":
            lang_instruction = "Reason MUST be in Chinese (中文)."
        else:
            lang_instruction = "Reason MUST be in English."

        custom_task = ""
        custom_json_example_key = ""
        if getattr(self.config, "custom_prompt", None):
            custom_task = f"""
3. Additional Analysis Task:
   {self.config.custom_prompt}
   - If intrinsic information is missing, return null or string "Unknown"."""
            custom_json_example_key = ',\n  "custom_result": "..."'

        core_text = f"""
Research Topic: {self.config.topic}
Research Objective: {self.config.objective}
{criterion_str}

Task:
1. Assess relevance (0-10) using:
   - 0-2 (Irrelevant): Off-topic, no connection to Topic/Objective.
   - 3-5 (Weak): Tangentially related, mentions keywords but lacks depth/focus.
   - 6-8 (Moderate): Relevant, addresses the topic but may miss some objective nuances.
   - 9-10 (High): Perfect match, directly addresses Topic and Objective with strong evidence.
2. Provide a brief reason. {lang_instruction}
{custom_task}
"""
        return core_text, custom_json_example_key

    def _build_batch_prompt(self, papers):
        """
        Build prompt with placeholder IDs to save tokens and avoid LLM ID modifications.

        Returns:
            tuple: (prompt_string, id_mapping_dict)
            - prompt_string: The prompt to send to LLM
            - id_mapping: {"P0001": real_id, "P0002": real_id, ...}
        """
        core_text, custom_example = self._get_core_instructions()

        # Create ID mapping and use placeholder IDs
        id_mapping = {}
        papers_text = ""

        for i, p in enumerate(papers, 1):
            real_id = p.get("ID", "unknown")
            placeholder_id = f"P{i:04d}"  # P0001, P0002, ...
            id_mapping[placeholder_id] = real_id

            title = p.get("title", "No Title")
            abst = p.get("abstract", "No Abstract")
            papers_text += (
                f"\n--- Item {i} ---\nID: {placeholder_id}\nTitle: {title}\nAbstract: {abst}\n"
            )

        # Single-line example for batch compactness
        custom_example_flat = ""
        if custom_example:
            # Flatten for batch example
            custom_example_flat = custom_example.replace("\n", "").replace(" ", "")

        return (
            f"""
You are a research assistant. Batch evaluate relevance for the following papers.
{core_text}

Papers to Evaluate:
{papers_text}

Output a JSON LIST of objects.
Example:
[
  {{ "id": "P0001", "score": 8, "reason": "..."{custom_example_flat or ''} }},
  {{ "id": "P0002", "score": 2, "reason": "..."{custom_example_flat or ''} }}
]

Output JSON ONLY:
""",
            id_mapping
        )

    def _resolve_targets(self):
        target_providers_conf = self.config.providers
        targets = []
        if not target_providers_conf:
            for p in self.llm_manager.providers:
                targets.append({"name": p.name, "model": p.model})
        else:
            for item in target_providers_conf:
                if isinstance(item, str):
                    targets.append({"name": item, "model": None})
                elif isinstance(item, dict):
                    targets.append(item)
        return targets

    def _get_provider_key(self, name, model):
        if model:
            return f"{name}_{model}"
        return name

    def _call_provider(self, provider_name, model_name, messages):
        try:
            # Use the new low-level API with optional model target
            response = self.llm_manager.call_provider_api(
                provider_name,
                messages,
                model_name=model_name,
                temperature=0.0,
                max_retries=2,
                max_tokens=getattr(self.config, "max_tokens", 4096),
            )

            content = response.get("content")
            if not content:
                logger.warning(
                    f"[{provider_name}] Received empty content. Raw response: {response}"
                )
                return None

            parsed = repair_and_parse_json(content, source_info=provider_name)

            if parsed and isinstance(parsed, dict) and "score" in parsed:
                return {
                    "score": parsed.get("score"),
                    "reason": parsed.get("reason", "No reason provided"),
                    "custom_result": parsed.get("custom_result"),
                    "model": response["model"],
                }
            else:
                logger.warning(f"[{provider_name}] Invalid JSON format")
                return None

        except Exception as e:
            logger.warning(f"[{provider_name}] Call failed: {e}")
            return None

    def _build_prompt(self, title, abstract):
        core_text, custom_example = self._get_core_instructions()

        return f"""
You are a research assistant. Evaluate if the following paper is relevant.

Paper Title: {title}
Paper Abstract: {abstract}

{core_text}

Output JSON ONLY:
{{
    "score": <int>,
    "reason": "<string>"{custom_example or ''}
}}
"""
