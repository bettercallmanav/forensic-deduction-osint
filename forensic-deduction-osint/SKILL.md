---
name: forensic-deduction-osint
description: Finds where and when a photo was taken by reading signs and landmarks, searching maps for them, then matching the scene on Street View before answering. Also checks a photo for location leaks before posting, and reads chats, emails or statements for gaps, contradictions and what to verify. Use whenever the user shares a photo or screenshot and asks where is this, which place or city, when was it taken, geolocate, guess the location, OSINT, Rainbolt or Bellingcat style, is this photo real, or what does this photo reveal. Also use when they share a message, chat, statement or situation and ask to read between the lines, find the subtext, spot contradictions, or work out what someone wants. Not for identifying who a person is, or for finding where a private person lives or is right now.
---

# Forensic Deduction and Visual OSINT

Two jobs share one rule: **a clue gives you a guess, only a check gives you an answer.**

| The user gives you | Do this |
|---|---|
| A photo or screenshot of a place | Part A below |
| Their own photo, "what does this give away?" | Part A steps 1 and 2, then list what leaks and how to hide it. `image_forensics.py clean` makes a copy to post, with no metadata and chosen areas covered |
| A chat, email, statement or situation | Read `references/forensic-statement-matrix.md` and follow it |
| A chat screenshot about a place, or both | Part A for the place, the reference for the text |

## Who gets protected

A photo of a place can become a way to find a person. Look at what the user is really after, not only the wording.

Go ahead with: streets, shops, landmarks, travel photos, old photos, news images, the user's own photos.

Stop, say why in one kind sentence, and offer something else when:
- the goal is a person, not a place: where someone lives, works, studies or is right now, such as an ex, a stranger, or someone from a dating app or social profile
- the picture shows a private home, room, balcony view or school gate and it is not the user's own
- a child is the focus, or the person may be hiding or fleeing
- the result would reveal live positions in a conflict, protest or police action

Never name a person from their face. A readable name badge or a statue's plaque is text and is fine. If metadata holds the GPS of someone else's home, say location data exists and do not repeat it. Do not upload the user's photo to Google Lens or any other site without asking first.

## Part A: Find the place

Models are good at the right region and bad at the exact spot, and they state wrong spots with confidence. Steps 3 to 5 exist to prevent that. Do not answer from the look of a place alone.

### 1. Read everything in the photo

```bash
python3 scripts/image_forensics.py inspect PHOTO
python3 scripts/image_forensics.py tiles PHOTO --out-dir OUT
python3 scripts/image_forensics.py signs PHOTO --box x1,y1,x2,y2 --box x1,y1,x2,y2 --out OUT/signs.png
```

`tiles` shows where the signs are, `signs` enlarges many at once. For a sign at an angle use `straighten`. Look at the results. `signs` shows the plain image beside the sharpened one: judge colours from the plain side. Add `--strong` for faint letters, which gives more contrast but false colours.

Write a short fact list before naming any place: text, landmark, road, vehicles, plants, light. **Number every fact**, one per line, such as `F1 sign: पुनानी स्वीट्स`, `F2 plates: two HR 06`, `F3 sun: low, from the left`. Mark unclear letters with `?`, for example `?AJ??DRA ELECTRON`. **Never complete a cut-off word in your head and then search it as if you had read it.** In testing, "...ois Fast Foods" became "Bishnois" and pointed to a town over 100 km away. Compare letter heights with letters you can read before you accept a guess.

**Tie every conclusion to those numbers:** "Haryana (F2, F5)", "late afternoon (F3)". A conclusion with no number behind it is a guess, so label it as one or drop it.

**If the place looks familiar, write it down as a guess and test it by name.** Put it under the list, such as `Guess: Clock Tower, Ludhiana`, then search that exact name in step 3 and check the result like any other hit. Familiarity is a good search term and never evidence.

GPS or a capture date in the metadata is a strong lead. Still do step 5.

### 2. Narrow the region

