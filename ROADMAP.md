# Roadmap

1. **Stability.** Saves survive updates, the controller preset feels right, and sessions of 30 minutes or more hold up.
   One crash during Hayley's introduction in desktop testing is still unexplained.
2. **Open like a real game.** One-time setup, then straight into the ranch, with the project's own icon, title and home screen. *Done.*
3. **Visuals.** *Done for now.* Three times the original resolution by default. Widescreen needed no work, because the game
   already draws it. Anisotropic filtering stays off, because in desktop testing it turns part of the ground black.
   60 FPS was tried and taken out: the ranch moves everything by a fixed amount per picture, so it ran at double speed. It would
   need in-between pictures to be drawn instead.
4. **Second screen.** *In progress.* The panel uses the game's own art and fonts, read from the running game. It shows the
   Pokémon the camera follows and how many live on the ranch, and its buttons work the game's menu, which is hidden on the
   main screen meanwhile. Still to check on the AYN Thor.
5. **Native controls.** *In progress.* R1 opens the menu, and the D-pad moves between the game's own buttons there and on every
   other screen. The right stick works the camera in Free Mode. Tested on desktop with both versions of the game. Still to check
   on the AYN Thor.
6. **Transfer Pokémon.** *In progress.* Moves Pokémon between the ranch and DS saves, both ways. Tested with the real game on
   desktop, with DS saves built for the purpose. The DS button in the game opens it too, and the screen has the game's own look.
   Still to check on the AYN Thor, and with saves from real Gen 4 games.

Steps 4 to 6 all need the game's Pokémon data mapped out in memory first.

## New
- **Live map on the second screen.** Reads the fences, Pokémon and camera from the running game, so it fits every ranch size.
  Tested on desktop with 27 Pokémon. Still to check on the AYN Thor.
- **Holiday ranch.** On in December. Tested on desktop in normal play. Still to check on the AYN Thor: speed, because the fences
  have more detail. The game's night version hasn't been seen yet, and Pokémon can walk through the tree and the snowman.

- **Walking around the ranch.** Tried on the AYN Thor: walking works, and the fences keep you in. **Walk** on the second screen
  takes over the game's camera and puts it at eye height, with the player's Mii hidden. Walking now starts inside the fence, and the
  walk page is made ahead of time so it shows straight away. Still to check on the Thor: those two changes, that A's photo lands in
  the album, and that B gives the camera back cleanly.

## Also planned
- **Gen 5 on or off from an original dump.** Written and tested on desktop. Still to check on the AYN Thor.
- **Building the Gen 5 files in the app from the player's own dumps.** Written. On desktop it makes the same files as the
  Gen 5 mod. Still to check on the AYN Thor, and with a real Black 2 or White 2 dump for the cries.
