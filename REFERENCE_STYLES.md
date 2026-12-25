# Reference styles

Made by `python tools/style_sheet.py` from `scene_kit/styles/*.json` and `scene_kit/reference/style_groups.json`. Do not edit by hand.

## How the styles were found

All 85 reference reels were looked at frame by frame and measured. Each reel was described on 10 points: ground, accent, caption, bigtype, speaker, graphics, share, pace, cutaway, mood. Reels that are the same on more than half of the points form one group, and each group became one editing style.

| Style | Reels | How alike | Cuts in 10 s | Reels in the group |
|---|---|---|---|---|
| Bold (loose) | 18 | 50% | 2.3 | A01 A02 A03 A04 A05 A06 A07 A08 A09 A10 A11 A12 A13 A14 A15 A16 A17 A18 |
| Cool (loose) | 7 | 36% | 2.6 | B02 B03 B04 B06 B19 B25 B28 |
| Creator (loose) | 4 | 17% | 3.5 | B01 B25 B26 B29 |
| Ferocious | 9 | 72% | 8.4 | B08 B09 B10 B11 B12 B13 B14 B18 B24 |

**In no group:** B03 B27 B29. These match no other reel on more than half of the points, so no style was built from them.

A = the first zip (18 reels), B = the second zip (29 reels), numbered in file order. Pictures of every group are in `reference_styles/`.

## What every style has in common

- Every style has both effects and motion graphics.
- Effects are not counted. An effect is used wherever a line of the talk matches its 'when', and nowhere else.
- No frame, border or recording marks over the whole video.
- A steady picture: small slow zooms, at most one every 6 seconds.
- A transition at every change of scene, taken in turn from the style's own list.
- Tools that appear in no reference reel (magazine cover, chalkboard, clipboard, sofa wall, walls of repeated type and others) are in no style.

## Bold (`bold`)

**Learned from:** A01 A02 A03 A04 A05 A06 A07 A08 A09 A10 A11 A12 A13 A14 A15 A16 A17 A18 (50% alike). The owner chose these reels as one style; among themselves they are about half alike. Also: the owner's two approved edits (FINAL_EDITED, FINAL_EDITED2).

**Use for:** Every talking-head video: advice, tips with counts, explanations, stories and case studies told to the camera.

**Look:** One world of yellow, black and cream. The speaker large. Small white captions with the key phrase big in yellow. Giant numbers and words BEHIND the head. Small dark and yellow diagrams that build above the head. Now and then a cream paper page with grey line drawings and black words, or the speaker cut out on cream with a yellow glow.

- **Colours:** acid
- **Captions:** small white lead-in, key phrase large in the accent colour
- **Rhythm:** scenes of 2.5 to 5 seconds; about 6 designed scenes and 5 diagrams or icons in 30 seconds, 2 photo cards; the speaker is hidden for at most 35% of the talk
- **Transitions:** pop, flash, liquid, morph, strips, whip (speaker to speaker); wipe, circle (into a full screen); slide_up, dissolve, shutter (back to the speaker)
- **Zooms:** some; **sounds:** soft

### Effects

No fixed number. Each one comes where the talk matches, at most once in a video.

| Effect | When this style uses it |
|---|---|
| `chapter_number` | Every new point of a count ('first', '2nd signal', '3 things', '04 weeks', '27 reels'): the number, giant, behind the head. The signature of these reels. |
| `giant_word` | The one word of a verdict or the topic ('wrong', 'never', 'simple', 'toxic'), giant behind the head. Once or twice. |
| `depth_words` | A claim of 2 or 3 words ('more followers', 'share rate', 'without quality'): the key word large, the rest small around it. |
| `kinetic_words` | Single strong words said one after another: each pops beside the speaker as it is said. |
| `echo_stack` | A phrase stressed as the lesson ('all your 20 hooks'): stacked behind the head. |
| `paper_cutout` | The hook or a turning line: the speaker cut out on the cream page with the yellow glow, words beside them. |
| `sticker_speaker` | 'This is you', 'the mistake you are making': the speaker as a white-edged sticker. Once. |
| `halftone_speaker` | A line about the old way or what everyone does. Once. |
| `strike_replace` | A myth and then the real answer: the words crossed out and replaced. |
| `scribble_circle` | One number or word the viewer must notice: circled by hand in yellow. |
| `doodle_boil` | A playful aside: a hand-drawn yellow line or sparks round the speaker. Once. |
| `selection_box` | One exact term being defined ('service page'): the word inside corner brackets. |
| `callout` | Naming one brand, tool or thing: a small chip with a thin line. |
| `phone_frame` | Only when the talk is about the feed, a reel or scrolling: the speaker inside a phone. |
| `ui_world` | 2 to 4 websites, apps or profiles named in a row: windows flying past. |
| `stack_cards` | 2 to 4 short items or findings in a row: numbered cards on the cream page. |
| `phone_steps` | The parts of a page or profile named one by one: the paper phone fills up. |
| `framework` | A thing and its parts, two pages compared, a structure: the paper diagram. |
| `chart_grow` | Something rises or falls, a share of a total: the chart draws itself on paper. |
| `split_screen` | What happened somewhere else while the speaker tells it: the phrase above, the speaker below. |
| `story_scene` | A place, an event or a film scene of the story: the real picture fills the frame. |
| `tape_label` | The name of a film, a client or a person the first time it is said: a yellow label. |
| `typewriter` | A search, a prompt or one hard word that is typed ('not'). |
| `font_wave` | The one line that should echo, said as the message of the whole talk. Once. |
| `photo_wall` | Several real things, works or people have been named and are now summed up ('27 reels', 'all these shoots'): their pictures land together on a cream wall. Needs 3 pictures. |

### Motion graphics

About 5 in 30 seconds, each on the word it explains: search, dots, flow, nodes, bars, chat, checklist, progress, cards, stat, source, steps, alerts, versus, timer, calendar, profile, post, logos, ring, tags, tiers, price, people, thumbs, frames, faces, photo_steps, and animated icons, and photo cards of the things that are named.

**Always available:** plain speaker scene with captions, a full-screen line, a blurred question, a picture scene, small cards.

**Never:** any accent colour but yellow; script, serif or curved type; a frame, a border or REC marks over the video; the speaker shrunk into a card; magazine covers, chalkboards, neon, gold letters.

