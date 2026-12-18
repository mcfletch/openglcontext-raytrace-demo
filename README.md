# openglcontext-raytrace-demo

Three scenes that draw with OpenGLContext's Vulkan renderer and every ray option on, and the content library they are dressed from.

| Command | Scene |
|---|---|
| `oglc-showcase` | A petrol station at dusk beside a damp road: a sloped neon canopy, a lattice mast carrying a giant tyre, a tyre shop, street lamps, parked and driving cars, people, palms and a skyline in haze. |
| `oglc-bridge` | A street and a canal in full sun under a highway on piers, drawn with traced global illumination: the underside of the deck is lit by the sunlit ground beside it. |
| `oglc-garden` | A park in the afternoon: a promenade across a lawn, flowering borders, palms and broad-leaved trees in the wind, a pond, benches and lamps. |

![The petrol station at dusk from above: a sloped canopy edged with red neon, a lattice mast carrying a tyre and a neon arrow, cars, people, palms and a skyline in haze](docs/images/showcase-hero.jpg)

`oglc-showcase`, the crane path.

![A canal and a street under a highway on piers, in full sun, with a bicycle and bench on the quay and palms along the far bank](docs/images/bridge-quay.jpg)

`oglc-bridge`, the quay path.

![A paved promenade through a park, between flowering borders and broad-leaved trees, with palms and people ahead](docs/images/garden-walk.jpg)

`oglc-garden`, the walk path.

The scenes use OpenGLContext's public API only. The package is `openglcontext_raytrace_demo`; `assets/` holds the cars, lamps,
vegetation, people, shopfronts, signs, pumps, bikes, furniture and props, each a function that returns a scene node, and `paths/` the camera paths.
[docs/showcase.rst](docs/showcase.rst) describes the scenes, the library and the measurements of each.

## Install

The scenes need the engine's Vulkan renderer, which is in the development branches of PyOpenGL and OpenGLContext and not in a release:

```bash
pip install --pre \
    "PyOpenGL @ git+https://github.com/mcfletch/pyopengl@develop" \
    "OpenGLContext @ git+https://github.com/mcfletch/openglcontext@develop"
pip install --pre -e .            # or -e ".[people]" to generate the people
```

## Run

```bash
oglc-showcase                                         # a window; the arrow keys walk, 1 2 3 play the camera paths
oglc-showcase --size 3840x2160 --render-scale 0.5 --path hero --loop
oglc-bridge --at quay:6 --size 1920x1080              # a still, held at second 6 of the quay path
oglc-garden --at garden_walk:5
```

`--help` lists the keys and the options of each command.

### Start-up and the cache

A scene's textures, skies and parts are generated in Python. The first run of a
scene makes them and keeps them in the user's cache directory
(`~/.cache/OpenGLContext/generated/` on Linux, `%LOCALAPPDATA%` on Windows),
about 0.7 GB for the three scenes together; later runs read them back and the
station scene starts in a fraction of the first run's time. Entries are named by
the arguments and by the source of the code that made them, so editing a
generator makes new ones. Deleting the directory loses nothing that cannot be
made again, and the engine's `OpenGLContext.diskcache.disable()` turns the cache
off for a run. The Vulkan driver's compiled pipelines are kept in the same
directory.

## Cars

The cars are modelled glTF files where the `blender-vehicles/cars` content pack is installed on the machine, and the procedural
cars of `assets/cars.py` where it is not. Each run logs which at INFO.

Install the pack from a checkout of `blender-vehicles`:

```bash
cd blender-vehicles
./release-assets.py --install
```

This unpacks `coupe50`, `wagon79`, `cargovan75` and `fullvan75` into the `blender-vehicles` application's content store,
`<user data directory>/blender-vehicles/content/packs/blender-vehicles/cars/` (`~/.config` on Linux), and keeps the registry that
declares the pack beside them. `assets.carpack.installed_directory()` finds them there.

- `--cars DIR` reads `<model>/<model>.glb` files from `DIR` in place of the store.
- `--procedural-cars` draws the procedural cars where the pack is installed.

The police car and the car with underglow are procedural in both cases.

## People

The pedestrians are skinned glTF figures that `openglcontext_people` generates: `python -m openglcontext_raytrace_demo.assets.figures`
writes the twelve files and a manifest into `<user data directory>/OpenGLContext/showcase/figures`. Where the files are absent the
scenes place mannequins in the same poses.

## Tests

```bash
pip install -e ".[dev]"
python -m pytest
ruff check .
mypy src/openglcontext_raytrace_demo
```

Tests that draw need a Vulkan device (a software one is enough) and skip where PyOpenGL has no `OpenGL.vk`. Offscreen runs set
`OPENGLCONTEXT_BACKEND=vulkan` and open no window.

`scripts/frame_figures.py`, `scripts/gpu_pass_profile.py` and `scripts/record_frame_passes.py` make the figures, the per-pass GPU
timings and the frame-graph recording that OpenGLContext's rendering guide cites.

## Licences

The code, the camera paths, the generated textures and the documentation of this project are dedicated to the public domain under
[CC0 1.0](LICENSE). The data the scenes read at run time keeps its own terms:

| Data | Terms |
|---|---|
| The `blender-vehicles/cars` pack (the `.glb` models) | CC0 1.0, by the blender-vehicles project. The scripts that build the models are GPL-3.0-or-later and are not part of the pack. |
| `openglcontext_people` figures | MakeHuman base mesh, targets and system assets CC0 1.0; garments CC0 1.0, or CC-BY 4.0 with the credit in each exported file where a pack says so; Quaternius Universal Animation Library CC0 1.0. `manifest.json` beside the files lists them. |
| Fonts | The scenes' lettering uses a bold sans-serif face found on the machine (`lettering.find_font()`); none is shipped. |

OpenGLContext, which the scenes run on, is BSD-3-Clause and a separate distribution.
