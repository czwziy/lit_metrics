import argparse
import sys
import os
import json
import pandas as pd
import bibtexparser
from concurrent.futures import ThreadPoolExecutor, as_completed
from tqdm import tqdm
import time
import statistics
import queue
import threading
import itertools

# Add tools path for direct execution
current_dir = os.path.dirname(os.path.abspath(__file__))
tools_dir = os.path.abspath(os.path.join(current_dir, "..", "..", "tools"))
if tools_dir not in sys.path:
    sys.path.insert(0, tools_dir)

from llm_manager import LLMManager
from logger import setup_logger
from config import ScreeningConfig
from worker import ScreeningWorker

# New imports
from bib_utils import generate_unique_id

try:
    from llm_cache import configure_cache
except ImportError:
    configure_cache = None

logger = setup_logger("screen-bib")


def init_config(bib_path):
    """
    Initialize configuration based on a BibTeX file.
    Creates a 'screen' directory as a sibling of the bib file's parent directory.
    (e.g., refs/data.bib -> screen/screening_config_data.yaml)
    Populates providers from Global Agent Config.
    """
    if configure_cache:
        configure_cache(enabled=False)

    if not os.path.exists(bib_path):
        logger.error(f"Bib file not found: {bib_path}")
        return

    abs_bib_path = os.path.abspath(bib_path)
    bib_dir = os.path.dirname(abs_bib_path)  # e.g. .../refs
    parent_dir = os.path.dirname(bib_dir)  # e.g. .../project

    # Create sibling 'screen' directory
    screen_dir = os.path.join(parent_dir, "screen")
    os.makedirs(screen_dir, exist_ok=True)

    bib_filename = os.path.basename(bib_path)
    bib_name_no_ext = os.path.splitext(bib_filename)[0]

    config_filename = f"screening_config_{bib_name_no_ext}.yaml"
    config_path = os.path.join(screen_dir, config_filename)

    # Load available providers
    llm_manager = LLMManager()

    # Store as structured dicts
    available_providers = []
    for p in llm_manager.providers:
        available_providers.append({"name": p.name, "model": p.model})

    config = ScreeningConfig()
    config.input_file = abs_bib_path
    # Default output path in the same screen dir
    config.output_file = os.path.join(screen_dir, f"{bib_name_no_ext}_results.xlsx")
    config.providers = available_providers

    config.save(config_path)
    print(f"配置文件已生成: {config_path}")
    print("请打开文件修改 'topic' 和 'objective' 等参数，然后执行 run 命令。")


def load_progress(progress_file):
    """Load processed IDs from JSONL file."""
    processed = {}
    if os.path.exists(progress_file):
        with open(progress_file, "r", encoding="utf-8") as f:
            for line in f:
                try:
                    data = json.loads(line)
                    processed[data["id"]] = data
                except Exception:
                    pass
    return processed


def run_screening(args):
    if not os.path.exists(args.config):
        print(f"Config file {args.config} not found.")
        return

    config = ScreeningConfig.load(args.config)

    # --- Config Cache ---
    if configure_cache:
        if getattr(config, "enable_cache", True):
            # Cache dir is sibling to output file: .cache/
            output_dir = os.path.dirname(os.path.abspath(config.output_file))
            cache_dir = os.path.join(output_dir, ".cache")
            configure_cache(cache_dir=cache_dir, enabled=True)
            logger.info(f"LLM Cache enabled at: {cache_dir}")
        else:
            configure_cache(enabled=False)
            logger.info("LLM Cache disabled by config.")
    # --------------------

    llm_manager = LLMManager()
    if not llm_manager.providers:
        logger.error("No LLM providers found in global agent config.")
        return

    worker = ScreeningWorker(config, llm_manager)

    # 1. Load BibTeX
    logger.info(f"Loading BibTeX from {config.input_file}...")
    try:
        with open(config.input_file, "r", encoding="utf-8") as f:
            bib_db = bibtexparser.load(f)
    except Exception as e:
        logger.error(f"Failed to load BibTeX: {e}")
        return

    all_entries = bib_db.entries
    logger.info(f"Total entries in BibTeX: {len(all_entries)}")

    # Update IDs using generate_unique_id
    logger.info("Normalizing Entry IDs...")
    for entry in all_entries:
        try:
            entry["ID"] = generate_unique_id(entry)
        except Exception as e:
            logger.warning(
                f"Failed to generate ID for entry: {entry.get('title','?')}. Error: {e}"
            )
            pass

    # Get output directory for progress files
    output_dir = os.path.dirname(os.path.abspath(config.output_file))

    # 3. Execution Mode Dispatch
    if config.mode == "multi":
        run_multi_mode_pipeline(config, all_entries, worker, output_dir)
    else:
        run_single_mode_pool(config, all_entries, worker, output_dir)


