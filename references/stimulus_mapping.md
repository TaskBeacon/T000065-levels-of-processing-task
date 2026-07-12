# Stimulus Mapping

## Mapping Table

| Condition | Stage/Phase | Stimulus IDs | Participant-Facing Content | Source Paper ID | Evidence (quote/figure/table) | Implementation Mode | Asset References | Notes |
|---|---|---|---|---|---|---|---|---|
| `structural_yes` | encoding question/word | CYES | Case question followed by an uppercase word | CT1975 | Case question condition | exact | assets/stimuli.csv | 10 items |
| `structural_no` | encoding question/word | CNO | Case question followed by a lowercase word | CT1975 | Case question condition | exact | assets/stimuli.csv | 10 items |
| `phonemic_yes` | encoding question/word | RYES | Rhyme question followed by a rhyming word | CT1975 | Rhyme question condition | exact | assets/stimuli.csv | Cue is outside recognition pool |
| `phonemic_no` | encoding question/word | RNO | Rhyme question followed by a nonrhyming word | CT1975 | Rhyme question condition | exact | assets/stimuli.csv | Cue is outside recognition pool |
| `semantic_yes` | encoding question/word | SYES | Coherent sentence frame followed by its completion | CT1975 | Sentence question condition | exact | assets/stimuli.csv | 10 items |
| `semantic_no` | encoding question/word | SNO | Incoherent sentence frame followed by a word | CT1975 | Sentence question condition | exact | assets/stimuli.csv | 10 items |
| `recognition` | recognition | all item IDs | One lowercase five-letter old or new word | CT1975 | 60 old plus 120 distractors | adapted | assets/stimuli.csv | Sequential response replaces checklist |
