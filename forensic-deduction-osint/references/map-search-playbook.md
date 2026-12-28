# Map Search Playbook

How to run steps 3 to 5 with whatever tools are present. Use the first row that is available, then confirm at ground level.

## Which tool

| Tool in this session | Good for | Watch out |
|---|---|---|
| A place search tool (for example `places_search`) | Shop and landmark names. Works on phones, no browser | Returns no photos. Common names return the famous one, not yours |
| A browser (built-in, Chrome or cloud) | Google Maps, Street View, image search | The only way to reach Confirmed |
| Web search | News about a landmark, business directories, village names | Weak for small shops. In testing it missed a shop that map search found at once |
| None | Give the user ready links | Ceiling is Likely |

## Links

`python3 scripts/geo_chronolocation.py links --at LAT,LON --query "NAME" --zoom 8` prints all of these.

- **Name search:** `https://www.google.com/maps/search/NAME/@LAT,LON,8z?hl=en`. The centre and zoom decide what is found: 8 for a state, 12 for a city, 18 for a street.
- **Street View:** `https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=LAT,LON&heading=225&pitch=5&fov=80`
- **Satellite:** `https://www.google.com/maps/@LAT,LON,150m/data=!3m1!1e3`
- **Image search:** `https://www.google.com/search?udm=2&hl=en&q=WORDS`

Reading the result:
- The address changes to `/maps/place/...`: Google found exactly one match. Strong lead. The coordinates are after `!3d` and `!4d`.
- A list: open the ones whose category and road fit.
- Closed shops stay listed as "Permanently closed". They still count.
- Pages load slowly. Wait 4 to 7 seconds, then read the page text or take a screenshot.

## Searching a name

1. Rank the names by rarity. Family names, odd spellings and local words are rare. "Electronics", "Medical Store", "New" and "Shree" are not.
2. Search the script on the sign and a Latin spelling. Try spelling variants: Rajindra, Rajendra, Rajinder.
3. For a half-read name, search the readable part with the shop type and compare hits with your `?` pattern letter by letter.
4. Read small print on boards: PIN code, landline code, GSTIN, village name, "near ..." lines. These often beat the shop name.
5. Once there is a hit, centre on it at zoom 18 and search the category of each neighbour ("electronics", "fruit shop"). This is also how a blurry sign gets read: the list tells you what it says.

## Searching a landmark

1. Write what is unusual, not the category: material, colour, base, what it stands on, gate, number of roads meeting.
2. Image search it plain, then once per likely state or city. Local pages and reels tag the town.
3. Try the local language and the local word for junction: chowk, chauraha, circle, tiraha.
4. Open the best hits and compare fixed parts. Expect copies. Ask what in your photo would be missing at each candidate.

## Moving around in Street View

- `heading` is a compass direction. In left-driving countries, if the camera is on the left side of a divided road, it looks along that side's traffic.
- Step the viewpoint by about 0.0002 degrees (20 m) until building overlaps match the photo.
- Match the order of things from left to right first, then sizes, then details.
- Save a screenshot and run `image_forensics.py compare PHOTO CANDIDATE --out OUT/compare.png` to see them side by side.
- Note the capture month. A missing billboard or a new building is normal. A different window count is not.

No Street View at that spot: try the photos on the place listing, Mapillary, Apple Look Around, Yandex (Russia and neighbours), Baidu (China), Naver or Kakao (Korea), local reels and videos. For aerial or drone photos, satellite view shows the road layout.

## OpenStreetMap queries

`python3 scripts/geo_chronolocation.py osm-query --near railway --near mosque --radius 150 --area "Meerut"` prints a query and a link that runs it. Use `--name` for part of a name, `--around LAT,LON --km 10` instead of `--area`.

Strong in Europe. Very thin for shops and services in Indian towns: in December 2026 all of Panipat had five banks and petrol pumps mapped in total. So in India use Google Maps first, and never treat an empty result as evidence. Best for fixed things: rail lines, bridges, water towers, canals. If the page shows a timeout, use a smaller area.

## Reverse image search

Often the fastest route for famous places and stolen photos. It means giving the user's photo to another company, so ask first. If they agree, or do it themselves: Google Lens for places and shops, Yandex for buildings, TinEye for the oldest copy.

## Two worked examples

**Street with shops, Panipat.** Readable: "पुनानी स्वीट्स". Half-readable: "?A FRUIT SHOP", "?AJ??DRA ELECTRON". Map search for the first gave one hit on Barsat Road. "Electronics" at zoom 18 listed Rajindra Electronics 44 m away, across the divider. Street View showed both, Wadhwa Fruit Shop, the glass building and the same window frame. Confirmed. Sun to the southwest and low, so about 4 to 5 pm in winter.

**Statue from a drone, Gohana.** No readable text. Odd parts: gold statue, old round Parliament as the base, yellow gate, triangular island. First hit was Amritsar: same base and open book, but a dark statue, round plaza and no gate. Ruled out. Image search with "Haryana" added showed the same gate and wall, tagged Gohana. Street View and the three-road junction from above agreed. Confirmed.
