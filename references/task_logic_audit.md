# Levels of Processing Task Logic Audit

## 1. Paradigm Intent
Test whether incidental recognition improves from structural through phonemic to semantic encoding.

## 2. Block/Trial Workflow
Encoding contains 60 randomized trials: visual question 2.0 s, five-letter word 0.2 s, then a response-only interval up to 1.8 s. Only after encoding ends is an unexpected recognition test announced. Recognition randomizes 60 old and 120 new words, one at a time, with a 3.0 s deadline.

## 3. Condition Semantics
The encoding design is `processing level` (structural/phonemic/semantic) x `expected answer` (yes/no), with 10 items per cell. Recognition status is old/new.

## 4. Response and Scoring Rules
During encoding F=yes and J=no. During recognition F=old and J=new. Recognition outcomes are hit, miss, false alarm, correct rejection, or timeout. Primary scores are old-word hit rate by encoding level and false-alarm-corrected recognition.

## 5. Stimulus Layout Plan
Questions and words are centered independently on a black field. Structural words vary uppercase/lowercase; phonemic questions show a non-list rhyme cue; semantic questions show one sentence frame. No recognition hint appears before encoding ends.

## 6. Trigger Plan
Distinct triggers mark each question level, encoding word, yes/no response, old/new recognition item, old/new response, timeout, and block boundary.

## 7. Architecture Decisions (Auditability)
PsyFlow owns trial identity, phase timing, response capture, triggers, context, and persistence. Task-local CSV planning is required because item identity, exact six-cell balance, and old/new linkage cannot be represented by label-only scheduling.

## 8. Inference Log
The original auditory question is rendered visually for an audio-free implementation. The original paper's typed 180-word checklist is adapted to one-at-a-time F/J recognition with a 3 s deadline. These change delivery, not target status or encoding-condition semantics.

Local implementation choices (inferred). Both clients accept an answer during the 200 ms exposure while keeping the word visible for its full duration. Only unanswered trials then show fixation for up to 1.8 s. F/J is fixed by the two sets of instructions and trigger labels. Timeout is a separate outcome and contributes to the denominator of the relevant probe rate. The diagnostic sample uses two items per encoding cell and 12 distractors. Its 12 + 24 rows exercise all cells without claiming formal study proportions. Version 0.1.1 uses the browser's 32-bit phase hash for both clients. The item set and its assignment to levels are fixed across participants.

