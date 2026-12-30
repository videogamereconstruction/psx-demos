# PlayStation demos

Homebrew for the first PlayStation, written in C with [PSn00bSDK](https://github.com/Lameguy64/PSn00bSDK).

| Disc | Size | What it is |
|---|---|---|
| `discs/seek.cue` + `discs/seek.bin` | 20 MB | **SEEK**: a short Christmas horror film, 4:30, about a game of hide and seek that never ended. |

## Running it

Open `discs/seek.cue` in a PlayStation emulator and keep both files in the same folder. The film starts by itself and loops. It has only been tested in an emulator (Beetle PSX), **not on a real console**. The console's own start-up program is not included.

| Button | What it does |
|---|---|
| START | leave the film and walk through the hall with the lamp / back to the film |
| D-pad | walk |
| CIRCLE | lamp out / on |
| SELECT | show how the picture is made |

## How SEEK works

- **The light is traced ahead of time, then mixed live.** Each room was path traced in Blender for many positions of the lamp, and once in moonlight. As Vera walks, the console's movie decoder unpacks the pictures nearest to the lamp and the graphics chip blends them.
- **People and their shadows are live 3D.** Where a shadow falls, the lamp light is taken away and the moonlit picture stays. The lamp shows the house as it was, the shadow shows what is left of it.
- **Walking behind furniture** uses a second picture whose 16 colors stand for distances. Changing the palette is the depth test.
- **The darkness that follows her** is one picture of numbers. Only its palette moves.
- **The red paint in the windows** is worked out dot by dot by the main processor.
- **Four shots are pre-rendered film** that streams from the disc: the note, the shadow that grows, the inside of the closet and the tally marks.

The film aims at 30 pictures a second. In a timing run in the emulator, 22 of 8,034 pictures were late, most of them at cuts.

## Building

Needs Docker and Python 3, on a Mac or on Linux.

    tools/setup.sh      # once: fetches the compiler and the disc maker
    seek/build.sh       # makes seek/out/seek.cue

The finished pictures, figures and sound are in `seek/cd`, so this builds the whole disc.

| Folder | What is in it |
|---|---|
| `seek/src` | the program. Start with `film.c` (scenes), `light.c` (lamp, darkness, paint), `cast.c` (figures and shadows), `movie.c` (film from the disc) |
| `seek/rooms` | the rooms as Blender scripts. They download their models from Poly Haven |
| `seek/cast` | figures, props and their moves |
| `seek/sound` | score, sound tools and voices |
| `seek/tools` | packs all of it for the disc |
| `seek/cd` | the packed files that go on the disc |

Rendering the rooms and rebuilding the figures or the sound also needs Blender 5.1 and Python with numpy, Pillow and scipy. The instrument samples and voice takes are not included, only the finished sound data. `tools/go.sh` plays a disc without a window and saves pictures; it needs a build of `tools/run.c`, the Beetle PSX core and a console start-up file, none of which are included.

## Sources

Textures and models from [Poly Haven](https://polyhaven.com) (CC0), instruments from VCSL and VSCO 2 CE (CC0), some effects from [Kenney](https://kenney.nl) (CC0). Fonts: IM Fell English (OFL) and Schoolbell (Apache 2.0), licenses in `seek/art`. The child's voice is computer speech made from a written description, not a copy of a real person. An image model made the source pictures in `seek/cast/art` and `seek/rooms/art`: the characters' faces and clothes, the doors, the music box, the paintings, the rug and the wallpapers. The exception is `hall_damask.png`, which the room script draws.

Not affiliated with Sony.