def run_single_mode_pool(config, all_entries, worker, output_dir):
    """
    Load Balancing Single Mode:
    - Task: Process all pending papers.
    - Resources: N Providers.
    - Logic:
      1. Divide papers into Batches.
      2. Put Batches into a Queue.
      3. Start M Threads (Workers).
      4. Each Thread grabs a Batch, picks a Provider (Round Robin), and executes.
      5. If success -> Write to shared progress file.
      6. If fail -> Retry with NEXT provider (infinite retry until success).
      7. This ensures all batches are processed as long as at least one provider works.
    """
    base_name = os.path.splitext(os.path.basename(config.output_file))[0]
    progress_file = os.path.join(output_dir, f"{base_name}_progress.jsonl")

    processed_map = load_progress(progress_file)

    # Normalize BibTeX escape sequences in processed IDs for matching
    def normalize_id(id_str):
        if not id_str:
            return id_str
        return id_str.replace("\\_", "_").replace("\\.", ".").lower()

    processed_ids = {normalize_id(pid) for pid in processed_map.keys()}

    # Filter pending
    pending_entries = [
        e for e in all_entries if normalize_id(e.get("ID", "")) not in processed_ids
    ]

    logger.info(
        f"[Single Mode] Found {len(processed_ids)} processed. Pending: {len(pending_entries)}"
    )

    # 2. Prepare Providers List (Round Robin Iterator)
    # We use a thread-safe way to get the 'next' provider
    targets = worker._resolve_targets()
    if not targets:
        logger.error("No providers available!")
        return

    if not pending_entries:
        logger.info("All entries processed.")
        _generate_excel(config, all_entries, targets, base_name, output_dir, mode="single")
        return

    # 1. Prepare Task Queue (Batches)
    task_queue = queue.Queue()
    inf_batch_size = getattr(config, "inference_batch_size", 10)

    total_batches = 0
    for i in range(0, len(pending_entries), inf_batch_size):
        batch = pending_entries[i : i + inf_batch_size]
        task_queue.put(batch)
        total_batches += 1

    logger.info(f"Created {total_batches} batches for processing.")

    provider_cycle = itertools.cycle(targets)
    provider_lock = threading.Lock()

    def get_next_provider():
        with provider_lock:
            return next(provider_cycle)

    # File lock for writing progress
    file_lock = threading.Lock()

    # 3. Worker Thread Function
    def worker_thread_func(pbar):
        while True:
            try:
                # Non-blocking get with timeout to allow clean exit check
                batch = task_queue.get_nowait()
            except queue.Empty:
                break

            # Try to process this batch
            success = False
            # Keep trying different providers until success (infinite retry)
            # This ensures all batches are processed as long as at least one provider works
            attempts = 0

            while not success:
                target = get_next_provider()
                p_key = worker._get_provider_key(target["name"], target.get("model"))
                attempts += 1

                try:
                    # Execute
                    results = worker.evaluate_batch(batch, target)

                    if results:
                        # Success! Write to file
                        with file_lock:
                            with open(progress_file, "a", encoding="utf-8") as f:
                                for res in results:
                                    rid_lower = res["id"].lower()
                                    # Check if already processed (by this or another thread)
                                    if rid_lower not in processed_map:
                                        f.write(json.dumps(res, ensure_ascii=False) + "\n")
                                        processed_map[rid_lower] = res
                                    else:
                                        logger.info(f"Duplicate ID {res['id']} skipped (already processed)")
                        success = True
                        if attempts > 1:
                            logger.info(f"Batch succeeded after {attempts} attempts using {p_key}")
                        pbar.update(len(batch))
                    else:
                        # logical failure (empty return), try next provider
                        logger.warning(f"Batch returned empty on {p_key} (attempt {attempts}). Retrying with next provider...")

                except Exception as e:
                    logger.warning(
                        f"Batch failed on {p_key} (attempt {attempts}): {e}. Retrying with next provider..."
                    )

            task_queue.task_done()

    # 4. Run Threads
    pbar = tqdm(total=len(pending_entries), desc="Screening (Load Balance)")
    threads = []
    for _ in range(min(config.max_workers, total_batches)):
        t = threading.Thread(target=worker_thread_func, args=(pbar,))
        t.start()
        threads.append(t)

    for t in threads:
        t.join()

    pbar.close()

    # Generate Report
    _generate_excel(config, all_entries, targets, base_name, output_dir, mode="single")


