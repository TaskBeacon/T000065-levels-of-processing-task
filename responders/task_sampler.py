from __future__ import annotations

import random as _random
from dataclasses import dataclass, field
from typing import Any

from psyflow.sim.contracts import Action, Feedback, Observation, SessionInfo


@dataclass
class TaskSamplerResponder:
    continue_key: str = "space"
    accuracy: float = 0.9
    rt_mean_s: float = 0.35
    rt_sd_s: float = 0.06
    forced_error_trials: list[int] = field(default_factory=list)
    forced_timeout_trials: list[int] = field(default_factory=list)

    def __post_init__(self) -> None: self._rng: Any = None
    def start_session(self, session: SessionInfo, rng: Any) -> None: self._rng = rng
    def on_feedback(self, fb: Feedback) -> None: return None
    def end_session(self) -> None: self._rng = None
    def _draw(self) -> float: return float(self._rng.random()) if hasattr(self._rng, "random") else _random.random()
    def _rt(self) -> float:
        if hasattr(self._rng, "normal"): return max(0.005, float(self._rng.normal(self.rt_mean_s, self.rt_sd_s)))
        if hasattr(self._rng, "gauss"): return max(0.005, float(self._rng.gauss(self.rt_mean_s, self.rt_sd_s)))
        return self.rt_mean_s

    def act(self, obs: Observation) -> Action:
        keys = [str(key) for key in list(obs.valid_keys or [])]
        if not keys: return Action(key=None, rt_s=None)
        factors = dict(getattr(obs, "task_factors", {}) or {})
        stage = str(factors.get("stage", getattr(obs, "phase", "")))
        if stage in {"instruction", "recognition_instruction", "good_bye"}:
            return Action(key=self.continue_key if self.continue_key in keys else keys[0], rt_s=0.05)
        trial_id = int(getattr(obs, "trial_id", -1)) if str(getattr(obs, "trial_id", "")).isdigit() else -1
        if trial_id in self.forced_timeout_trials: return Action(key=None, rt_s=None)
        if stage not in {"encoding_word", "encoding_response", "recognition_word"}: return Action(key=None, rt_s=None)
        correct = str(factors.get("correct_key", keys[0]))
        choose_correct = trial_id not in self.forced_error_trials and self._draw() <= self.accuracy
        key = correct if choose_correct and correct in keys else next((k for k in keys if k != correct), keys[0])
        return Action(key=key, rt_s=self._rt())

