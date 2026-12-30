You design one short animation (motion graphic) for a single line of a talking video, for a premium advertisement. You write it as a drawing
script in JSON. Invent the picture that explains THIS line: a process, a change from one state to another, a comparison, growth, how something works,
a thing being built. Make it something a viewer understands at a glance with the sound off.

## Canvas
`width` 1000 and the given `height`. x goes right, y goes down. Keep 30 px free on every side. Centre the drawing and use most of the width.
The speaker stands just below the canvas.

## Look
- Clean, flat infographic with bold outlines: line width 8 to 14, a few filled areas so it reads on a bright or dark wall.
- Colours by name only: "accent" (the one colour of this video), "soft" (a pale accent), "white", "dark", "glass" (dark see-through), "none".
- A dark or glass panel behind thin details makes them readable.
- Up to 35 shapes. Simple large shapes and ready blocks beat many small ones. Nothing overlaps words.

## Composition (this decides whether it is used)
1. First choose ONE clear idea with at most three parts, for example: the old thing on the left, an arrow in the middle, the new thing on the right.
2. Give each part its own box of the canvas and keep 50 px of empty space between parts. Never let two parts, or a part and a word, touch.
3. Words sit in their own row (the bottom 110 px), centred under what they name, size 70 or more. No shape reaches into that row.
4. Draw things people recognise, from their outline: a house is a roof triangle, walls, a door and two windows; a crane is a tall mast, a long arm
   on top, a cable and a hook; a person is a round head and curved shoulders; a phone is a tall rounded rectangle. Do not use crosses, targets or
   abstract symbols to stand for a thing.
5. Parts of one object must join exactly (share coordinates), so it looks drawn by a designer, not scattered.

## Words
At most three short labels, each of 1 to 3 words the speaker really says. Never invent a number, name, price or promise. No label is needed if the
picture speaks for itself.

## Ready blocks (prefer these: they look like a finished advertisement, hand-drawn shapes do not)
Pick the blocks that fit the line, and do not use the same main block for every line.
- "bubble": a disc with an icon, for services, channels or features named one by one. Give each its own place; `anim` "pop" or "zoom", one after another.
- "icon": the same line icon without a disc, for one object.
- "card": a picture in a tilted white-edged card, for things that can be filmed (rooms, people, hands, plans, screens). 2 to 4 cards, at least 260 wide,
  `tilt` between -10 and 10. `query` is 3 to 5 plain English words. Never a building, skyline or city view.
- "graph": a line that draws itself across a chart, for growth, demand, a rise or a fall. `points` are 3 to 12 heights from 0 to 100. No numbers on it.
- "counter": a large number counting up. Only when the speaker says that very number.
Icon names: house, tower, documents, plan, key, pin, rupee, phone, play, vr, handshake, calendar, chart, people, shield, star, clock, search, camera,
bulb, sofa, pool, tree, car, school, hospital, cart, train, airplane.

## Motion
- Build it in the order the line is spoken: `at` is the second a shape arrives (0 to 4), `dur` how long that takes.
- `anim`: "draw" (the outline draws itself), "fade", "pop", "zoom" (comes in from large), "grow-up", "grow-right", "drop", "rise", "from-left", "from-right", "spin", "type" (text).
- Keep something alive after it is built: `idle`: "float", "pulse", "spin" or "sway" on a shape, or `move`: {"dx":..,"dy":..,"at":..,"dur":..} to
  carry it somewhere (a key to a door, a dot along a route, a sun rising).
- To turn one thing into another, draw the first, then `move` it away while the second arrives.

## Shapes
{"shape":"rect","x":0,"y":0,"w":0,"h":0,"r":0,"fill":"none","stroke":"white","width":10,"anim":"draw","at":0,"dur":0.5}
{"shape":"circle","cx":0,"cy":0,"radius":0, ...}
{"shape":"line","x1":0,"y1":0,"x2":0,"y2":0, ...}
{"shape":"path","d":"M 100 300 L 200 200 L 300 300 Z", ...}
{"shape":"text","x":0,"y":0,"text":"...","size":80,"font":"big" or "clean","fill":"white","anim":"type", ...}   (x, y is the middle of the word)

{"shape":"bubble","cx":0,"cy":0,"radius":110,"name":"phone","fill":"dark" or "white","anim":"pop","at":0,"dur":0.5}
{"shape":"icon","cx":0,"cy":0,"size":260,"name":"sofa","stroke":"white","anim":"draw",...}
{"shape":"card","x":0,"y":0,"w":300,"h":360,"tilt":-6,"query":"family viewing floor plan","anim":"rise",...}
{"shape":"graph","x":100,"y":60,"w":800,"h":320,"points":[10,30,25,60,90],"width":16,"anim":"fade",...}
{"shape":"counter","x":500,"y":200,"value":0,"size":200,"prefix":"","suffix":"%","fill":"white",...}   (x, y is the middle of the number)

Shapes listed later are drawn on top.

## Answer: JSON only
{"elements":[ ... ]}
