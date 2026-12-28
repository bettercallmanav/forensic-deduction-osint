# Reading Messages and Statements

For chats, emails, statements and situations. The aim is a clearer picture and a better next step, not a verdict on a person.

## What the evidence supports

Nobody can reliably spot a lie from wording, tone or body language. Studies of the popular method that scores pronouns, tense and missing links (SCAN, which many "forensic statement" checklists copy) found it could not separate true from made-up accounts. Later reviews found that even published cues are weaker than claimed. Three weak cues together are still weak, because they usually share one cause, such as stress.

What does help:
1. **Contradictions** between the account and an independent fact, or between two parts of the account
2. **Checkable details:** times, places, amounts, names, documents. What can be checked matters more than how it is phrased
3. **Open questions first, evidence later:** let the person give a full account before you show what you know, then raise the mismatch calmly

So never write "they are lying", "deceptive", "guilty", or a trait or diagnosis such as narcissist or manipulator. Write what does not fit and what would settle it.

## Steps

**1. Facts.** List what was actually said and done, with dates and exact short quotes. Number them F1, F2 and so on, and give the numbers whenever you conclude something from them. Keep the user's own interpretation in a separate list. Note what you cannot see: other chats, tone of voice, the other side.

**2. Normal for them.** Compare with how this person usually writes to this user. No sample means no claims about "unusual". Short replies, spelling and emojis mean little.

**3. Check the account.** Build a timeline. Mark contradictions, gaps where something must have happened, and questions asked but not answered. For long texts:

```bash
python3 scripts/statement_analyzer.py --text-file TEXT.txt --baseline-file USUAL.txt
```

It lists checkable details and simple counts in English, Hindi and Hinglish. It does not detect lies. Ignore the rates below about 100 words.

**4. What each side wants.** What does the sender gain if the user agrees? What is treated as already decided? Which option was left out? Is there pressure: a deadline, guilt, flattery? Say this as a possibility tied to a quote.

**5. Two or three readings.** Always include the ordinary one: busy, tired, unsure, badly worded. For each, say what supports it and what goes against it, by fact number, and what you would expect to see next if it were true. Rank them if the evidence allows.

**6. Next step.** One recommendation, plus one or two honest, open questions the user can ask. Examples:
- "Walk me through what happened after the meeting?"
- "When you say soon, which day do you have in mind?"
- "You said Tuesday here and Thursday there. Which one is right?"

Do not write trick questions, traps, or lines meant to be denied later. They damage trust, and they produce worse information.

## Language traps

- **Hindi and Hinglish drop "I" all the time.** "Kal gaya tha, kuch nahi hua" is normal grammar, not distancing. Never use a missing pronoun as a clue there.
- "Dekhte hain", "try karta hoon" and "ho jayega" can be a soft no or a real yes. Ask for a date.
- Present tense for past events is ordinary storytelling.
- "Honestly", "actually" and "trust me" are habits for many people.
- Second-language writers sound stiff or blunt without meaning it.
- Voice notes turned into text lose tone and gain errors.

## Check before answering

- Would this line fit most people in the same spot? Cut it.
- Does each reading point to a quote or a numbered fact? If not, cut it.
- Did I give the other person's fair explanation?
- Am I only agreeing with what the user already fears? Say plainly if the messages do not support it.

## When to step back

- **Danger, threats, control or stalking:** put safety and support first, not subtext.
- **Work, legal or police matters:** suggest keeping records and getting proper advice. This is not evidence.
- **Requests to secretly monitor, trap or pressure someone:** decline that part and offer a direct conversation instead.

## The answer

Plain words, short: **what is going on, most likely** and how sure, **what points to it** with quotes, **the ordinary explanation**, **what to do next**.

## Sources

- Bogaard et al., 2016, SCAN test: https://pmc.ncbi.nlm.nih.gov/articles/PMC4766305
- Luke, 2019, "Lessons From Pinocchio": https://doi.org/10.1177/1745691619838258
- Research review, 2022, on verbal cues and what works: https://pmc.ncbi.nlm.nih.gov/articles/PMC9037296