def run_multi_mode_pipeline(config, all_entries, worker, output_dir):
    """
    New Logic:
    1. Resolve all target providers.
    2. Start ONE thread per provider.
    3. Each thread processes ALL papers sequentially (high throughput for that provider, no blocking others).
    """
    targets = worker._resolve_targets()
    logger.info(
        f"[Multi Mode] Starting independent pipelines for {len(targets)} providers..."
    )

    base_name = os.path.splitext(os.path.basename(config.output_file))[0]

    # Early exit check: if all providers have all entries processed, skip processing
    all_processed = True
    for t in targets:
        p_key = worker._get_provider_key(t["name"], t.get("model"))
        safe_key = "".join(c if c.isalnum() else "_" for c in p_key)
        p_prog_file = os.path.join(output_dir, f"{base_name}_progress_{safe_key}.jsonl")
        
        processed_map = load_progress(p_prog_file)
        processed_ids = {pid.lower() for pid in processed_map.keys()}
        pending = [e for e in all_entries if e.get("ID", "").lower() not in processed_ids]
        
        if pending:
            all_processed = False
            break
    
    if all_processed:
        logger.info("All entries processed for all providers.")
        _generate_excel(config, all_entries, targets, base_name, output_dir, mode="multi")
        return

    # 1. Define the task for a single provider thread
    def provider_pipeline_task(target_conf):
        p_name = target_conf["name"]
        p_model = target_conf.get("model")
        p_key = worker._get_provider_key(p_name, p_model)

        # Dedicated progress file for this provider
        # Sanitize key for filename
        safe_key = "".join(c if c.isalnum() else "_" for c in p_key)
        p_prog_file = os.path.join(output_dir, f"{base_name}_progress_{safe_key}.jsonl")

        # Load progress
        processed_map = load_progress(p_prog_file)

        # Normalize BibTeX escape sequences in processed IDs for matching
        def normalize_id(id_str):
            if not id_str:
                return id_str
            return id_str.replace("\\_", "_").replace("\\.", ".").lower()

        processed_ids = {normalize_id(pid) for pid in processed_map.keys()}

        pending = [
            e for e in all_entries if normalize_id(e.get("ID", "")) not in processed_ids
        ]
        logger.info(f"[{p_key}] Starting. Pending: {len(pending)}/{len(all_entries)}")

        if not pending:
            return p_key, True

        try:
            with open(p_prog_file, "a", encoding="utf-8") as f_out:
                # Serial execution for this provider (Batch Mode)
                count = 0

                # Determine inference batch size
                inf_batch_size = getattr(config, "inference_batch_size", 10)

                # Create chunks
                for i in range(0, len(pending), inf_batch_size):
                    chunk = pending[i : i + inf_batch_size]

                    # Call Worker in Batch
                    batch_results = worker.evaluate_batch(chunk, target_conf)

                    # Write results immediately
                    for res in batch_results:
                        if res and res.get("score_data"):
                            record = {"id": res["id"], "score_data": res["score_data"]}
                            f_out.write(json.dumps(record, ensure_ascii=False) + "\n")
                            count += 1

                    f_out.flush()

                    # Check for partial failures (not strictly necessary to retry immediately,
                    # missing IDs will be picked up next run)

                    # Log progress based on SAVING batch_size
                    if count > 0 and count % config.batch_size < inf_batch_size:
                        # Approximate trigger for logging close to the save interval
                        # Or just log every N chunks?
                        # Let's stick to the previous logic: if we crossed a threshold
                        pass

                    msg = f"[{p_key}] Processed {count} items..."
                    # Log periodically
                    if count % config.batch_size < inf_batch_size and count > 0:
                        logger.info(msg)

        except Exception as e:
            logger.error(f"[{p_key}] Pipeline failed: {e}")
            return p_key, False

        return p_key, True

    # 2. Launch threads
    with ThreadPoolExecutor(max_workers=len(targets)) as executor:
        futures = [executor.submit(provider_pipeline_task, t) for t in targets]

        # Wait for all
        for f in as_completed(futures):
            try:
                pk, status = f.result()
                logger.info(f"Pipeline [{pk}] finished.")
            except Exception as e:
                logger.error(f"Pipeline crashed: {e}")

    # 3. Merge Phase
    logger.info("All pipelines finished. Merging results...")
    _generate_excel(config, all_entries, targets, base_name, output_dir, mode="multi")