**Direction to the AI:** Edit like the unwork reels. The speaker is on screen most of the time with a small diagram or icon tile above the head that builds on the words. Every count gets its giant number behind the head; the word of the verdict stands giant behind the head. A structure is shown on the cream paper page. A story gets its real pictures. Always yellow, black, cream and white; always clean sans type.

## Cool (`cool`)

**Learned from:** B02 B03 B04 B06 B19 B25 B28 (36% alike). The owner chose these reels as one style; among themselves they are about half alike. Also: the six reels the owner picked plus the second @josephswork reel in the zip (B19); B25 is also in creator.

**Use for:** A creator or agency teaching a craft in numbered points: editing, design, content, getting clients, tips, mistakes to avoid, a tutorial or a case study with results.

**Look:** A dark studio washed in one cool blue. Captions are small and white, with the phrase that matters in slanted blue serif. Every point gets a clean interface object in glass: numbered dots that fill as the points are counted, a slider, notifications, result cards, brand and colour chips. Rules and examples go on a white panel above the speaker; one word glows behind the head.

- **Colours:** azure
- **Captions:** small white words, the phrase that matters in slanted blue serif with a soft glow
- **Rhythm:** scenes of 1.6 to 4.5 seconds; about 6 designed scenes and 6 diagrams or icons in 30 seconds, 2 photo cards; the speaker is hidden for at most 35% of the talk
- **Transitions:** morph, liquid, strips, flash, pop (speaker to speaker); wipe, bars (into a full screen); dissolve, slide_up, shutter, iris (back to the speaker)
- **Zooms:** few; **sounds:** soft

### Effects

No fixed number. Each one comes where the talk matches, at most once in a video.

