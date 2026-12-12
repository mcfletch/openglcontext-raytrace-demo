"""Records the passes of one frame of the petrol station's hero view, for OpenGLContext's rendering guide.

    python scripts/record_frame_passes.py ../openglcontext/docs/guide/frame-passes.json [--gpu]

The frame is drawn at 640 by 360 with ``temporalAA='taau'`` at half scale, every ray option and the bounce light on.  It draws frames
until one holds the bounce light's passes, which wait for the ray scene to be built, and writes the passes of the richest frame as JSON.
The engine's ``python -m docbuild.framegraph --write`` makes the guide's diagram and table from that file.  The device is the software
rasteriser unless ``--gpu`` is given.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from typing import Any, Optional

from OpenGLContext import atomicfiles


def record(path: str, width: int = 640, height: int = 360, frames: int = 200, software: bool = True) -> dict[str, Any]:
    """Draw the showcase hero with every ray option and the bounce light on, and write the passes of its richest frame to ``path``."""
    from OpenGLContext.debug.passlog import PassLog  # noqa: PLC0415 kept with its use
    from OpenGLContext.testing.scenes import drawn_image, scene_context  # noqa: PLC0415 kept with its use

    from openglcontext_raytrace_demo import main as showcase_main  # noqa: PLC0415 kept with its use
    from openglcontext_raytrace_demo.scene import Showcase  # noqa: PLC0415 kept with its use

    scene = Showcase(detail=0.25, towers=2)
    scene.children[1] = Showcase.viewpoint('hero', 2.0)
    arguments = ['--taa', 'taau', '--render-scale', '0.5', '--gi']
    fields = showcase_main.definition_fields(showcase_main.arguments(arguments))
    fields.pop('api')
    fields.pop('windowsystem', None)
    with scene_context(scene.children, size=(width, height), api='vulkan', software=software, **fields) as context:
        log = PassLog.attach(context.windowsystem.device)
        for _ in range(400):
            drawn_image(context)
            if not context.shapesPreparing():
                break
        for _ in range(frames):
            drawn_image(context)
            if any(each.program.startswith('rt_gi:') for each in log.last_frame()):
                break
        richest = max(log.frames, key=len)
        data = {
            'scene': 'oglc-showcase hero path at 2 s, detail 0.25, towers 2',
            'arguments': arguments,
            'device': str(context.windowsystem.device.description),
            'output_size': [width, height],
            'render_size': [width // 2, height // 2],
            'passes': [{'kind': each.kind, 'recorder': each.recorder, 'program': each.program, 'size': list(each.size) if each.size else None,
                        'format': each.format, 'extra_colors': each.extra_colors, 'depth': each.depth, 'clears': each.clears} for each in richest],
        }
    with atomicfiles.staged_file(path, 'w') as handle:
        json.dump(data, handle, indent=1)
        handle.write('\n')
    return data


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or '').split('\n\n')[0])
    parser.add_argument('output', metavar='JSON', help='where the passes are written')
    parser.add_argument('--gpu', action='store_true', help='record on the GPU instead of the software rasteriser')
    options = parser.parse_args(argv)
    record(options.output, software=not options.gpu)
    return 0


if __name__ == '__main__':
    sys.exit(main())