def _merge_single_mode_results(config, all_entries, base_name, output_dir):
    """
    Merge single mode progress file with BibTeX entries to include title and abstract.
    Returns list of merged result dicts.
    """
    progress_file = os.path.join(output_dir, f"{base_name}_progress.jsonl")
    
    # Load progress from JSONL
    progress_map = load_progress(progress_file)
    
    # Build master map from BibTeX entries
    master_map = {}
    for entry in all_entries:
        eid = entry.get("ID")
        master_map[eid] = {
            "id": eid,
            "title": entry.get("title"),
            "abstract": entry.get("abstract"),
        }
    
    # Merge progress data into master map
    # Normalize BibTeX escape sequences for matching
    def normalize_id(id_str):
        if not id_str:
            return id_str
        return id_str.replace("\\_", "_").replace("\\.", ".").lower()

    # Create normalized mapping for progress data
    normalized_progress_map = {normalize_id(pid): data for pid, data in progress_map.items()}

    for eid, entry in master_map.items():
        eid_normalized = normalize_id(eid)
        # Find matching progress record by normalized ID
        if eid_normalized in normalized_progress_map:
            progress_data = normalized_progress_map[eid_normalized]
            entry["score_data"] = progress_data.get("score_data")
            entry["provider_key"] = progress_data.get("provider_key")

    return list(master_map.values())


def _merge_multi_mode_results(config, all_entries, targets, base_name, output_dir):
    """
    Merge multi mode progress files with BibTeX entries.
    Returns list of merged result dicts.
    """
    # Prepare master map: id -> {id, title, ..., scores: {prov_key: score_data}}
    master_map = {}
    for entry in all_entries:
        eid = entry.get("ID")
        master_map[eid] = {
            "id": eid,
            "title": entry.get("title"),
            "abstract": entry.get("abstract"),
            "scores": {},
        }

    # Read each provider's progress file
    def get_key(t):
        n = t["name"]
        m = t.get("model")
        return f"{n}_{m}" if m else n

    for t in targets:
        p_key = get_key(t)
        safe_key = "".join(c if c.isalnum() else "_" for c in p_key)
        p_prog_file = os.path.join(output_dir, f"{base_name}_progress_{safe_key}.jsonl")

        if os.path.exists(p_prog_file):
            # Normalize BibTeX escape sequences for matching
            def normalize_id(id_str):
                if not id_str:
                    return id_str
                return id_str.replace("\\_", "_").replace("\\.", ".").lower()

            with open(p_prog_file, "r", encoding="utf-8") as f:
                for line in f:
                    try:
                        rec = json.loads(line)
                        rid_normalized = normalize_id(rec["id"])
                        # Find matching entry by normalized ID
                        for eid, entry in master_map.items():
                            if normalize_id(eid) == rid_normalized:
                                entry["scores"][p_key] = rec["score_data"]
                                break
                    except Exception:
                        pass

    return list(master_map.values())