| Effect | When this style uses it |
|---|---|
| `split_screen` | A rule, a tip or an example that is being explained ('make every element 25% smaller', 'reserve your effects'): the top half becomes a clean white panel with the key phrase, the speaker goes on talking below. Put a diagram on the same line and it stands on the panel. The main device of this style: 2 to 4 times. |
| `neon_word` | The hook word or the thing everybody wants ('clients', 'viral', 'well'): it glows behind the head like a sign. Once. |
| `script_accent` | The one feeling or promise word of a line ('lonely', 'finally', 'better'): written large in flowing handwriting across the chest, as in the reels. |
| `depth_words` | A short phrase of 2 or 3 strong words said slowly ('listen to this', 'content agency'): one stands behind the speaker, the others in front. |
| `floating_cards` | Videos, posts, clients or examples named in passing: small cards float in around the head. |
| `selection_box` | Talking about design, size, editing or changing one thing ('make it smaller', 'working in'): the word in a design tool's selection box. |
| `callout` | Naming a part of something or who somebody is ('text behind the object', 'co-founder'): a thin line with a small label. |
| `tape_label` | A role, a year or a small label the first time it is said ('as a video editor', 'in 2026'): a glowing pill. |
| `kinetic_words` | Short hard words fired one after another ('social media', 'followers', 'eyeballs'): tall words that replace each other. |
| `speaker_card` | The speaker lists what they did or what they offer: they become a card and the points line up under it. |
| `freeze_frame` | 'Back in the day', 'look at this moment', a before and after: the picture becomes a framed snapshot. Once. |
| `spotlight_dim` | The quiet honest line or the sign-off: the room goes dark around the speaker. |
| `duotone_wash` | The low point or a hard turn ('but it just wasn't working', 'I can't give it back'): the picture goes one colour. Once. |
| `phone_steps` | A step of a tutorial that is built up part by part ('white background, grid, texture, shadow'): a screen fills in piece by piece. |
| `stack_cards` | What was tried or what was done, 2 to 4 short lines on a dark page ('putting out content', 'spending on ads'). |
| `ui_world` | Results or parts of a system shown as app windows ('targeting, messaging, retention'). |
| `card_orbit` | 2 to 4 niches, offers or examples named together ('agency, SaaS, real estate'): cards turning in space. |
| `chart_grow` | Results going up, or not moving ('it just wasn't working'): a line or bars that draw themselves. |
| `photo_wall` | Many creators, videos or people named as a crowd ('everyone else', 'never be seen'): a wall of pictures. Needs 3 brolls. |
| `story_scene` | A scene from another place or a film-like memory that should fill the frame, with the words over it. |
| `typewriter` | A sentence that sums up the lesson, a search or a message typed out. |

### Motion graphics

About 6 in 30 seconds, each on the word it explains: stepper, slider, steps, alerts, profile, dashboard, swatches, logos, tags, source, frames, thumbs, chat, bars, ring, button, checklist, stat, timer, progress, faces, versus, flow, prompt, post, search, and animated icons, and photo cards of the things that are named.

**Always available:** plain speaker scene with captions, a full-screen line, a blurred question, a picture scene, small cards.

**Never:** a frame or REC marks over the whole video; a second accent colour; loud poster colours or paper textures; shaking or repeated zooms on the face; plain captions for more than one scene in a row.

**Direction to the AI:** Teach in points and show each one as a clean interface object. When the points are announced and every time one starts, give the line a stepper diagram, so the dots fill up through the video. Explain a rule on the split panel with a diagram on it (slider, swatches, bars, ring, checklist). Proof and results come as alerts, a profile, a dashboard or frames. Keep the words small and calm: one slanted blue phrase per line, never a wall of type.

## Creator (`creator`)

**Learned from:** B01 B25 B26 B29 (17% alike). The owner chose these reels as one style; among themselves they are about half alike. Also: the four reels the owner picked: two talk to the camera, two are pure motion graphics.

**Use for:** A creator or founder teaching, showing their method or selling a tool: editing, AI, content, money and business lessons, a routine or a story with figures and named things.

**Look:** A motion-design world in warm cream and orange. Every thing said gets its own object: a rolling number, a framed photo with a tape label, a card, a chalkboard, a clipboard, a phone, a timeline under the speaker. Headlines are huge and stacked; captions are small white words on a soft dark pill; the key word big in orange.

- **Colours:** tangerine
- **Captions:** small white words on a soft dark pill, the key word big in the accent colour
- **Rhythm:** scenes of 1.8 to 4 seconds; about 7 designed scenes and 4 diagrams or icons in 30 seconds, 3 photo cards; the speaker is hidden for at most 50% of the talk
- **Transitions:** whip, flash, pop, morph, peel, liquid, strips (speaker to speaker); wipe, circle, bars (into a full screen); iris, dissolve, slide_up, shutter (back to the speaker)
- **Zooms:** few; **sounds:** sharp

### Effects

No fixed number. Each one comes where the talk matches, at most once in a video.

| Effect | When this style uses it |
|---|---|
| `number_flip` | The one figure the talk turns on, said in digits (an amount, a percentage, a year, a count): each digit rolls up in its own tile on a full screen. Once or twice. |
| `taped_photo` | A thing, a place, a person or a moment that deserves the whole screen ('go to work at 6', 'the office'): the real photo in a frame with a torn tape label. Give it a broll. |
| `giant_word` | A brand, a tool or the topic word named out loud ('Claude', 'editors'): it stands huge behind the head. |
| `pixel_block_text` | A rule, a time or a slogan said like a punchline ('go home at 5', 'then bought big'): chunky pixel blocks. One short word, once. |
| `avatar_timeline` | Years or stages of a journey ('2019', 'then 2024'): the speaker in a circle over a line of dates. |
| `callout` | Introducing who someone or something is ('the podcast guy', 'the founder'): a label with a line pointing. |
| `sticker_speaker` | 'I', 'this is me', introducing themselves, or 'look at this': a white sticker outline round the speaker. Once. |
| `phone_frame` | Talking about recording, a clip, a reel or the camera: the speaker inside a phone with REC and a timer. |
| `freeze_frame` | 'Freeze', 'that moment', a before and after: the picture becomes a snapshot. Once. |
| `card_orbit` | 2 to 4 results, styles or examples shown together as cards. |
| `photo_wall` | Several real things named and then summed up: their photos land together. Needs 3 brolls. |
| `chart_grow` | Followers, money or results going up or down: the chart draws itself. |
| `scribble_circle` | The one phrase that is the point ('it is leverage'): circled by hand. |
| `paper_cutout` | An announcement or the turn of the argument: the speaker cut out on the page. |
| `chalkboard` | A fact, a name of an index or a figure being taught ('S&P 500 went up'). |
| `clipboard_note` | 'The real question is ...', a checklist mindset, something to think about. |
| `sky_world` | The call to action or a big promise at the end ('visit now', 'for editors'). |
| `story_scene` | A scene in another place or time that should fill the frame. |
| `tape_label` | A label for a time, a task or a name the first time it is said ('6 am', 'train'). |
| `typewriter` | A command, a search or a prompt that is typed. |
| `script_accent` | One word written by hand across the picture ('billion', 'every'). |
| `chapter_number` | A spoken count ('three years', 'step 2'): the number giant behind the head. |

### Motion graphics

About 4 in 30 seconds, each on the word it explains: ring, tags, hexes, people, book, prompt, tiers, profile, post, price, stat, timer, call, button, alerts, logos, frames, thumbs, calendar, steps, photo_steps, source, and animated icons, and photo cards of the things that are named.

**Always available:** plain speaker scene with captions, a full-screen line, a blurred question, a picture scene, small cards.

**Never:** a frame or REC marks over the whole video; a second accent colour; walls of repeated type; shaking or repeated zooms on the face; plain captions for more than one scene in a row.

**Direction to the AI:** Show every idea as a thing on screen. A figure rolls up, a named thing gets its photo or card, a lesson goes on the chalkboard or clipboard, a journey goes on the timeline, a rule becomes pixel blocks. Change the picture every 2 to 3 seconds and never use the same object twice in a row.

## Ferocious (`ferocious`)

**Learned from:** B08 B09 B10 B11 B12 B13 B14 B18 B24 (72% alike) Also: B09 to B14 and B18 carry the @barsolmedia mark; B08 and B24 are edited the same way by other makers.

**Use for:** A bold pitch, a strong opinion or a short story told with drama: marketing, brand, clients, competition, attention, selling an idea.

**Look:** A dark red world. Type is the picture: white words that bend over and around the speaker, tall red words behind the head, thick 3D words, one word in slanted script. The speaker is part of the design: cut out on white, cloned, the face in pieces. Short cutaways into story worlds: a cinema, a newspaper, playing cards, an old street. Very quick.

- **Colours:** crimson
- **Captions:** ferocious
- **Rhythm:** scenes of 1.5 to 3.5 seconds; about 8 designed scenes and 2 diagrams or icons in 30 seconds, 2 photo cards; the speaker is hidden for at most 50% of the talk
- **Transitions:** whip, tear, liquid, tilt, flash, peel (speaker to speaker); circle, wipe, bars (into a full screen); iris, shutter, slide_up (back to the speaker)
- **Zooms:** some; **sounds:** sharp

### Effects

No fixed number. Each one comes where the talk matches, at most once in a video.

| Effect | When this style uses it |
|---|---|
| `arc_text` | A short side phrase said in passing ('before anyone', 'here's the truth', 'half this app', 'and that'): bent over the head. The most used device of these reels. |
| `ring_text` | Something that goes round or closes a thought ('you know where', 'turn what you', 'that's just a plus'): the words wrap round the speaker. |
| `ribbon_text` | A thought that flows on into the next ('the way your brand looks'): words along a wave. |
| `floor_text` | 'Here', 'for you', a place: the words lie on the floor in perspective. |
| `extruded_word` | The heaviest single word of the talk as thick 3D letters ('online', 'market', 'stop', 'copy'). Once or twice. |
| `giant_word` | One tall red word behind the head for a hard verdict or a shout ('seriously', 'cancel', 'out', 'steal', 'attention'). |
| `chapter_number` | A count ('8 seconds', '90 days', 'month two'): the number, giant and red, behind the head. |
| `depth_words` | A claim of 2 or 3 words ('that you lost', 'filmed properly'): the key word large and red, the rest white around it. |
| `kinetic_words` | A run of single words said fast ('I'm gonna', 'nobody cares'): each lands at a new place. |
| `script_accent` | One feeling or belief word ('believe', 'hard', 'the one', 'two') in slanted script. |
| `side_text` | One word standing down the side of a dark scene ('copies'). |
| `tiny_speaker_big_word` | A time marker or a chapter opening ('month one', 'when to stop'): the speaker small on white under one giant word. |
| `paper_cutout` | An announcement or the turn of the argument: the speaker cut out alone on white. |
| `clone_trio` | Several roles or options the speaker plays ('the writer, the editor, the director'): copies of the speaker side by side. |
| `face_collage` | A demand for attention or a strong reaction ('none are showing you', 'look'): eyes and mouth pasted large. Once. |
| `halftone_speaker` | 'Already', the past, what everyone else does: the picture in printed dots. Once. |
| `spotlight_dim` | A secret, a confession, 'here is the truth': the room goes dark, light on the face. |
| `story_scene` | A scene of the story in another time or place ('an old city', 'a shop with 39% off', 'a museum'): the picture fills the frame. |
| `cinema_screen` | An audience, a show, being watched. |
| `playing_cards` | Roles, choices, chances, 'pick one'. |
| `headline_wall` | News, 'everyone said', a public claim: newspaper strips with the key word as headline. |
| `card_orbit` | 2 to 4 pieces of work, reels or examples shown as cards in 3D. |
| `orbit` | 2 to 4 tools or things named in a row circling the head. |
| `phone_comments` | What people write or message: notifications stacking up. |
| `type_stack` | A sentence said in beats that must be read whole ('nobody cares / about your / logo', 'none are showing you / what they / do'): a stack beside the face, each line in another lettering. One of the two most used devices of these reels. |
| `tape_label` | A phrase slapped on as a strip of torn paper, one strip per phrase ('that you lost', 'here is the truth'). |
| `photo_wall` | Several pieces of work, covers or examples shown at once ('everywhere', 'all of these'): their pictures land together on a dark red wall. Needs 3 pictures. |

### Motion graphics

About 2 in 30 seconds, each on the word it explains: call, calendar, alerts, timer, ring, fan, folders, post, price, tags, thumbs, frames, logos, stat, faces, photo_steps, and animated icons, and photo cards of the things that are named.

**Always available:** plain speaker scene with captions, a full-screen line, a blurred question, a picture scene, small cards.

**Never:** yellow, blue or gold accents; glass diagrams and paper wireframes; long plain speaker scenes; a frame, a border or REC marks over the video; the same type treatment twice in a row.

**Direction to the AI:** Edit like the barsol reels. Change the picture every 2 to 3 seconds, and each time let the words do something different: bend over the head, stand tall and red behind it, lie on the floor, wrap round the speaker, turn into script. Step into a story world wherever the talk paints one. Only red, white and black.

## Every tool, reviewed for `bold`

| Tool | In the style | Seen in | Why |
|---|---|---|---|
| `chapter_number` | yes | A02 A04 A05 A06 A17 A18 | Every new point of a count ('first', '2nd signal', '3 things', '04 weeks', '27 reels'): the number, giant, behind the head. The signature of these reels. |
| `giant_word` | yes | A01 A04 A11 A13 A17 | The one word of a verdict or the topic ('wrong', 'never', 'simple', 'toxic'), giant behind the head. Once or twice. |
| `depth_words` | yes | A03 A04 A05 A07 | A claim of 2 or 3 words ('more followers', 'share rate', 'without quality'): the key word large, the rest small around it. |
| `kinetic_words` | yes | A01 A02 | Single strong words said one after another: each pops beside the speaker as it is said. |
| `echo_stack` | yes | A06 | A phrase stressed as the lesson ('all your 20 hooks'): stacked behind the head. |
| `paper_cutout` | yes | A05 and the owner's approved edits | The hook or a turning line: the speaker cut out on the cream page with the yellow glow, words beside them. |
| `sticker_speaker` | yes | A05 | 'This is you', 'the mistake you are making': the speaker as a white-edged sticker. Once. |
| `halftone_speaker` | yes | A05 | A line about the old way or what everyone does. Once. |
| `strike_replace` | yes | A05 | A myth and then the real answer: the words crossed out and replaced. |
| `scribble_circle` | yes | A02 A06 | One number or word the viewer must notice: circled by hand in yellow. |
| `doodle_boil` | yes | A06 | A playful aside: a hand-drawn yellow line or sparks round the speaker. Once. |
| `selection_box` | yes | A14 A16 | One exact term being defined ('service page'): the word inside corner brackets. |
| `callout` | yes | A09 A10 | Naming one brand, tool or thing: a small chip with a thin line. |
| `phone_frame` | yes | A03 A11 | Only when the talk is about the feed, a reel or scrolling: the speaker inside a phone. |
| `ui_world` | yes | A07 A12 | 2 to 4 websites, apps or profiles named in a row: windows flying past. |
| `stack_cards` | yes | A03 A12 A13 | 2 to 4 short items or findings in a row: numbered cards on the cream page. |
| `phone_steps` | yes | A16 | The parts of a page or profile named one by one: the paper phone fills up. |
| `framework` | yes | A13 A14 | A thing and its parts, two pages compared, a structure: the paper diagram. |
| `chart_grow` | yes | A06 A14 | Something rises or falls, a share of a total: the chart draws itself on paper. |
| `split_screen` | yes | A17 | What happened somewhere else while the speaker tells it: the phrase above, the speaker below. |
| `story_scene` | yes | A01 A17 A18 | A place, an event or a film scene of the story: the real picture fills the frame. |
| `tape_label` | yes | A01 | The name of a film, a client or a person the first time it is said: a yellow label. |
| `typewriter` | yes | A14 and the owner's approved edits | A search, a prompt or one hard word that is typed ('not'). |
| `font_wave` | yes | the owner's approved edits | The one line that should echo, said as the message of the whole talk. Once. |
| `photo_wall` | yes | A18 A17 | Several real things, works or people have been named and are now summed up ('27 reels', 'all these shoots'): their pictures land together on a cream wall. Needs 3 pictures. |
| `speaker_title` | always | all | The speaker with captions: most of every reel. |
| `fullscreen_text` | always | all | The strongest line on the cream page with the yellow glow. |
| `visual_scene` | always | all | One large icon or a rolling number on the cream page. |
| `blur_text` | always | all | A question: the speaker goes soft behind the words. |
| `floating_cards` | always | all | Small yellow and dark tiles above the head, one per thing named. |
| `cover_story` | no | | A magazine cover: in none of the reels. |
| `chalkboard` | no | | A chalkboard: in none of the reels. |
| `clipboard_note` | no | | A clipboard: in none of the reels. |
| `couch_wall` | no | | A sofa wall: in none of the reels. |
| `sky_world` | no | | A sky: not in the yellow and black world. |
| `playing_cards` | no | | Playing cards: only in the red agency reels. |
| `cinema_screen` | no | | A cinema: only in the red agency reels. |
| `cinema_strip` | no | | A film strip: only in the story reels of other makers. |
| `neon_word` | no | | A neon glow: belongs to the blue studio reels. |
| `metal_text` | no | | Gold metal letters: belong to the warm reels. |
| `arc_text` | no | | Curved type: the mark of the red agency reels. |
| `ring_text` | no | | Type in a ring: red agency reels. |
| `floor_text` | no | | Type on the floor: red agency reels. |
| `ribbon_text` | no | | A ribbon of type: red agency reels. |
| `extruded_word` | no | | 3D block letters: red agency reels. |
| `script_accent` | no | | Script lettering: the unwork reels set words in clean sans type. |
| `face_collage` | no | | Pasted eyes and mouth: red agency reels. |
| `tiny_speaker_big_word` | no | | A tiny speaker on a page: red agency reels. |
| `pixel_block_text` | no | | Pixel letters: one reel of another maker. |
| `dashed_outline` | no | | A dashed cut-out line: one reel of another maker. |
| `face_hud` | no | | A tracking frame: one reel of another maker. |
| `avatar_timeline` | no | | A round portrait on a timeline: one reel of another maker. |
| `freeze_frame` | no | | A tilted snapshot: reels of other makers. |
| `speaker_card` | no | | The speaker in a card with rows: reels of other makers. |
| `card_orbit` | no | | Cards turning in 3D: reels of other makers. |
| `clone_trio` | no | | Copies of the speaker: in none of the unwork reels. |
| `duotone_wash` | no | | A two-colour wash: in none of the unwork reels. |
| `spotlight_dim` | no | | A spotlight: in none of the unwork reels. |
| `green_screen` | no | | A drawn studio: in none of the reels. |
| `headline_wall` | no | | A wall of newspaper strips: in none of the reels. |
| `pull_back_reveal` | no | | A poster wall: in none of the reels. |
| `orbit` | no | | Ideas circling the head: in none of the reels. |
| `liquid_stretch` | no | | Liquid letters: in none of the unwork reels. |
| `outline_fill` | no | | Outline letters filling up: in none of the unwork reels. |
| `outline_echo` | no | | Hollow echo letters: reels of other makers. |
| `text_window` | no | | The speaker seen through letters: in none of the unwork reels. |
| `side_text` | no | | Type down the side: in none of the unwork reels. |
| `phone_comments` | no | | A phone with comments: kept out until a talk quotes comments; the alerts diagram does this job. |
| `font_letters` | no | | A second wall of type: one is enough for one look. |
| `type_spread` | no | | A third wall of type: one is enough for one look. |
| `scramble_swap` | no | | Scrambled letters: in none of the reels. |
| `text_roll` | no | | A rolling list of words: the numbered cards do this job in these reels. |
| `type_stack` | no | | A stack of mixed letterings beside the face: the mark of the barsol reels. |
| `number_flip` | no | | Rolling digit tiles: the creator reels. |
| `taped_photo` | no | | A taped framed photo on a squared page: the creator reels. |

## Every tool, reviewed for `cool`

| Tool | In the style | Seen in | Why |
|---|---|---|---|
| `split_screen` | yes | B19 | A rule, a tip or an example that is being explained ('make every element 25% smaller', 'reserve your effects'): the top half becomes a clean white panel with the key phrase, the speaker goes on talking below. Put a diagram on the same line and it stands on the panel. The main device of this style: 2 to 4 times. |
| `neon_word` | yes | B04 | The hook word or the thing everybody wants ('clients', 'viral', 'well'): it glows behind the head like a sign. Once. |
| `script_accent` | yes | B02 B03 | The one feeling or promise word of a line ('lonely', 'finally', 'better'): written large in flowing handwriting across the chest, as in the reels. |
| `depth_words` | yes | B28 B04 | A short phrase of 2 or 3 strong words said slowly ('listen to this', 'content agency'): one stands behind the speaker, the others in front. |
| `floating_cards` | yes | B04 B02 B28 | Videos, posts, clients or examples named in passing: small cards float in around the head. |
| `selection_box` | yes | B19 B28 | Talking about design, size, editing or changing one thing ('make it smaller', 'working in'): the word in a design tool's selection box. |
| `callout` | yes | B02 | Naming a part of something or who somebody is ('text behind the object', 'co-founder'): a thin line with a small label. |
| `tape_label` | yes | B04 | A role, a year or a small label the first time it is said ('as a video editor', 'in 2026'): a glowing pill. |
| `kinetic_words` | yes | B06 | Short hard words fired one after another ('social media', 'followers', 'eyeballs'): tall words that replace each other. |
| `speaker_card` | yes | B06 | The speaker lists what they did or what they offer: they become a card and the points line up under it. |
| `freeze_frame` | yes | B06 B03 | 'Back in the day', 'look at this moment', a before and after: the picture becomes a framed snapshot. Once. |
| `spotlight_dim` | yes | B19 B06 | The quiet honest line or the sign-off: the room goes dark around the speaker. |
| `duotone_wash` | yes | B03 B06 | The low point or a hard turn ('but it just wasn't working', 'I can't give it back'): the picture goes one colour. Once. |
| `phone_steps` | yes | B02 | A step of a tutorial that is built up part by part ('white background, grid, texture, shadow'): a screen fills in piece by piece. |
| `stack_cards` | yes | B28 | What was tried or what was done, 2 to 4 short lines on a dark page ('putting out content', 'spending on ads'). |
| `ui_world` | yes | B28 | Results or parts of a system shown as app windows ('targeting, messaging, retention'). |
| `card_orbit` | yes | B28 B04 | 2 to 4 niches, offers or examples named together ('agency, SaaS, real estate'): cards turning in space. |
| `chart_grow` | yes | B28 | Results going up, or not moving ('it just wasn't working'): a line or bars that draw themselves. |
| `photo_wall` | yes | B06 | Many creators, videos or people named as a crowd ('everyone else', 'never be seen'): a wall of pictures. Needs 3 brolls. |
| `story_scene` | yes | B03 | A scene from another place or a film-like memory that should fill the frame, with the words over it. |
| `typewriter` | yes | B19 | A sentence that sums up the lesson, a search or a message typed out. |
| `speaker_title` | always | all | The speaker with small white captions, the phrase that matters in slanted blue serif, and a diagram beside them. |
| `fullscreen_text` | always | all | A sentence that sums up the lesson on a white or deep-blue page with a faint grid (B19 'Duller colors always look more high-end'). |
| `visual_scene` | always | all | An icon or object alone on a page (B19 the play icon, the eye). |
| `blur_text` | always | all | A question or the sign-off: the speaker goes soft behind the words (B28, B19). |
| `floating_cards` | always | all | Small cards around the head (B04, B02). |
| diagram `stepper` | yes | | B19 B02: the row of numbered dots that fills as the points are counted (new tool, built for this style) |
| diagram `slider` | yes | | B19 beginner to professional |
| diagram `steps` | yes | | B02 the numbered step with its ticks |
| diagram `swatches` | yes | | B19 harsh black, harsh white |
| diagram `logos` | yes | | B19 luxury brands |
| diagram `alerts` | yes | | B04 B28 B06 payments and messages dropping in |
| diagram `profile` | yes | | B06 the profile card with followers |
| diagram `dashboard` | yes | | B28 result cards |
| diagram `source` | yes | | B02 the YouTube tutorial card |
| diagram `frames` | yes | | B06 three videos with their views |
| diagram `bars` | yes | | B28 the glass bar chart |
| diagram `ring` | yes | | B28 64% |
| diagram `button` | yes | | B28 'Book free 30-min call' |
| diagram `checklist` | yes | | B28 what was tried |
| diagram `tags` | yes | | B04 B19 chips |
| diagram `chat` | yes | | B28 messages |
| diagram `thumbs` | yes | | B04 video cards |
| diagram `stat` | yes | | B06 '50 followers' |
| diagram `timer` | yes | | B06 the clock |
| diagram `progress` | yes | | B19 effect usage 1 of 9 |
| diagram `faces` | yes | | B06 one in colour among many |
| diagram `versus` | yes | | B19 harsh against dull |
| diagram `flow` | yes | | B02 step to step |
| diagram `prompt` | yes | | tools and commands |
| diagram `post` | yes | | B06 a post with its views |
| diagram `search` | yes | | a search typed out |
| `arc_text` | no | | Not seen in these seven reels. |
| `avatar_timeline` | no | | Not seen in these seven reels. |
| `chalkboard` | no | | A classroom prop, not seen in these reels. |
| `chapter_number` | no | | This style counts its points on a row of dots (the stepper diagram), never with a giant number behind the head. |
| `cinema_screen` | no | | Not seen in these seven reels. |
| `cinema_strip` | no | | Not seen in these seven reels. |
| `clipboard_note` | no | | A paper prop, not seen in these reels. |
| `clone_trio` | no | | Not seen in these seven reels. |
| `couch_wall` | no | | Not seen in these seven reels. |
| `cover_story` | no | | Not seen in these seven reels. |
| `dashed_outline` | no | | Not seen in these seven reels. |
| `doodle_boil` | no | | Not seen in these seven reels. |
| `echo_stack` | no | | Not seen in these seven reels. |
| `extruded_word` | no | | Not seen in these seven reels. |
| `face_collage` | no | | Not seen in these seven reels. |
| `face_hud` | no | | Not seen in these seven reels. |
| `floor_text` | no | | Not seen in these seven reels. |
| `font_letters` | no | | Not seen in these seven reels. |
| `font_wave` | no | | Not seen in these seven reels. |
| `framework` | no | | Not seen in these seven reels. |
| `giant_word` | no | | The large word of this style glows (neon_word); a flat giant word is the bold style's. |
| `green_screen` | no | | Not seen in these seven reels. |
| `halftone_speaker` | no | | Not seen in these seven reels. |
| `headline_wall` | no | | Not seen in these seven reels. |
| `liquid_stretch` | no | | Not seen in these seven reels. |
| `metal_text` | no | | Not seen in these seven reels. |
| `number_flip` | no | | Figures come as result cards and rings here (dashboard, ring, stat diagrams). |
| `orbit` | no | | Not seen in these seven reels. |
| `outline_echo` | no | | Not seen in these seven reels. |
| `outline_fill` | no | | Not seen in these seven reels. |
| `paper_cutout` | no | | Paper and torn edges belong to bold and creator; these reels are glass and light. |
| `phone_comments` | no | | Not seen in these seven reels. |
| `phone_frame` | no | | Not seen in these seven reels. |
| `pixel_block_text` | no | | Pixel type is the creator style's. |
| `playing_cards` | no | | Not seen in these seven reels. |
| `pull_back_reveal` | no | | Not seen in these seven reels. |
| `ribbon_text` | no | | Not seen in these seven reels. |
| `ring_text` | no | | Not seen in these seven reels. |
| `scramble_swap` | no | | Not seen in these seven reels. |
| `scribble_circle` | no | | Not seen in these seven reels. |
| `side_text` | no | | Not seen in these seven reels. |
| `sky_world` | no | | Not seen in these seven reels. |
| `sticker_speaker` | no | | A sticker outline is a paper look, not seen here. |
| `strike_replace` | no | | Not seen in these seven reels. |
| `taped_photo` | no | | Tape and paper frames belong to creator; photos here are glowing cards. |
| `text_roll` | no | | Not seen in these seven reels. |
| `text_window` | no | | Not seen in these seven reels. |
| `tiny_speaker_big_word` | no | | Not seen in these seven reels. |
| `type_spread` | no | | Not seen in these seven reels. |
| `type_stack` | no | | Not seen in these seven reels. |

## Every tool, reviewed for `creator`

| Tool | In the style | Seen in | Why |
|---|---|---|---|
| `number_flip` | yes | B29 B26 | The one figure the talk turns on, said in digits (an amount, a percentage, a year, a count): each digit rolls up in its own tile on a full screen. Once or twice. |
| `taped_photo` | yes | B01 B29 | A thing, a place, a person or a moment that deserves the whole screen ('go to work at 6', 'the office'): the real photo in a frame with a torn tape label. Give it a broll. |
| `giant_word` | yes | B25 | A brand, a tool or the topic word named out loud ('Claude', 'editors'): it stands huge behind the head. |
| `pixel_block_text` | yes | B01 B29 | A rule, a time or a slogan said like a punchline ('go home at 5', 'then bought big'): chunky pixel blocks. One short word, once. |
| `avatar_timeline` | yes | B01 | Years or stages of a journey ('2019', 'then 2024'): the speaker in a circle over a line of dates. |
| `callout` | yes | B01 | Introducing who someone or something is ('the podcast guy', 'the founder'): a label with a line pointing. |
| `sticker_speaker` | yes | B25 | 'I', 'this is me', introducing themselves, or 'look at this': a white sticker outline round the speaker. Once. |
| `phone_frame` | yes | B25 | Talking about recording, a clip, a reel or the camera: the speaker inside a phone with REC and a timer. |
| `freeze_frame` | yes | B25 | 'Freeze', 'that moment', a before and after: the picture becomes a snapshot. Once. |
| `card_orbit` | yes | B25 | 2 to 4 results, styles or examples shown together as cards. |
| `photo_wall` | yes | B25 B29 | Several real things named and then summed up: their photos land together. Needs 3 brolls. |
| `chart_grow` | yes | B25 | Followers, money or results going up or down: the chart draws itself. |
| `scribble_circle` | yes | B26 | The one phrase that is the point ('it is leverage'): circled by hand. |
| `paper_cutout` | yes | B29 B26 | An announcement or the turn of the argument: the speaker cut out on the page. |
| `chalkboard` | yes | B29 | A fact, a name of an index or a figure being taught ('S&P 500 went up'). |
| `clipboard_note` | yes | B29 | 'The real question is ...', a checklist mindset, something to think about. |
| `sky_world` | yes | B29 | The call to action or a big promise at the end ('visit now', 'for editors'). |
| `story_scene` | yes | B01 B29 | A scene in another place or time that should fill the frame. |
| `tape_label` | yes | B01 | A label for a time, a task or a name the first time it is said ('6 am', 'train'). |
| `typewriter` | yes | B25 | A command, a search or a prompt that is typed. |
| `script_accent` | yes | B29 B26 | One word written by hand across the picture ('billion', 'every'). |
| `chapter_number` | yes | B29 | A spoken count ('three years', 'step 2'): the number giant behind the head. |
| `speaker_title` | always | all | The speaker with captions. |
| `fullscreen_text` | always | all | A huge headline on a squared page, built word by word (B29). |
| `visual_scene` | always | all | A rolling number or a large icon. |
| `blur_text` | always | all | A question: the speaker goes soft behind the words. |
| `floating_cards` | always | all | Small tiles above the head, one per thing named. |
| `arc_text` | no | | Not seen in these four reels. |
| `cinema_screen` | no | | Not seen in these four reels. |
| `cinema_strip` | no | | Not seen in these four reels. |
| `clone_trio` | no | | Not seen in these four reels. |
| `couch_wall` | no | | Not seen in these four reels. |
| `cover_story` | no | | Not seen in these four reels. |
| `dashed_outline` | no | | Not seen in these four reels. |
| `depth_words` | no | | Not seen in these four reels. |
| `doodle_boil` | no | | Not seen in these four reels. |
| `duotone_wash` | no | | Not seen in these four reels. |
| `echo_stack` | no | | Not seen in these four reels. |
| `extruded_word` | no | | Not seen in these four reels. |
| `face_collage` | no | | Not seen in these four reels. |
| `face_hud` | no | | Not seen in these four reels. |
| `floor_text` | no | | Not seen in these four reels. |
| `font_letters` | no | | Not seen in these four reels. |
| `font_wave` | no | | Not seen in these four reels. |
| `framework` | no | | Not seen in these four reels. |
| `green_screen` | no | | Not seen in these four reels. |
| `halftone_speaker` | no | | Not seen in these four reels. |
| `headline_wall` | no | | Not seen in these four reels. |
| `kinetic_words` | no | | Not seen in these four reels. |
| `liquid_stretch` | no | | Not seen in these four reels. |
| `metal_text` | no | | Not seen in these four reels. |
| `neon_word` | no | | Not seen in these four reels. |
| `orbit` | no | | Not seen in these four reels. |
| `outline_echo` | no | | Not seen in these four reels. |
| `outline_fill` | no | | Not seen in these four reels. |
| `phone_comments` | no | | Not seen in these four reels. |
| `phone_steps` | no | | Not seen in these four reels. |
| `playing_cards` | no | | Not seen in these four reels. |
| `pull_back_reveal` | no | | Not seen in these four reels. |
| `ribbon_text` | no | | Not seen in these four reels. |
| `ring_text` | no | | Not seen in these four reels. |
| `scramble_swap` | no | | Not seen in these four reels. |
| `selection_box` | no | | Not seen in these four reels. |
| `side_text` | no | | Not seen in these four reels. |
| `speaker_card` | no | | Not seen in these four reels. |
| `split_screen` | no | | Not seen in these four reels. |
| `spotlight_dim` | no | | Not seen in these four reels. |
| `stack_cards` | no | | Not seen in these four reels. |
| `strike_replace` | no | | Not seen in these four reels. |
| `text_roll` | no | | Not seen in these four reels. |
| `text_window` | no | | Not seen in these four reels. |
| `tiny_speaker_big_word` | no | | Not seen in these four reels. |
| `type_spread` | no | | Not seen in these four reels. |
| `type_stack` | no | | Not seen in these four reels. |
| `ui_world` | no | | Not seen in these four reels. |

## Every tool, reviewed for `ferocious`

| Tool | In the style | Seen in | Why |
|---|---|---|---|
| `arc_text` | yes | B09 B10 B11 B12 B13 B14 B18 | A short side phrase said in passing ('before anyone', 'here's the truth', 'half this app', 'and that'): bent over the head. The most used device of these reels. |
| `ring_text` | yes | B13 B18 B24 | Something that goes round or closes a thought ('you know where', 'turn what you', 'that's just a plus'): the words wrap round the speaker. |
| `ribbon_text` | yes | B09 B13 | A thought that flows on into the next ('the way your brand looks'): words along a wave. |
| `floor_text` | yes | B09 B10 | 'Here', 'for you', a place: the words lie on the floor in perspective. |
| `extruded_word` | yes | B09 B11 B13 B14 | The heaviest single word of the talk as thick 3D letters ('online', 'market', 'stop', 'copy'). Once or twice. |
| `giant_word` | yes | B10 B12 B14 | One tall red word behind the head for a hard verdict or a shout ('seriously', 'cancel', 'out', 'steal', 'attention'). |
| `chapter_number` | yes | B09 B12 | A count ('8 seconds', '90 days', 'month two'): the number, giant and red, behind the head. |
| `depth_words` | yes | B09 B18 | A claim of 2 or 3 words ('that you lost', 'filmed properly'): the key word large and red, the rest white around it. |
| `kinetic_words` | yes | B18 | A run of single words said fast ('I'm gonna', 'nobody cares'): each lands at a new place. |
| `script_accent` | yes | B11 B12 B14 | One feeling or belief word ('believe', 'hard', 'the one', 'two') in slanted script. |
| `side_text` | yes | B14 | One word standing down the side of a dark scene ('copies'). |
| `tiny_speaker_big_word` | yes | B12 B13 | A time marker or a chapter opening ('month one', 'when to stop'): the speaker small on white under one giant word. |
| `paper_cutout` | yes | B09 B12 B13 | An announcement or the turn of the argument: the speaker cut out alone on white. |
| `clone_trio` | yes | B13 | Several roles or options the speaker plays ('the writer, the editor, the director'): copies of the speaker side by side. |
| `face_collage` | yes | B18 B24 | A demand for attention or a strong reaction ('none are showing you', 'look'): eyes and mouth pasted large. Once. |
| `halftone_speaker` | yes | B09 | 'Already', the past, what everyone else does: the picture in printed dots. Once. |
| `spotlight_dim` | yes | B10 B14 | A secret, a confession, 'here is the truth': the room goes dark, light on the face. |
| `story_scene` | yes | B09 B10 B11 B12 B18 | A scene of the story in another time or place ('an old city', 'a shop with 39% off', 'a museum'): the picture fills the frame. |
| `cinema_screen` | yes | B09 B12 | An audience, a show, being watched. |
| `playing_cards` | yes | B11 B14 | Roles, choices, chances, 'pick one'. |
| `headline_wall` | yes | B11 | News, 'everyone said', a public claim: newspaper strips with the key word as headline. |
| `card_orbit` | yes | B13 | 2 to 4 pieces of work, reels or examples shown as cards in 3D. |
| `orbit` | yes | B13 | 2 to 4 tools or things named in a row circling the head. |
| `phone_comments` | yes | B10 | What people write or message: notifications stacking up. |
| `type_stack` | yes | B09 B10 B11 B13 B18 B24 | A sentence said in beats that must be read whole ('nobody cares / about your / logo', 'none are showing you / what they / do'): a stack beside the face, each line in another lettering. One of the two most used devices of these reels. |
| `tape_label` | yes | B09 B10 B11 | A phrase slapped on as a strip of torn paper, one strip per phrase ('that you lost', 'here is the truth'). |
| `photo_wall` | yes | B10 B13 B09 | Several pieces of work, covers or examples shown at once ('everywhere', 'all of these'): their pictures land together on a dark red wall. Needs 3 pictures. |
| `speaker_title` | always | all | The speaker with captions. |
| `fullscreen_text` | always | all | The strongest line alone on the screen. |
| `visual_scene` | always | all | A rolling number on its own. |
| `blur_text` | always | all | A question: the speaker goes soft behind the words. |
| `floating_cards` | always | all | Small tiles above the head, one per thing named. |
| `avatar_timeline` | no | | Not in the barsol reels. |
| `callout` | no | | A label chip: the unwork reels. |
| `chalkboard` | no | | A chalkboard: in none of the reels. |
| `chart_grow` | no | | A paper chart: the unwork reels. |
| `cinema_strip` | no | | Not in the barsol reels. |
| `clipboard_note` | no | | A clipboard: in none of the reels. |
| `couch_wall` | no | | A sofa wall: in none of the reels. |
| `cover_story` | no | | A magazine cover: in none of the reels. |
| `dashed_outline` | no | | Not in the barsol reels. |
| `doodle_boil` | no | | Not in the barsol reels. |
| `duotone_wash` | no | | Not in the barsol reels. |
| `echo_stack` | no | | A stack of the same phrase: the dark studio reels of another maker. |
| `face_hud` | no | | Not in the barsol reels. |
| `font_letters` | no | | Not in the barsol reels. |
| `font_wave` | no | | A wall of repeated type: not in these reels. |
| `framework` | no | | A paper diagram: the unwork reels. |
| `freeze_frame` | no | | Not in the barsol reels. |
| `green_screen` | no | | Not in the barsol reels. |
| `liquid_stretch` | no | | Not in the barsol reels. |
| `metal_text` | no | | Gold letters: the warm reels. |
| `neon_word` | no | | Neon glow: the blue studio reels. |
| `outline_echo` | no | | Not in the barsol reels. |
| `outline_fill` | no | | Not in the barsol reels. |
| `phone_frame` | no | | Not in the barsol reels. |
| `phone_steps` | no | | A paper phone: the unwork reels. |
| `pixel_block_text` | no | | Not in the barsol reels. |
| `pull_back_reveal` | no | | Not in the barsol reels. |
| `scramble_swap` | no | | Not in the barsol reels. |
| `scribble_circle` | no | | A hand-drawn circle: the unwork reels. |
| `selection_box` | no | | A selection box: the unwork and tutorial reels. |
| `sky_world` | no | | A bright sky: these reels are dark red. |
| `speaker_card` | no | | Not in the barsol reels. |
| `split_screen` | no | | A split screen: the story reels of other makers. |
| `stack_cards` | no | | Numbered paper cards: the unwork reels. |
| `sticker_speaker` | no | | A sticker outline: the unwork reels. |
| `strike_replace` | no | | Crossed-out words: the unwork reels. |
| `text_roll` | no | | Not in the barsol reels. |
| `text_window` | no | | Not in the barsol reels. |
| `type_spread` | no | | Not in the barsol reels. |
| `typewriter` | no | | Typed text: not in these reels. |
| `ui_world` | no | | App windows: the tutorial reels. |
| `number_flip` | no | | Rolling digit tiles: the creator reels. |
| `taped_photo` | no | | A taped framed photo on a squared page: the creator reels. |
