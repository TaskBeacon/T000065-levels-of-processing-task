from __future__ import annotations

from contextlib import nullcontext
from functools import partial
from pathlib import Path
from typing import Any

import pandas as pd
from psychopy import core
from psyflow import (BlockUnit, StimBank, StimUnit, SubInfo, TaskRunOptions, TaskSettings,
                     context_from_config, initialize_exp, initialize_triggers, load_config,
                     parse_task_run_options, runtime_context)
from src import generate_encoding_plans, generate_recognition_plans, run_trial, summarize_recognition

MODES = ("human", "qa", "sim")
DEFAULT_CONFIG_BY_MODE = {"human": "config/config.yaml", "qa": "config/config_qa.yaml",
                          "sim": "config/config_scripted_sim.yaml"}


def _block(*, name: str, idx: int, plans: list[Any], settings: TaskSettings, win: Any, kb: Any,
           stim_bank: StimBank, trigger_runtime: Any, sink: list[dict[str, Any]]) -> None:
    (BlockUnit(block_id=name, block_idx=idx, settings=settings, window=win, keyboard=kb)
     .add_condition(plans).on_start(lambda _: trigger_runtime.send(settings.triggers.get("block_start")))
     .on_end(lambda _: trigger_runtime.send(settings.triggers.get("block_end")))
     .run_trial(partial(run_trial, stim_bank=stim_bank, trigger_runtime=trigger_runtime,
                        block_id=name, block_idx=idx)).to_dict(sink))


def run(options: TaskRunOptions) -> None:
    root = Path(__file__).resolve().parent
    cfg = load_config(str(options.config_path))
    if options.mode == "human" and ("qa" in cfg["raw"] or "sim" in cfg["raw"]):
        raise ValueError("Human runs cannot use diagnostic configs")
    task = cfg["task_config"]
    if list(task["key_list"]) != ["f", "j"]:
        raise ValueError("The encoding and recognition instructions require F/J")
    path = root / "assets" / "stimuli.csv"
    seed = int(task["plan_seed"])
    encoded = generate_encoding_plans(path, per_cell=task["encoding_items_per_cell"], seed=seed)
    recognition = generate_recognition_plans(path, encoded=encoded, distractors=task["recognition_distractors"], seed=seed)
    if task["total_blocks"] != 2 or task["total_trials"] != len(encoded) + len(recognition):
        raise ValueError("Expected two blocks covering encoding and recognition")
    output_dir, scope, ctx = None, nullcontext(), None
    if options.mode in ("qa", "sim"):
        ctx = context_from_config(task_dir=root, config=cfg, mode=options.mode)
        output_dir, scope = ctx.output_dir, runtime_context(ctx)
    with scope:
        if options.mode == "qa": subject = {"subject_id": "qa"}
        elif options.mode == "sim": subject = {"subject_id": str(ctx.session.participant_id or "sim")}
        else: subject = SubInfo(cfg["subform_config"]).collect()
        settings = TaskSettings.from_dict(cfg["task_config"])
        if output_dir is not None: settings.save_path = str(output_dir)
        settings.add_subinfo(subject)
        settings.run_mode = options.mode
        if options.mode == "qa" and output_dir is not None:
            output_dir.mkdir(parents=True, exist_ok=True)
            settings.res_file, settings.log_file, settings.json_file = str(output_dir / "qa_trace.csv"), str(output_dir / "qa_psychopy.log"), str(output_dir / "qa_settings.json")
        settings.triggers = cfg["trigger_config"]
        trigger_runtime = initialize_triggers(mock=True) if options.mode in ("qa", "sim") else initialize_triggers(cfg)
        win, kb = initialize_exp(settings)
        stim_bank = StimBank(win, cfg["stim_config"]).preload_all()
        settings.save_to_json()
        trigger_runtime.send(settings.triggers.get("experiment_start"))
        StimUnit("instruction", win, kb, runtime=trigger_runtime).add_stim(stim_bank.get("instruction")).wait_and_continue()
        rows: list[dict[str, Any]] = []
        _block(name="encoding", idx=0, plans=encoded, settings=settings, win=win, kb=kb,
               stim_bank=stim_bank, trigger_runtime=trigger_runtime, sink=rows)
        StimUnit("recognition_instruction", win, kb, runtime=trigger_runtime).add_stim(stim_bank.get("recognition_instruction")).wait_and_continue()
        _block(name="recognition", idx=1, plans=recognition, settings=settings, win=win, kb=kb,
               stim_bank=stim_bank, trigger_runtime=trigger_runtime, sink=rows)
        summary = summarize_recognition(rows)
        StimUnit("good_bye", win, kb, runtime=trigger_runtime).add_stim(stim_bank.get_and_format(
            "good_bye", structural=f"{summary['structural_hit_rate']:.1%}", phonemic=f"{summary['phonemic_hit_rate']:.1%}",
            semantic=f"{summary['semantic_hit_rate']:.1%}", false_alarm=f"{summary['false_alarm_rate']:.1%}")).wait_and_continue(terminate=True)
        trigger_runtime.send(settings.triggers.get("experiment_end"))
        pd.DataFrame(rows).to_csv(settings.res_file, index=False)
        trigger_runtime.close()
        core.quit()


def main() -> None:
    root = Path(__file__).resolve().parent
    run(parse_task_run_options(task_root=root, description="Run the Levels-of-Processing task.",
                               default_config_by_mode=DEFAULT_CONFIG_BY_MODE, modes=MODES))


if __name__ == "__main__": main()