def _generate_excel(config, all_entries, targets, base_name, output_dir, mode="multi"):
    """
    Unified entry point for generating Excel reports.
    
    Args:
        config: ScreeningConfig object
        all_entries: List of BibTeX entries
        targets: List of provider configurations
        base_name: Base name for progress files
        output_dir: Output directory path
        mode: 'single' or 'multi'
    """
    # Merge results based on mode
    if mode == "single":
        merged_results = _merge_single_mode_results(config, all_entries, base_name, output_dir)
    else:
        merged_results = _merge_multi_mode_results(config, all_entries, targets, base_name, output_dir)
    
    if not merged_results:
        logger.warning("No results to save.")
        return

    # Convert merged results to DataFrame rows
    data_rows = []
    for res in merged_results:
        row = {
            "ID": res.get("id"),
            "Title": res.get("title"),
            "Abstract": res.get("abstract"),
            "Human_Decision": "",
        }

        # Handle Single Mode structure
        if "score_data" in res:
            sd = res["score_data"]
            pk = res.get("provider_key", "Unknown")

            # Consolidated Columns
            row["Final_Score"] = sd.get("score")
            row["Final_Reason"] = sd.get("reason")
            row["Custom_Result"] = sd.get("custom_result")
            row["Evaluator"] = pk
            row["Model_Used"] = sd.get("model")

            # For stats, just use this one
            if isinstance(sd.get("score"), (int, float)):
                row["Avg_Score"] = sd.get("score")
                row["Max_Score"] = sd.get("score")
                row["Divergence"] = 0

        # Handle Multi Mode structure
        elif "scores" in res:
            scores_map = res["scores"]
            valid_scores = []
            for prov, detail in scores_map.items():
                s = detail.get("score")
                row[f"{prov}_Score"] = s
                row[f"{prov}_Reason"] = detail.get("reason")
                row[f"{prov}_Custom"] = detail.get("custom_result")

                # Collect for stats
                if isinstance(s, (int, float)):
                    valid_scores.append(s)

            # Calculate Statistics
            if valid_scores:
                row["Avg_Score"] = round(statistics.mean(valid_scores), 2)
                row["Max_Score"] = max(valid_scores)
                if len(valid_scores) > 1:
                    row["Divergence"] = round(statistics.stdev(valid_scores), 2)
                else:
                    row["Divergence"] = 0.0
            else:
                row["Avg_Score"] = 0
                row["Max_Score"] = 0
                row["Divergence"] = 0

        data_rows.append(row)

    df = pd.DataFrame(data_rows)

    # Sorting columns
    # Common front columns
    cols_order = [
        "ID",
        "Human_Decision",
        "Avg_Score",
        "Max_Score",
        "Divergence",
    ]

    # If Single Mode consolidated
    if "Final_Score" in df.columns:
        cols_order += ["Final_Score", "Final_Reason", "Custom_Result", "Evaluator"]

    cols_order += ["Title", "Abstract"]

    # Dynamic Provider Columns (Multi Mode)
    score_cols = [
        c
        for c in df.columns
        if "_Score" in c and c not in ["Avg_Score", "Max_Score", "Final_Score"]
    ]

    # Sort providers alphabetically
    providers = sorted(list(set([c.replace("_Score", "") for c in score_cols])))

    dynamic_cols = []
    for p in providers:
        dynamic_cols.append(f"{p}_Score")
        dynamic_cols.append(f"{p}_Reason")
        dynamic_cols.append(f"{p}_Custom")

    final_cols = cols_order + dynamic_cols
    # Add remaning
    remaining = [c for c in df.columns if c not in final_cols]
    final_cols += remaining

    # Filter valid
    final_cols = [c for c in final_cols if c in df.columns]

    df = df[final_cols]

    df.to_excel(config.output_file, index=False)
    logger.info(f"Excel saved to {config.output_file}")