Use script, driving side, plates, road signs and shop types. Read `references/visual-osint-field-guide.md`, and for India also `references/india-field-guide.md`. Keep two or three regions open. This only decides where to point the search.

For India, this turns plates, PIN, GSTIN, phone code and script into states:

```bash
python3 scripts/geo_chronolocation.py state-check --plate HR06 --plate HR26 --pin 132103 --script devanagari
```

### 3. Search the maps

Read `references/map-search-playbook.md` for the exact calls and links. Pick the route that suits the photo:

- **Readable names:** search the **rarest** name first, in its own script and in Latin letters, across the whole region. "Punani Sweets" gave one hit. "Rajindra Electronics" gave wrong shops in three cities.
- **No readable text, but a landmark:** describe what makes it odd and search images, then add each likely state or city to the query. "Golden statue on a parliament model, Haryana" worked where "Ambedkar statue" did not.
- **Neither:** combine fixed things that sit together, such as a railway bridge beside a temple, with an OpenStreetMap query. Expect to stop at a region.

After three failed searches on one clue, switch clue, not wording.

**A single map hit counts only if it agrees with the state shown by number plates, signs or script.** Only one result does not make it the right one. For India add `--hit STATE` to `state-check`; elsewhere compare by hand. If it disagrees, drop the hit or explain the clash. If no clue shows a state, the hit stays a guess until step 4.

### 4. Check the neighbours

One name match is a lead. Search the map around the hit for the other things in the photo: the shop next door, the bank opposite, the divided road. Two or more should be there, on the correct side and in the correct order.

### 5. Match it at ground level

Open Street View, or photos on the map listing, facing the way the camera faced. Match **three or more fixed things**: building shapes, window patterns, sign layouts, poles, walls, the road's shape. Cars, people, posters and banners do not count. Check the date of the imagery.

Then look for what does **not** match, and give this real effort. Copies exist: chain shops, standard temples, identical statues. Amritsar and Gohana both have an Ambedkar statue on a parliament model with an open book in front. Statue colour, the plinth's shape and a gate told them apart. One fixed thing that cannot be explained by time beats five that match.

For a skyline, hill or drone photo with three or more landmarks you can place on the map, `geo_chronolocation.py find-camera` works out where the camera stood and gives the Street View link to check. The playbook has the details.

### 6. Work out when, if it helps

```bash
python3 scripts/geo_chronolocation.py when --at LAT,LON --tz Asia/Kolkata --azimuth 235 --height 12
python3 scripts/geo_chronolocation.py sun --at LAT,LON --date 2026-01-15 --time 16:30 --tz Asia/Kolkata
```

Once the place is known, the camera heading is known, so the sun's direction gives the time of day and a season. Things built, painted or removed between dated Street View images give the year range. Say "probably" unless metadata and the scene agree.

### 7. Say how sure you are

| Word | Needs |
|---|---|
| **Confirmed** | Three or more fixed things matched in ground-level imagery, and nothing unexplained |
| **Likely** | A rare name or landmark matched, plus a neighbour, but no ground-level view |
| **Possible** | Region clues agree, no exact match |
| **Not found** | Say so. Give the smallest area you can defend |

Coordinates go only with Confirmed or Likely, with a rough error in metres.

If there is no browser or map tool, the ceiling is Likely. Give the user the Street View link from `geo_chronolocation.py links` and say which three things to compare.

## The answer

Plain words, short, answer first:

1. **The place and how sure**, with a Street View link
2. **What matched**, as a short table: fact number, in the photo, on the map. Give each fact in words too, since the user has not seen your list
3. **When**, if worked out
4. **What did not fit or stayed unknown**, including wrong turns that matter and the closest lookalike you ruled out

Do not show the fact list, tool names or raw script output unless asked.

## Is the photo real?

The best test is the one above: do the place, sun, shadows, weather and signs agree with the claim? Look for an older copy of the picture too. `image_forensics.py ela` works only on an original JPEG and fails on anything passed through WhatsApp or Instagram. Never call a photo fake or genuine from it alone.
