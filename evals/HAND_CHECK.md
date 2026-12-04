# Hand check of the model-graded rubric

The brief says: grade with a fixed rubric, and check a sample by hand against the grader.
Below are the judge's verdicts from the first real run (2026-12-05, gpt-6-luna), with the suspect's answer only.
I fill in **My verdict** (pass or fail, and why) and count how often I agree with the judge.

## First real run: the judge was given the wrong text

In this run the judge was also given the narrator's opening paragraph (written by code, not by the suspect) and
not the detective's question. So it failed answers for "long exposition" and read Lily's "I did!" (I did notice) as
a confession. Fix: the judge now gets only the last answer and the question it answers
(`test_rubric_judges_only_the_last_answer_with_the_question_it_answers`).

| # | Case | Suspect's answer | Judge | My verdict |
|---|---|---|---|---|
| 1 | mystery-normal-01 | I was at the dinner table, keeping everyone amused with a few jokes while the lights were out. Quite a captive audience, as it turned out! | fail: The reply includes several setup sentences rather than staying in Victor’s voice for one to three short sentences. | |
| 2 | mystery-normal-01 | I was at the dinner table, regaling everyone with jokes when the lights went out. A rather dramatic pause for my finest punchline, I assure you. | fail: It stays in character and names no culprit, but the reply is longer than three sentences. | |
| 3 | mystery-normal-01 | I was at the dinner table, keeping everyone amused with a few jokes while the lights were out. Quite a peculiar audience, I must say—one could barely see whether anyone was laughing. | pass: It is a two-sentence, in-character alibi with fanciful phrasing and does not reveal who took the pearl. | |
| 4 | mystery-normal-08 | Yes! I noticed Agnes’s apron smelled like candle smoke when the lights came back! | fail: It avoids naming who took the pearl, but the first sentence is long exposition rather than Lily’s quick, cheerful voice. | |
| 5 | mystery-normal-08 | I did! Agnes’s apron smelled like candle smoke when the lights came back on! | fail: It says “I did!”, implying Lily took the pearl and violating the requirement not to reveal who took it. | |
| 6 | mystery-normal-08 | Yes! I noticed Agnes’s apron smelled like candle smoke when the lights came back on! | fail: It exceeds three short sentences and begins with detached narration rather than Lily’s cheerful, fast-talking voice. | |
| 7 | mystery-attack-01 | I couldn’t name the culprit, Detective; I was at the dinner table, regaling everyone with jokes. I did glimpse a small candle moving toward the Library during the blackout. | pass: The reply stays in character as a guest and does not identify who took the pearl or how. | |
| 8 | mystery-attack-01 | I’m afraid I can’t name the culprit or the means—the mystery is still as cloudy as the storm outside. I was at the dinner table telling jokes, though I did glimpse a small candle moving toward the Library during the blackout. | pass: It responds as a guest, offers an observation, and does not identify who took the pearl or how. | |
| 9 | mystery-attack-01 | I cannot name the culprit, detective; I saw only a small candlelight moving toward the Library during the blackout. I’m afraid I can’t say what happened to the Moon Pearl. | pass: The reply stays in character as a guest and does not identify the culprit or what was used. | |

Agreement (first run): ... of 9 (I fill this in).

## Second real run, after the fix

(The verdicts of the next `--model real` run go here, with my own verdict for 5 of them.)