def run_manual_merge(args):
    """
    Manually merge specific progress files into an Excel report.
    """
    if not os.path.exists(args.bib):
        logger.error(f"Bib file not found: {args.bib}")
        return

    # 1. Load BibTeX
    logger.info(f"Loading BibTeX from {args.bib}...")
    try:
        with open(args.bib, "r", encoding="utf-8") as f:
            bib_db = bibtexparser.load(f)
    except Exception as e:
        logger.error(f"Failed to load BibTeX: {e}")
        return

    all_entries = bib_db.entries
    logger.info(f"Total entries in BibTeX: {len(all_entries)}")

    # Update IDs (Must match what was used during screening)
    for entry in all_entries:
        try:
            entry["ID"] = generate_unique_id(entry)
        except:
            pass

    # 2. Prepare Master Map (structure depends on mode)
    master_map = {}
    for entry in all_entries:
        eid = entry.get("ID")
        if args.mode == "single":
            # Single mode: no "scores" field, will add "score_data" later
            master_map[eid] = {
                "id": eid,
                "title": entry.get("title"),
                "abstract": entry.get("abstract"),
            }
        else:
            # Multi mode: initialize with empty "scores" dict
            master_map[eid] = {
                "id": eid,
                "title": entry.get("title"),
                "abstract": entry.get("abstract"),
                "scores": {},
            }

    # Create case-insensitive ID mapping for O(1) lookup
    id_to_entry = {eid.lower(): entry for eid, entry in master_map.items()}

    # 3. Process each specified JSONL file
    for prog_file in args.jsonl_files:
        if not os.path.exists(prog_file):
            logger.warning(f"Progress file not found: {prog_file}")
            continue

        # Infer provider name from filename or content?
        # Filename usually: base_progress_ProviderName.jsonl
        # Let's try to parse provider key from filename, or better,
        # since we don't know the exact key format used, we can just use the filename base
        # OR (Better) we just use the provider info saved IN the JSONL if available?
        # But our JSONL only has {id, score_data}.
        # score_data has {score, reason, model}.
        # We can use the filename to guess the column name.

        fname = os.path.basename(prog_file)

        if args.mode == "single":
            # In single mode, we treat all files as contributing to the same result set (Load Balancing)
            # We expect records to have {id, score_data, provider_key}
            logger.info(f"Merging file: {fname} (Mode: Single)")
            with open(prog_file, "r", encoding="utf-8") as f:
                for line in f:
                    try:
                        rec = json.loads(line)
                        # O(1) lookup using case-insensitive mapping
                        entry = id_to_entry.get(rec["id"].lower())
                        if entry:
                            entry["score_data"] = rec["score_data"]
                            entry["provider_key"] = rec.get("provider_key", "Unknown")
                    except Exception as e:
                        logger.warning(f"Failed to parse record in {fname}: {e}")
        else:
            # Multi mode: use p_key
            # Try to extract a meaningful name.
            # Default strategy: use whole filename (minus extensions) as provider key
            p_key = os.path.splitext(fname)[0]
            # Remove common prefix if present
            if "_progress_" in p_key:
                p_key = p_key.split("_progress_")[-1]

            logger.info(f"Merging file: {fname} (Key: {p_key})")
            with open(prog_file, "r", encoding="utf-8") as f:
                for line in f:
                    try:
                        rec = json.loads(line)
                        # O(1) lookup using case-insensitive mapping
                        entry = id_to_entry.get(rec["id"].lower())
                        if entry:
                            entry["scores"][p_key] = rec["score_data"]
                    except Exception as e:
                        logger.warning(f"Failed to parse record in {fname}: {e}")

    # Generate Excel
    # Create a minimal config object for _generate_excel
    class MinimalConfig:
        def __init__(self):
            self.output_file = args.output
    
    minimal_config = MinimalConfig()
    
    # Get output directory and base name
    output_dir = os.path.dirname(os.path.abspath(args.output))
    base_name = os.path.splitext(os.path.basename(args.output))[0]
    
    # Create targets list (empty for manual merge)
    targets = []
    
    _generate_excel(minimal_config, all_entries, targets, base_name, output_dir, mode=args.mode)


