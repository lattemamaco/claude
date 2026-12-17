# STYLE.minimal.md (creator's pick on 2026-12-17)

Reference: heavy lowercase white sans, one word at a time, on the chest below the chin. No pills, no number cards.

- Font: Poppins ExtraBold (in $SK/fonts, OFL). libass draws it at 0.554 of nominal size, so ASS \fs = wanted_px / 0.554.
- Captions: one word, lowercase, keep real commas and periods, I/I'm/God/Lord capitalised. Width about 44% of the frame for a 10 letter word (86px nominal). Centre y 1425. Soft shadow, no outline. 90ms scale pop (86% to 100%).
- Special cards in gold, all caps, pop to 114% then settle: MAD RESPECT, HOLY COW. Add more cards only when the creator asks.
- HOLY COW gets a 0.9s freeze-frame beat (`holds` in decisions.json), a cartoon cow sticker top-left (x -30, y 215), a boing and a synthesised moo.
- Hook: typewriter text, 2 short lines, 64px nominal, top-centre at y 252, one tick per letter, a ding at each line end, fades out by 3.2s. Write a hook that adds to the opening line instead of repeating it.
- Sound: SFX mixed under the voice, then gain plus limiter to -14 LUFS. Chimes only on warm moments (God, I see you, amazing job, closing line). Swoosh on special cards. Keep every SFX at or below speech level except the moo.
- All SFX are synthesised by `make_sfx.py`. To use real recordings, drop files with the same names into `sfx/` first.
