# Interview practice

## Four kinds

| Kind | Questions | Review |
| --- | --- | --- |
| Technical | From the skills of your role or one job, 54 questions and 5 system design problems | Ideas covered, reasoning, clarity, examples |
| Coding | 14 Python problems with tests | Tests passed, efficiency, explanation |
| Project | About a project on your profile | Decisions, difficulties, results |
| HR and behavioural | 9 questions | Situation, task, action, result |

Questions depend on role, job, company, stage, difficulty and earlier results. Skills that went badly before come up more often. A weak answer gets a follow-up about the most important missing idea.

Company sessions use the technologies in that company's current listings and, where it exists, its officially published hiring process. The questions are our own and are never presented as questions from the employer.

## Review

The rubric lists the ideas a strong answer covers. The same answer always gets the same score. The report shows what worked, what was missing, and an example of a strong answer.

On 8 questions with a weak, a medium and a strong answer each, the rubric put all 24 pairs in the right order. Ten weak answers in disguise, such as lists of keywords, denials of the right idea and talk about something else, all scored below a fair answer. That shows that the order is sensible on these examples, not that the numbers are exact.

Ideas are matched as whole words, and an answer also has to use words that belong to its question. Three more measurements watch this:

| Measurement | Result |
| --- | --- |
| Good answers in other words, used to improve the rules | 16 of 16 reach 60 points |
| Good answers in other words, never used to change the rules | 9 of 12 reach 60 points |
| A good answer given to a different question, 3,422 pairs | 98.3% stay below 50 points |

The second row is the honest one: about one good answer in four is still scored too low when it avoids the usual words.

37 common misconceptions have a rule of their own, and the report corrects them.

It cannot judge tone, or notice a wrong statement it has no rule for. The report says so.

## Running code safely

Practice code runs in the visitor's own browser, in a separate worker with Python compiled to WebAssembly. The page ends the worker after eight seconds. Network functions are removed before any code runs, and the server only receives the text and the number of passed tests.

Because the browser reports that number, it is right for practice and must not be used for certificates or hiring.

## Voice

Both directions use what the browser offers, so no speech service or key is needed.

- **Read aloud** speaks the question. The choice is remembered for the next questions.
- **Speak your answer** turns speech into text. Each sentence appears in the answer field, where it can be corrected before sending. Pauses are fine, it keeps listening until you stop.

The server receives only the text. Some browsers, Chrome among them, send the sound to their maker's service to recognise it, and the page says so next to the button. Where a browser cannot recognise speech, the button is not shown.

Speech has no punctuation and says costs in words. The review therefore reads "o of n squared" as O(n²), and a test makes sure that a spoken answer is worth as much as the written one. Tone, speed and pronunciation are not judged.

## Sessions

Answers are saved one by one, and an answer in progress is kept in the tab, so a refresh loses nothing. An open session can be continued for a day. Interviews can be deleted.
