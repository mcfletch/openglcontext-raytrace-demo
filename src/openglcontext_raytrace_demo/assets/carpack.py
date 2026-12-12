"""Where the modelled cars are: the ``blender-vehicles/cars`` content pack in this machine's content store, a directory, or none.

:func:`installed_directory` is the directory the pack is unpacked in, and :func:`models_for` chooses between that pack, a directory named
on the command line and the procedural cars.  No GL.
"""
from __future__ import annotations

import logging
from typing import Optional

from OpenGLContext.contentpacks import ContentStore, catalog

from openglcontext_raytrace_demo.assets import gltfcars

__all__ = ['PACK_APPLICATION', 'PACK_KEY', 'installed_directory', 'models_for']

log = logging.getLogger(__name__)

#: The application whose content store holds the car pack: the one ``blender-vehicles/release-assets.py --install`` writes to.
PACK_APPLICATION = 'blender-vehicles'
#: The key of the content pack of modelled cars.
PACK_KEY = 'blender-vehicles/cars'


def installed_directory(store: Optional[ContentStore] = None) -> Optional[str]:
    """The directory of the ``blender-vehicles/cars`` pack in ``store`` (this machine's ``blender-vehicles`` content store by default), or None.

    The directory holds ``<model>/<model>.glb``.  None is the answer where the store has no registry that declares the pack and where the
    pack is declared and not installed; a registry the store cannot read is logged as a warning and answers None as well.
    """
    store = store if store is not None else ContentStore(PACK_APPLICATION)
    try:
        pack = catalog.pack_for_key(PACK_KEY, store.load_registries())
    except catalog.BadCatalog as problem:
        log.warning('the content registries of %s cannot be read, so the car pack is not found: %s', store.root, problem)
        return None
    return store.root_for(pack) if pack is not None else None


def models_for(directory: Optional[str] = None, *, procedural: bool = False, store: Optional[ContentStore] = None) -> Optional[gltfcars.CarModels]:
    """The :class:`CarModels` the scenes draw their cars from, or None where the cars are the procedural ones; the choice is logged at INFO.

    ``procedural`` chooses the procedural cars.  A ``directory`` chooses the ``.glb`` files in it, and raises ``FileNotFoundError`` where it holds
    none.  With neither, the cars are the modelled ones where the content pack is installed (:func:`installed_directory`) and the procedural
    ones where it is not.
    """
    if procedural:
        log.info('cars: procedural, as asked')
        return None
    if directory:
        models = gltfcars.CarModels(directory)
        log.info('cars: modelled, from the files in %s', models.directory)
        return models
    found = installed_directory(store)
    if found is None:
        log.info('cars: procedural; the %s content pack is not installed (run ./release-assets.py --install in blender-vehicles)', PACK_KEY)
        return None
    try:
        models = gltfcars.CarModels(found)
    except FileNotFoundError as problem:
        log.warning('cars: procedural; %s', problem)
        return None
    log.info('cars: modelled, from the %s content pack in %s', PACK_KEY, found)
    return models
