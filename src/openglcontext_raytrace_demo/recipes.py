"""The showcase's surfaces as recipes: each map is made once on a machine and read from the user's cache directory after that.

:func:`recipe` names a generator and its arguments.  :func:`~OpenGLContext.scenegraph.surfaces.pbr_material` wears a recipe as it
wears maps, reading the three 8-bit images of it from the cache where they are stored and making them where they are not, and
:func:`~OpenGLContext.scenegraph.surfaces.prefetch` makes the images of many on several threads.  The key of an image includes the
source of the modules the generators are written in, so that editing one makes the images again.
"""
from __future__ import annotations

from typing import Any

from OpenGLContext.scenegraph import surfaces

__all__ = ['SOURCES', 'recipe']

#: The modules the showcase's map generators are made of.
SOURCES = tuple('openglcontext_raytrace_demo.' + name for name in (
    'textures', 'materials', 'bridgemap', 'bridgefacade', 'bridgeflora', 'assets.textures', 'assets.materials'))


def recipe(function: Any, *args: Any, **kwargs: Any) -> surfaces.MapRecipe:
    """A :class:`~OpenGLContext.scenegraph.surfaces.MapRecipe` of ``function(*args, **kwargs)`` whose key includes :data:`SOURCES`."""
    return surfaces.MapRecipe(function, args, kwargs, SOURCES)
