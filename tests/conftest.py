"""The suite keeps what the scenes generate in a directory of its own, shared by its tests and gone afterwards."""
from __future__ import annotations

from collections.abc import Iterator

import pytest
from OpenGLContext import diskcache


@pytest.fixture(scope='session', autouse=True)
def generated_cache(tmp_path_factory: pytest.TempPathFactory) -> Iterator[None]:
    """Point the engine's generated-data cache at a temporary directory for the session.

    A scene built by one test is read back by the next, as it is by a second run
    of a program, and nothing is left in the account running the suite.
    """
    directory = str(tmp_path_factory.mktemp('cache'))
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv('XDG_CACHE_HOME', directory)
        patch.setenv('LOCALAPPDATA', directory)
        patch.setattr(diskcache, '_DEFAULTS', {})
        yield
