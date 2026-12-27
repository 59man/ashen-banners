# Suggestions to choose from

One choice is open: 75. Answer in the chat, for example "75 horse B, snake A".

## 75. How animals move: stiff parts or a skeleton

The test is made: a knight's horse at the gallop and the Great Serpent, each both ways. In each picture **left is A (stiff parts, in the game now), right is B (skeleton)**.

![horse](75-horse.gif)

- **Horse A** stiff parts: the back never bends, all of the horse rocks as one block, the hind legs stay nearly straight.
- **Horse B** skeleton: the back rounds and stretches, the legs fold at knee, hock and hoof, neck and tail follow late, the rider keeps his seat. Suggested. It would then also be done for the hounds, the Charger, the centaurs, the cat and the boars: every animal needs its own
  standing, walk, trot, gallop, blow, hit and fall, so this is a big piece of work, best a round of its own.

![snake](75-snake.gif)

- **Snake A** the wave in the shader, in the game now.
- **Snake B** skeleton: the body turns along its track and the head stays steadier. The difference is small, so A is suggested.

The frame rate could not be measured on the hidden screen, which does not use the graphics card. This command opens a window for a few seconds and prints `gpu_ms` for 300 horses, stiff and with bones:

`godot --path . --disable-vsync -s tests/render_bones_test.gd -- --of=horse --speed=300`