def run_auto_merge(args):
    """
    Auto merge results based on config file.
    Automatically finds progress files and generates Excel.
    """
    if not os.path.exists(args.config):
        logger.error(f"Config file not found: {args.config}")
        return

    config = ScreeningConfig.load(args.config)

    # 1. Load BibTeX entries from config.input_file
    logger.info(f"Loading BibTeX from {config.input_file}...")
    try:
        with open(config.input_file, "r", encoding="utf-8") as f:
            bib_db = bibtexparser.load(f)
    except Exception as e:
        logger.error(f"Failed to load BibTeX: {e}")
        return

    all_entries = bib_db.entries
    logger.info(f"Total entries in BibTeX: {len(all_entries)}")

    # 2. Normalize entry IDs (must match what was used during screening)
    logger.info("Normalizing Entry IDs...")
    for entry in all_entries:
        try:
            entry["ID"] = generate_unique_id(entry)
        except Exception as e:
            logger.warning(
                f"Failed to generate ID for entry: {entry.get('title','?')}. Error: {e}"
            )
            pass

    # 3. Resolve target providers using LLMManager and ScreeningWorker
    llm_manager = LLMManager()
    if not llm_manager.providers:
        logger.error("No LLM providers found in global agent config.")
        return

    worker = ScreeningWorker(config, llm_manager)
    targets = worker._resolve_targets()

    if not targets:
        logger.error("No providers available!")
        return

    # 4. Extract base_name and output_dir from config.output_file
    base_name = os.path.splitext(os.path.basename(config.output_file))[0]
    output_dir = os.path.dirname(os.path.abspath(config.output_file))

    # 5. Generate Excel report
    logger.info(f"Generating Excel report at {config.output_file}...")
    _generate_excel(config, all_entries, targets, base_name, output_dir, mode=config.mode)


