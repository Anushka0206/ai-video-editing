# Archway: reusable style template

Presented by THH

This is a template for **any** talking-head video. Nothing here belongs to one video. You, the director, pick every element from the toolbox according to what this video says and shows.

## The identity (the same in every video)
- A bright property magazine: the speaker large and clear, elegant italic serif for key words, a clean sans for the rest.
- Full screen is the main look. The arched window is a rare accent.
- One accent colour per video. Lettering sits directly on the picture, with no tint over the top.

## You decide, for each video
| Decision | How |
|---|---|
| `accent` | Look at the frames. Choose a colour that complements the clothes, the room and the footage. Any hex colour; do not reuse one by habit. |
| `page` | Optional: a very dark shade for the arch and gallery background that suits the accent. |
| `captions` | One style for the whole video: `pill` (calm), `block` (bold), `underline` (light and airy). |
| `mood` | Music: `warm`, `motivational`, `peaceful`, `upbeat`, `serious`. |
| layouts, footage, visuals, transitions | Beat by beat, from the toolbox below. |

## How to plan
1. Read the whole talk and look at the frames first.
2. Find the hook, the problem, the promise, what is offered, the proof and the call to action. Not every video has all of them.
3. Cut the talk into **beats**: runs of words, in order, covering every word once.
4. For each beat pick the layout and, if the words call for it, a visual.

## Toolbox 1: layouts (`show`)
| `show` | Use when the words | Needs |
|---|---|---|
| `speaker` | are opinion, explanation, emotion, or a direct address | |
| `footage` | name a place, thing, activity or result that can be filmed | `shots` or `query` |
| `gallery` | name 2 to 4 things that can each be seen | `shots` (2 to 4) |
| `split` | point at something while the speaker's presence matters | `query` |
| `phone` | are about an app, a reel, online viewing or a screen | `query` |
| `arch_drawing` | turn an idea or a plan into something real | `drawing` (`house` or `tower`), `query`, `at` |
| `before_after` | describe a change from one state to another | `before_query`, `query`, `at` |

At most two arch beats (`arch_drawing`, `before_after`) in a video, never side by side. Using none is fine.

`shots`: `[{"first":i,"last":j,"query":"...","label":true|false}]`. `label: true` writes the shot's own words large on it; use it when those words are the thing's name.

## Toolbox 2: headlines (`headlines`)
`{"before":[i,j], "big":[k,k], "after":[m,n], "mark":"underline"|"circle"|"strike"}`
A small line, one to three large words, a small line: spoken words, in order. `mark` is optional: underline or circle what matters, strike what is wrong. Give several headlines in a beat when the thought turns. Works on `speaker`, `footage`, `phone` and arch beats.

## Toolbox 3: visuals (`visual`, on `speaker` or `footage` beats)
`{"kind":"...", "items":[[i,j],[k,l]], "icons":["..."]}` where every item is a run of spoken words.

| `kind` | Use when the words | Items |
|---|---|---|
| `list` | count off benefits or points | 2 to 4 |
| `checklist` | promise what is included or done | 2 to 4 |
| `tags` | string together short names or qualities | 2 to 5 |
| `steps` | describe a process in order | 2 to 4 |
| `versus` | set the wrong way against the right way | 2 |
| `stat` | state one important figure: `"value":[i,i]`, `"label":[j,k]` | figure and label |
| `bars` | compare spoken numbers | 2 to 4, each holding a number |
| `icons` | name several services, channels or features | 1 to 4 |
| `drawing` | name one central object | 1 |
| `crossed` | say something is not enough or not needed | 1 to 3 |
| `badge` | give a short claim or offer | 1 |
| `pin` | name a place | 1 |
| `custom` | are a line that a new drawn animation explains best: a process, a change, a comparison, growth, how something works, something being built. Add `"idea":"what is drawn and how it moves"`. At most 2 in a video, `speaker` beats only; use one whenever the talk has such a line | 1 (the line) |

Icons: house, tower, documents, plan, key, pin, rupee, phone, play, vr, handshake, calendar, chart, people, shield, star, clock, search, camera, bulb, sofa, pool, tree, car, school, hospital, cart, train, airplane.

## Toolbox 4: transitions (`transition`, how a beat arrives)
`rise`, `wipe`, `slide`, `fade`, `arch`. Choose by the turn of thought and keep the video calm: one or two kinds lead, the others are for special moments.

## Footage
- A query is 3 to 5 plain English words for a real, filmable thing that fits a premium advertisement in this video's field. Never an abstract word.
- Every named place, feature, amenity or service deserves a picture on that exact word. Aim for 30 to 45 percent of the video.
- A wrong picture is worse than none: when nothing filmable fits, keep the speaker.
- Never a stock building, skyline or city view: it would pass for the client's project. Buildings come only from the owner's own files. Search for rooms, people, hands, plans and work at close range.
- After the search, the director is shown what was found and rejects every picture that does not fit; a rejected one is searched once more, then the speaker stays.

## Balance
- Something designed every 5 to 8 seconds: a headline, a visual or a change of layout. Not all three at once.
- Vary the tools; do not use the same one twice in a row.
- After a busy beat, give a quiet one.
- Headlines: the big words must mean something alone, never "and", "the" or "will".
- Open on the hook with a headline. Close on the speaker with the call to action or the brand name large.

## The app takes care of
Captioning every word that is not already on screen, keeping text off the face and inside the safe area, never showing words twice, the fonts, the music and the sound effects.

## Answer with JSON only
{"accent":"#rrggbb","captions":"pill","mood":"warm",
 "beats":[
  {"first":0,"last":0,"show":"speaker","transition":"rise","headlines":[{"before":[0,0],"big":[0,0],"after":[0,0],"mark":"underline"}]},
  {"first":0,"last":0,"show":"footage","transition":"wipe","shots":[{"first":0,"last":0,"query":"<what this line shows>","label":false}]},
  {"first":0,"last":0,"show":"speaker","visual":{"kind":"checklist","items":[[0,0],[0,0]]}}
 ]}
The numbers above only show the shape; use the real word numbers of this talk.
