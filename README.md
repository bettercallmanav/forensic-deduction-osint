# Forensic Deduction and Visual OSINT

An AI agent skill that works out where and when a photo was taken, shows what a photo gives away before you post it, and reads chats or statements for gaps and contradictions.

**Works with ChatGPT, Gemini, Claude** and other AI agents that read `SKILL.md` skills, an [open format](https://agentskills.io).

> **Early version. Check the result yourself.** It can be wrong, including when it sounds sure. Open the Street View link and compare before you rely on an answer. Nothing here is evidence for legal, police or work matters.

One rule runs through all of it: **a clue gives you a guess, only a check gives you an answer.**

## See it work

<p align="center">
  <a href="https://github.com/user-attachments/assets/fc0899d6-ec5d-4be0-9a35-95f603c34d26"><img src="media/just-1-frame.jpg" width="300" alt="Just 1 frame. AI found the place. Click to watch the video."></a>
</p>

I paused a stranger's vlog at 0:02 and gave that one frame to an AI. No GPS, no caption, no title. It named the junction.

<details>
<summary><b>Watch the video</b> (45 seconds, with sound)</summary>

https://github.com/user-attachments/assets/fc0899d6-ec5d-4be0-9a35-95f603c34d26

</details>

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

Download [`forensic-deduction-osint.skill`](https://github.com/bettercallmanav/forensic-deduction-osint/raw/main/forensic-deduction-osint.skill). It is an ordinary ZIP file, so if an app asks for a `.zip`, rename it.

In an app:

| App | How to add it |
|---|---|
| **ChatGPT** | Plugins → Skills → Add → Upload from your computer. Needs a Business, Enterprise, Healthcare or Edu plan, and your workspace must allow uploads |
| **Gemini** | On a computer: Customize → Skills → Create → Upload. Unzip the file first and choose the `forensic-deduction-osint` folder |
| **Claude** | Customize → Skills → + → Create skill → Upload a skill, or Plugins → Add if you see that instead. Code execution must be on |

In a coding agent, run one of these in the folder you downloaded to.

OpenAI Codex, Gemini CLI and Google Antigravity share one folder:

```bash
mkdir -p ~/.agents/skills && unzip forensic-deduction-osint.skill -d ~/.agents/skills
```

Claude Code has its own:

```bash
mkdir -p ~/.claude/skills && unzip forensic-deduction-osint.skill -d ~/.claude/skills
```

Using something else? Put the `forensic-deduction-osint` folder wherever your agent keeps its skills.

**2. Pillow, for the photo script**

This step is for coding agents on your own computer. In the ChatGPT, Gemini and Claude apps there is nothing to install.

The scripts need Python 3.9 or newer. Only `image_forensics.py` needs anything extra, which is Pillow 9.1 or newer:

```bash
python3 -m pip install pillow
```

For iPhone HEIC photos, also run:

```bash
python3 -m pip install pillow-heif
```

If pip says `externally-managed-environment` (common with Homebrew and Linux), make a separate environment and start your agent from the same terminal:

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

Most agents pick the skill up by themselves. To call it by name, type `@` in ChatGPT or `$` in Codex, then choose `forensic-deduction-osint`.

## The scripts

None of them use the network. They print links and queries for you or your agent to open.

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
media/                             # The thumbnail above
```

## Known limits

- How far it gets depends on the agent. It needs to see images. Without a browser or map tool it stops at "Likely" and gives you the link to check.
- It has been used mostly in Claude so far, so other agents have had less testing. If something breaks in yours, please open an issue.
- Shops in small Indian towns are often missing from OpenStreetMap, and Street View does not reach every lane.
- `find-camera` needs the whole, uncropped photo and landmarks you can place on a map.
- `state-check` covers India only. Its phone code list is short.
- In mixed Hindi and English text, "main" and "me" can mean two things. "Main" is judged from the words around it. "Me" always counts as English, so those counts are rough.

## License

[MIT](./LICENSE), except the video and its thumbnail.

The street frame in the video and thumbnail is from a vlog by Joshi Epics (YouTube). It is not covered by this repository's licence.
