# Forensic Deduction and Visual OSINT

A skill for Claude that works out where and when a photo was taken, shows what a photo gives away before you post it, and reads chats or statements for gaps and contradictions.

> **Early version. Check the result yourself.** It can be wrong, including when it sounds sure. Open the Street View link and compare before you rely on an answer. Nothing here is evidence for legal, police or work matters.

One rule runs through all of it: **a clue gives you a guess, only a check gives you an answer.**

## What it does

**Photos of places**
- Reads signs, plates, roads, light and metadata, and numbers each fact
- Searches maps for the rarest clue, then checks the neighbours and the state
- Matches fixed things at ground level before it says "Confirmed"
- Uses the sun to work out the time of day and season

**Your own photos**
- Lists what gives the place away
- Makes a copy to post, with no metadata and chosen areas covered

**Chats, emails and statements**
- Builds a timeline, marks contradictions and lists what can be checked
- Works with English, Hindi and Hinglish
- Does not detect lies. No text tool can

It does not identify people from their faces, and it does not find where a private person lives or is right now.

## Install

**1. The skill**

In the Claude app, upload `forensic-deduction-osint.skill` in the skills settings. For Claude Code, download the file and run this in the same folder:

```bash
mkdir -p ~/.claude/skills && unzip forensic-deduction-osint.skill -d ~/.claude/skills
```

**2. Pillow, for the photo script**

The scripts need Python 3.9 or newer. Only `image_forensics.py` needs anything extra, which is Pillow 9.1 or newer:

```bash
python3 -m pip install pillow
```

For iPhone HEIC photos, also run:

```bash
python3 -m pip install pillow-heif
```

If pip says `externally-managed-environment` (common with Homebrew and Linux), make a separate environment and start Claude Code from the same terminal:

```bash
python3 -m venv ~/.venvs/osint && source ~/.venvs/osint/bin/activate && python3 -m pip install pillow pillow-heif
```

To check that it worked:

```bash
python3 -c "import PIL; print('Pillow', PIL.__version__)"
```

## Use

Share a photo or a chat and ask in plain words:

- "Where was this taken?"
- "What does this photo give away before I post it?"
- "When was this taken?"
- "Read this chat and tell me what doesn't add up."

## The scripts

None of them use the network. They print links and queries for you or Claude to open.

| Script | Commands |
|---|---|
| `image_forensics.py` | `inspect` `tiles` `crop` `signs` `straighten` `compare` `recover` `ela` `clean` |
| `geo_chronolocation.py` | `sun` `when` `bearing` `between` `links` `osm-query` `triangulate` `find-camera` `state-check` `read-link` |
| `statement_analyzer.py` | Counts checkable details, and compares a text with the same person's usual writing |

Add `--help` after a script name, or after a command, to see its options.

## Files

```
forensic-deduction-osint/
  SKILL.md                         # The method
  references/
    visual-osint-field-guide.md    # Region clues for any country
    india-field-guide.md           # Region clues for India
    map-search-playbook.md         # How to search maps and match a scene
    forensic-statement-matrix.md   # How to read chats and statements
  scripts/                         # The three scripts above
forensic-deduction-osint.skill     # The same folder, packed for installing
```

## Known limits

- Shops in small Indian towns are often missing from OpenStreetMap, and Street View does not reach every lane.
- `find-camera` needs the whole, uncropped photo and landmarks you can place on a map.
- `state-check` covers India only. Its phone code list is short.
- In mixed Hindi and English text, "main" and "me" can mean two things. "Main" is judged from the words around it. "Me" always counts as English, so those counts are rough.

## License

[MIT](./LICENSE)
