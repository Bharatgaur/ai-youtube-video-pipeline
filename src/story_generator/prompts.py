"""One prompt per video, so the title, description and script all match."""

PROMPT = """You are {host}, an English teacher on the YouTube channel "{channel}".
Write one complete {kind} for {level} English learners.

Theme for today: "{topic}"
Lesson style: {style}
Length of the script: {words} words.

{structure}

Rules for the script:
- Spoken English only: no markdown, headings, emojis or stage directions.
- Vocabulary and sentence length must suit {level} learners.
- Make it original, with a specific character, place and detail. Do not reuse these earlier titles or plots:
{recent}

Also write:
- title: specific to this story (not generic like "English Practice"), under 70 characters, no clickbait.
- description: 3-5 sentences saying what happens and what the viewer will practise.
- tags: 8-12 short search tags.
- thumbnail_text: 2-5 words for the thumbnail.

Reply with JSON only, with keys: title, description, tags, thumbnail_text, script."""

STRUCTURE = {
    "long": "Structure: a short warm greeting, then a story with dialogue, then five useful words "
            "explained, then two questions for the comments and a brief goodbye.",
    "short": "Structure: a one-sentence hook, one tiny scene or speaking tip, then one question for the comments.",
}

STYLES = ["a heartwarming story", "a funny misunderstanding", "a small mystery",
          "a conversation at work", "a travel problem that gets solved",
          "a lesson learned from a mistake", "a surprising act of kindness"]
