VIDEO EDITOR

What it does
You give it a talking-head video (you speaking to the camera). It writes the captions
and adds designed scenes, zooms, motion graphics, music and sound effects.

Install these first (Windows)
- Python 3.12   (3.13 does not work)
- Node.js 22.19 or newer
- FFmpeg, added to PATH
- About 5 GB of free disk space. 16 GB RAM is better.

Start
1. Unzip the folder.
2. Double-click start.bat. The first time downloads a lot and takes a while.
3. The page opens at http://127.0.0.1:8000. Drop a video and press Edit video.
The first edit also downloads a speech-to-text model (about 1.6 GB).

AI key (optional)
For the AI to choose the scenes, make a file named .env in this folder with one line:
OPENROUTER_API_KEY=your_own_key
The text of your video is then sent to OpenRouter, and it may cost a little money.
Without a key the editor still works, using simpler built-in rules.

What was added on 24 December 2026
- dashed_outline: a moving dashed line around the speaker
- face_collage: the speaker's eyes and mouth pasted large on a black and white picture
- tiny_speaker_big_word: a small speaker under one giant word
- pixel_block_text: a word in pixel-game letters
- card_orbit: 2 to 4 cards turning in 3D
- A new style "minimal_focus": captions one word at a time
- Scene changes can move onto the music beat (this rarely happens when speech has no pauses)

What is not done yet
- Two tools need photos: desk_flatlay and collage_scene.
- The AI has not yet picked the new tools by itself. They were tested by placing them by hand.
- The new tools were tested on one English video only. Hindi was not tested.
- start.bat has not been tried on a fresh computer.

Credit
If you post a video, check assets\CREDITS.md and the credits.txt next to your finished
video for names that must be mentioned.
