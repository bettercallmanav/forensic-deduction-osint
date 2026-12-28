# Visual Field Guide

Region clues, for step 2. They choose where to search. They never prove a place.

Contents: Before you start · Strong clues · Medium clues · Weak clues · Sun and shadows · Where to look things up

## Before you start

- **Mirrored?** Front-camera photos can be flipped. Check text and logos before using driving side or shadows. `crop --flip` undoes it.
- **Screenshot?** Status bar language, network name, clock and watermark or account names on the picture are clues too.
- **Cropped or filtered?** Colour filters ruin soil and light clues.
- **Which clues move?** Cars, trucks, clothes, food brands and posters travel. Roads, walls, poles and shop boards stay.

## Strong clues

**Writing.** Read the words if you can. If not, name the script, then the special letters:

| Letters | Points to |
|---|---|
| ł ą ę ż | Poland |
| ř ě ů | Czechia |
| ő ű | Hungary |
| ă ș ț | Romania, Moldova |
| ğ ı ş | Turkey (with ə, Azerbaijan) |
| ã õ | Portugal, Brazil |
| ñ | Spain, Latin America, Philippines |
| ø æ | Denmark, Norway |
| å ä ö | Sweden, Finland |
| đ with stacked marks | Vietnam |
| і ї є | Ukraine |
| ў | Belarus |
| қ ң ұ | Kazakhstan |
| Kana with Kanji | Japan |
| Hangul | Korea |

Traditional Chinese suggests Taiwan, Hong Kong or Macau. Simplified suggests mainland China, Singapore or Malaysia. Shops abroad use home scripts, so check that road signs agree.

**Driving side.** Left: UK, Ireland, South Asia, Japan, Thailand, Malaysia, Singapore, Indonesia, Hong Kong, Australia, New Zealand, and much of East and Southern Africa. Judge by moving traffic or road arrows, not one parked car.

**Contact details on boards.** Landline code, postcode, web ending, tax number. Mobile numbers do not give a place reliably.

**Official signs.** Road numbers, distance signs, police or council names. For a sign with distances to two towns, use `geo_chronolocation.py triangulate`.

## Medium clues

**Plates.** Shape and colour survive blur. Long white with a blue left strip: EU and neighbours. White front and yellow rear: UK. Yellow on both ends: Netherlands, Luxembourg, Israel. White private and yellow commercial: India.

**Poles, bollards, kerbs, road lines.** Good in Europe, but the details are easy to misremember, and guides differ. Look up a picture for the country instead of trusting a description from memory. Yellow centre lines are normal in the Americas and also in Norway and Japan, so they do not decide alone.

**Buildings.** Roof shape, balcony, brick, water tanks, window style. Good for ruling out, weak for choosing.

**Sockets and switches** indoors: A/B North America and Japan, G UK and Gulf and Malaysia, I Australia, New Zealand and China, C/F most of Europe, C/D/M South Asia.

## Weak clues

Plants, soil, sky, clothing, car models, crowd. Useful in clusters of three or more, and mainly to rule places out. The look of people is not a location clue. Do not use it.

## Sun and shadows

- Shadows point away from the sun. Morning sun is in the east, evening sun in the west.
- "Noon sun in the south means northern hemisphere" works only outside the tropics. In Mumbai in June the noon sun is in the **north**. Inside the tropics it swaps with the season.
- Shadow length divided by object height gives the sun's height only if the ground is flat, the object is vertical, and the shadow runs **across** the picture. A shadow coming toward or away from the camera looks far shorter or longer than it is. Use its direction instead.
- Each sun height happens twice a day, and each sun path twice a year. One photo gives a time window and a season, not a date.
- `bearing` turns a pixel position into a compass direction once the camera heading is known. `when` turns that into times.

## Where to look things up

Use live sources for details that change or are easy to get wrong: plonkit.net country guides, geohints.com for bollards, poles and plates, Bellingcat's online toolkit for tools, suncalc.org to double-check the sun.
