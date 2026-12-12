from __future__ import annotations

from functools import partial
from typing import Any

from psyflow import StimUnit, next_trial_id, set_trial_context

from .utils import TrialPlan


def _set(unit, *, trial_id: int, block_id: str, plan: dict[str, Any], phase: str,
         deadline: float, keys: list[str], stim_id: str) -> None:
    set_trial_context(unit, trial_id=trial_id, phase=phase, deadline_s=deadline, valid_keys=keys,
                      block_id=block_id, condition_id=plan["condition_id"],
                      task_factors={**plan, "stage": phase}, stim_id=stim_id)


def run_trial(win, kb, settings, condition, stim_bank, trigger_runtime, block_id=None, block_idx=None):
    if not isinstance(condition, TrialPlan):
        raise TypeError("Levels-of-processing trials require a preplanned TrialPlan")
    plan = condition.to_dict()
    trial_id = next_trial_id()
    block_name = str(block_id or plan["phase"])
    data: dict[str, Any] = {"trial_id": trial_id, "block_id": block_name,
                            "subject_id": settings.subject_id, "run_mode": settings.run_mode,
                            "schedule_seed": settings.plan_seed,
                            "block_idx": int(block_idx or 0), **plan}
    unit = partial(StimUnit, win=win, kb=kb, runtime=trigger_runtime)
    keys = list(settings.key_list)

    if plan["phase"] == "encoding":
        level = plan["encoding_level"]
        if level == "structural":
            question = stim_bank.get("question_structural")
        elif level == "phonemic":
            question = stim_bank.get_and_format("question_phonemic", cue=plan["rhyme_cue"])
        else:
            question = stim_bank.get_and_format("question_semantic", sentence=plan["sentence_frame"])
        q = unit(unit_label="encoding_question").add_stim(question)
        _set(q, trial_id=trial_id, block_id=block_name, plan=plan, phase="encoding_question",
             deadline=float(settings.question_duration), keys=[], stim_id=f"question_{level}")
        q.show(duration=float(settings.question_duration), onset_trigger=settings.triggers.get(f"question_{level}")).to_dict(data)

        shown_word = plan["word"].upper() if plan["case_display"] == "upper" else plan["word"].lower()
        target = unit(unit_label="encoding_word").add_stim(stim_bank.rebuild("word", text=shown_word))
        _set(target, trial_id=trial_id, block_id=block_name, plan=plan, phase="encoding_word",
             deadline=float(settings.word_duration), keys=keys, stim_id=plan["item_id"])
        target.capture_response(keys=keys, correct_keys=[plan["correct_key"]], duration=float(settings.word_duration),
                                onset_trigger=settings.triggers.get("encoding_word"),
                                response_trigger={"f": settings.triggers.get("yes_response"), "j": settings.triggers.get("no_response")},
                                terminate_on_response=False).to_dict(data)
        response, rt = target.get_state("response", None), target.get_state("rt", None)
        if response is None:
            blank = unit(unit_label="encoding_response").add_stim(stim_bank.get("fixation"))
            _set(blank, trial_id=trial_id, block_id=block_name, plan=plan, phase="encoding_response",
                 deadline=float(settings.encoding_response_duration), keys=keys, stim_id="response_fixation")
            blank.capture_response(keys=keys, correct_keys=[plan["correct_key"]], duration=float(settings.encoding_response_duration),
                                   response_trigger={"f": settings.triggers.get("yes_response"), "j": settings.triggers.get("no_response")},
                                   timeout_trigger=settings.triggers.get("encoding_timeout"), terminate_on_response=True).to_dict(data)
            response, post_rt = blank.get_state("response", None), blank.get_state("rt", None)
            rt = float(settings.word_duration) + float(post_rt) if response and isinstance(post_rt, (int, float)) else None
        correct = response == plan["correct_key"]
        data.update(response_key=str(response or ""), response_rt=rt, correct=correct,
                    outcome="correct" if correct else ("timeout" if response is None else "error"))
    else:
        target = unit(unit_label="recognition_word").add_stim(stim_bank.rebuild("word", text=plan["word"].lower()))
        _set(target, trial_id=trial_id, block_id=block_name, plan=plan, phase="recognition_word",
             deadline=float(settings.recognition_duration), keys=keys, stim_id=plan["item_id"])
        target.capture_response(keys=keys, correct_keys=[plan["correct_key"]], duration=float(settings.recognition_duration),
                                onset_trigger=settings.triggers.get("recognition_old" if plan["is_old"] else "recognition_new"),
                                response_trigger={"f": settings.triggers.get("old_response"), "j": settings.triggers.get("new_response")},
                                timeout_trigger=settings.triggers.get("recognition_timeout"), terminate_on_response=True).to_dict(data)
        response, rt = target.get_state("response", None), target.get_state("rt", None)
        if response is None: outcome = "timeout"
        elif plan["is_old"]: outcome = "hit" if response == "f" else "miss"
        else: outcome = "false_alarm" if response == "f" else "correct_rejection"
        data.update(response_key=str(response or ""), response_rt=rt,
                    correct=response == plan["correct_key"], outcome=outcome)
    data.update(timed_out=response is None, response_correct=data["correct"])
    if response is None:
        data["response_rt"] = None
    return data

