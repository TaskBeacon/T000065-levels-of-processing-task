# Levels of Processing Task

A reference-aligned implementation of Craik and Tulving's incidental-encoding paradigm. Participants make structural, phonemic, or semantic judgments before an unexpected old/new recognition test.

| Field | Value |
|---|---|
| Name | Levels of Processing Task |
| Version | 0.1.1 |
| Date Updated | 2026-12-13 |
| PsyFlow Version | current local runtime |
| PsychoPy Version | current local runtime |
| Modality | Behavioral |
| Language | English |

## 1. Task Overview

- Encoding: 60 five-letter words, balanced across three processing levels and yes/no answers.
- Recognition: all 60 old words mixed with 120 five-letter distractors.
- Primary measures: hit rate by encoding level, false-alarm rate, and corrected recognition.

## 2. Task Flow

![Task Flow](task_flow.png)

### Block-Level Flow

Incidental encoding is followed, without advance warning, by recognition.

### Trial-Level Flow

Encoding: question (2 s), word (200 ms), response interval. Recognition: word and old/new response.

### Controller Logic

There is no adaptive controller. Both clients shuffle CSV targets and probes separately with phase seeds derived from plan_seed. The default 65065 produces a fixed order for all participants. Desktop v0.1.0 used a different hash. Retain version and item_id when pooling results.

Each diagnostic profile uses two targets per cell and 12 distractors, producing 12 encoding and 24 recognition rows. The configured trial_per_block is the framework mean (18 in diagnostics and 120 in human sessions). BlockUnit receives the actual unequal plans. Human entry rejects QA and simulation profiles.

## 3. Configuration Summary

### a. Subject Info

Three-digit participant ID.

### b. Window Settings

1280 x 800, black background, degree units.

### c. Stimuli

Unique five-letter English nouns from `assets/stimuli.csv`.

### d. Timing

Questions last 2 s. During the 200 ms word presentation F means yes and J means no. An early response preserves the display duration. Otherwise fixation allows another 1.8 s to respond. Encoding RT uses nominal word duration plus post-word latency for late responses. Recognition presents lowercase words for up to 3 s with F for old and J for new. Timeouts carry a blank key and missing RT.

### e. Triggers

The mock driver logs question codes 20–22, encoding 30, responses or timeout 40–42, recognition 50–51 and responses or timeout 60–62. Experiment and block boundaries use 1/99 and 10/90.

## 4. Methods (for academic publication)

Participants incidentally encode 60 words while answering case, rhyme, or sentence questions, balanced for yes/no answers. An unexpected recognition phase mixes those words with 120 distractors. Recognition is summarized by hit rate for each encoding level and false alarms to new words.

Divide hits by all old probes of each level and false alarms by all new probes. Timeouts stay in these denominators and have a distinct outcome. Subtract the pooled false alarm rate from each hit rate for corrected recognition. The closing screen reports the component rates. The CSV includes subject_id, run_mode, schedule_seed, item_id, correct_key, response_key, response_rt, timed_out and outcome. The fixed English list has no cross-level item counterbalancing or dialect-specific rhyme norms.

## 5. Run

```powershell
python main.py human
python main.py qa
python main.py sim --config config/config_scripted_sim.yaml
python main.py sim --config config/config_sampler_sim.yaml
```

## 6. Evidence

The primary protocol is Experiment 2 of Craik and Tulving (1975). Browser-friendly visual questions and sequential old/new responses are documented adaptations; the 3 x 2 encoding design and surprise recognition structure are preserved.