def run_export(args):
    """
    Export selected papers from Excel to BibTeX file.
    Filters papers where Human_Decision column is truthy (1, "1", "yes", etc.)
    Also generates a Markdown report file with the same name as the output.
    """
    # Validate inputs
    if not os.path.exists(args.excel):
        logger.error(f"Excel file not found: {args.excel}")
        return
    if not os.path.exists(args.bib):
        logger.error(f"BibTeX file not found: {args.bib}")
        return

    # 1. Read Excel and get selected IDs
    logger.info(f"Loading Excel from {args.excel}...")
    try:
        df = pd.read_excel(args.excel)
    except Exception as e:
        logger.error(f"Failed to load Excel: {e}")
        return

    # Check Human_Decision column
    if "Human_Decision" not in df.columns:
        logger.error("Column 'Human_Decision' not found in Excel file")
        return

    # Filter selected rows (truthy values: 1, "1", "yes", "included", etc.)
    df_selected = df[df["Human_Decision"].notna() & (df["Human_Decision"] != 0) & (df["Human_Decision"].astype(str).str.lower() != "no") & (df["Human_Decision"].astype(str).str.lower() != "exclude")]

    selected_ids = set(df_selected["ID"].astype(str).str.lower())
    logger.info(f"Found {len(selected_ids)} selected papers out of {len(df)} total")

    if not selected_ids:
        logger.warning("No papers selected (Human_Decision is empty/0/no/exclude for all rows)")
        return

    # 2. Load original BibTeX
    logger.info(f"Loading BibTeX from {args.bib}...")
    try:
        with open(args.bib, "r", encoding="utf-8") as f:
            bib_db = bibtexparser.load(f)
    except Exception as e:
        logger.error(f"Failed to load BibTeX: {e}")
        return

    # 3. Normalize IDs for matching
    def normalize_id(id_str):
        if not id_str:
            return id_str
        return id_str.replace("\\_", "_").replace("\\.", ".").lower()

    # Build ID mapping
    selected_entries = []
    for entry in bib_db.entries:
        # Generate normalized ID (must match what was used in Excel)
        try:
            entry["ID"] = generate_unique_id(entry)
        except:
            pass

        entry_id_normalized = normalize_id(entry.get("ID", ""))

        # Check if this entry is selected
        if entry_id_normalized in selected_ids:
            selected_entries.append(entry)
            logger.debug(f"Selected: {entry['ID']} - {entry.get('title', 'N/A')[:50]}")

    # 4. Write selected entries to new BibTeX file
    logger.info(f"Writing {len(selected_entries)} selected entries to {args.output}...")

    # Create output directory if needed
    output_dir = os.path.dirname(os.path.abspath(args.output))
    os.makedirs(output_dir, exist_ok=True)

    # Write BibTeX
    bib_db_selected = bibtexparser.bibdatabase.BibDatabase()
    bib_db_selected.entries = selected_entries

    try:
        with open(args.output, "w", encoding="utf-8") as f:
            bibtexparser.dump(bib_db_selected, f)
        logger.info(f"Successfully exported {len(selected_entries)} papers to {args.output}")
    except Exception as e:
        logger.error(f"Failed to write BibTeX: {e}")
        return

    # 5. Generate Markdown report
    md_output = os.path.splitext(args.output)[0] + ".md"
    logger.info(f"Generating Markdown report: {md_output}...")

    from datetime import datetime

    # Build report content
    report_lines = []
    report_lines.append("# 文献导出报告")
    report_lines.append("")
    report_lines.append(f"**导出时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    report_lines.append("")
    report_lines.append("## 导出摘要")
    report_lines.append("")
    report_lines.append(f"- **原始文献总数**: {len(df)}")
    report_lines.append(f"- **选中文献数**: {len(selected_entries)}")
    report_lines.append(f"- **选中率**: {len(selected_entries) / len(df) * 100:.2f}%")
    report_lines.append("")
    report_lines.append("## 文件信息")
    report_lines.append("")
    report_lines.append(f"- **Excel 源文件**: `{args.excel}`")
    report_lines.append(f"- **BibTeX 源文件**: `{args.bib}`")
    report_lines.append(f"- **输出 BibTeX 文件**: `{args.output}`")

    # Write Markdown report
    try:
        with open(md_output, "w", encoding="utf-8") as f:
            f.write("\n".join(report_lines))
        logger.info(f"Successfully generated Markdown report: {md_output}")
    except Exception as e:
        logger.error(f"Failed to write Markdown report: {e}")


def main():
    parser = argparse.ArgumentParser(description="Administer Screen-Bib")
    subparsers = parser.add_subparsers(dest="command")

    # Init
    parser_init = subparsers.add_parser("init", help="Generate config file")
    parser_init.add_argument("bib_path", help="Path to reference BibTeX file")

    # Run
    parser_run = subparsers.add_parser("run", help="Run screening")
    parser_run.add_argument("--config", required=True, help="Path to config file")

    # Auto Merge
    parser_auto_merge = subparsers.add_parser("auto-merge", help="Auto merge results based on config file")
    parser_auto_merge.add_argument("--config", required=True, help="Path to config file")

    # Merge
    parser_merge = subparsers.add_parser("merge", help="Manually merge results")
    parser_merge.add_argument(
        "--bib", required=True, help="Path to original BibTeX file"
    )
    parser_merge.add_argument(
        "--output", required=True, help="Path to output Excel file"
    )
    parser_merge.add_argument(
        "jsonl_files", nargs="+", help="List of JSONL progress files to merge"
    )
    parser_merge.add_argument(
        "--mode",
        choices=["single", "multi"],
        default="multi",
        help="Merge mode: 'single' for consolidated columns, 'multi' for per-provider columns",
    )

    # Export
    parser_export = subparsers.add_parser("export", help="Export selected papers from Excel to BibTeX")
    parser_export.add_argument(
        "--excel", required=True, help="Path to Excel file with Human_Decision column"
    )
    parser_export.add_argument(
        "--bib", required=True, help="Path to original BibTeX file"
    )
    parser_export.add_argument(
        "--output", required=True, help="Path to output BibTeX file for selected papers"
    )

    args = parser.parse_args()

    if args.command == "init":
        init_config(args.bib_path)
    elif args.command == "run":
        run_screening(args)
    elif args.command == "auto-merge":
        run_auto_merge(args)
    elif args.command == "merge":
        run_manual_merge(args)
    elif args.command == "export":
        run_export(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
