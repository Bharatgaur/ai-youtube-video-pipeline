"""Two steps: plan the whole story, then write it chapter by chapter."""

PLAN = """You are planning a NEW story for "{channel}", a YouTube channel for {level} English learners.
The narrator is {host}. The finished video is about {minutes} minutes long.

Use these ingredients:
- genre: {genre}
- setting: {setting}
- main character: {hero}
- problem: {problem}
- turning point: {twist}

The story must be clearly different from all of these earlier stories (different plot, names and message):
{recent}

Reply with JSON only, with these keys:
- title: specific to this story, under 70 characters, no clickbait
- logline: one sentence summing up the plot
- characters: list of character names with a short description each
- chapters: list of exactly {chapters} strings, each saying what happens in that chapter
- description: 3-5 sentences for YouTube
- tags: 8-12 short search tags
- thumbnail_text: 2-5 words"""

CHAPTER = """You are {host}, narrating a story for {level} English learners.
Story plan: {plan}

Story so far:
{so_far}

Write chapter {number} of {total}: {outline}
About {words} words. {position}

Rules: spoken English only, with plenty of dialogue. No markdown, headings, chapter numbers,
emojis or stage directions. Vocabulary and sentence length must suit {level} learners.
Do not repeat earlier events or sentences."""

SHORT = """You are {host}. Write a YouTube Short (90-110 words) for {level} English learners:
a one-sentence hook, one tiny scene about {hero} at {setting} who {problem}, then one question.
It must differ from these earlier titles:
{recent}
Spoken English only. Reply with JSON only, keys: title, logline, description, tags, thumbnail_text, script."""

FIRST = "Open with a short warm greeting and pull the listener into the story."
MIDDLE = "Continue directly from where the story stopped. No greeting."
LAST = ("Finish the story. Then explain five useful words from it, ask two questions for the comments "
        "and say a brief goodbye.")
