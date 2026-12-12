"""Where the modelled cars are found: the ``blender-vehicles/cars`` content pack in the content store, a directory named on the command line, or none.

The stores here are on a temporary root, and the pack in them is a real archive written with ``OpenGLContext.contentpacks.archive`` and installed
with ``publish.install``, as ``release-assets.py --install`` leaves it.
"""
from __future__ import annotations

import json
import logging
import os

import pytest
from OpenGLContext.contentpacks import ContentStore, archive, catalog, publish
from OpenGLContext.contentpacks import store as packstore

from openglcontext_raytrace_demo import main as showcase_main
from openglcontext_raytrace_demo.assets import carpack, gltfcars
from tests.test_gltfcars import PREFIXES, write_car

ARCHIVE = 'blender-vehicles-cars.tar.gz'


def build_pack(root, models=('coupe50', 'wagon79')):
    """The pack's archive under ``root/dist``, and the registry entry that describes it."""
    content = root / 'staged'
    for model in models:
        write_car(content, model)
    dist = root / 'dist'
    dist.mkdir()
    built = archive.write(str(content), str(dist / ARCHIVE))
    entry = {
        'key': carpack.PACK_KEY, 'title': 'Vehicles',
        'url': 'https://example.invalid/releases/download/content-v1/%s' % ARCHIVE,
        'directory': 'cars', 'archive': 'tar', 'approximate_bytes': os.path.getsize(built), 'sha256': archive.digest(built),
        'copyright': 'CC0 1.0', 'marker': '%s/%s.glb' % (models[0], models[0]),
    }
    return dist, entry


def declare(store, entry):
    """Add the registry that declares ``entry`` to ``store``, as an install does."""
    registries = os.path.join(store.root, packstore.REGISTRIES)
    os.makedirs(registries)
    with open(os.path.join(registries, '%s.json' % carpack.PACK_APPLICATION), 'w', encoding='utf-8') as handle:
        json.dump({'namespace': carpack.PACK_APPLICATION, 'packs': [entry]}, handle)


def install(store, dist, entry):
    pack = catalog.pack_for_key(carpack.PACK_KEY, store.load_registries())
    assert pack is not None and pack.sha256 == entry['sha256']
    return publish.install(pack, store, str(dist))


@pytest.fixture
def store(tmp_path):
    return ContentStore(carpack.PACK_APPLICATION, root=str(tmp_path / 'content'), search=[])


@pytest.fixture
def installed(tmp_path, store):
    """The pack, declared and installed in ``store``; where it was unpacked."""
    dist, entry = build_pack(tmp_path)
    declare(store, entry)
    return install(store, dist, entry)


class TestWhereThePackIs:
    def test_a_store_with_no_registry_has_no_cars(self, store):
        assert carpack.installed_directory(store) is None

    def test_a_declared_pack_that_is_not_installed_has_no_cars(self, tmp_path, store):
        _dist, entry = build_pack(tmp_path)
        declare(store, entry)
        assert carpack.installed_directory(store) is None

    def test_an_installed_pack_is_found_where_the_store_unpacked_it(self, store, installed):
        found = carpack.installed_directory(store)
        assert found == installed
        assert os.path.isfile(os.path.join(found, 'coupe50', 'coupe50.glb'))

    def test_a_registry_of_other_packs_has_no_cars(self, tmp_path, store):
        _dist, entry = build_pack(tmp_path)
        declare(store, dict(entry, key='blender-vehicles/boats'))
        assert carpack.installed_directory(store) is None

    def test_a_registry_that_cannot_be_read_is_warned_of_and_has_no_cars(self, store, caplog):
        registries = os.path.join(store.root, packstore.REGISTRIES)
        os.makedirs(registries)
        with open(os.path.join(registries, 'broken.json'), 'w', encoding='utf-8') as handle:
            handle.write('{')
        with caplog.at_level(logging.WARNING, logger=carpack.log.name):
            assert carpack.installed_directory(store) is None
        assert 'cannot be read' in caplog.text

    def test_the_default_store_is_the_blender_vehicles_one_in_the_users_data_directory(self, tmp_path, monkeypatch):
        monkeypatch.setenv('XDG_CONFIG_HOME', str(tmp_path / 'config'))
        monkeypatch.setenv('APPDATA', str(tmp_path / 'config'))
        monkeypatch.delenv(packstore.CONTENT_OVERRIDE, raising=False)
        assert carpack.installed_directory() is None
        here = ContentStore(carpack.PACK_APPLICATION)
        assert here.root == os.path.join(str(tmp_path / 'config'), carpack.PACK_APPLICATION, packstore.CONTENT)
        dist, entry = build_pack(tmp_path)
        declare(here, entry)
        where = install(here, dist, entry)
        assert carpack.installed_directory() == where


class TestWhichCarsAreDrawn:
    def test_the_installed_pack_is_the_default_and_is_logged(self, store, installed, caplog):
        with caplog.at_level(logging.INFO, logger=carpack.log.name):
            models = carpack.models_for(store=store)
        assert models is not None and str(models.directory) == installed
        assert sorted(models.paths) == ['coupe50', 'wagon79']
        assert 'cars: modelled, from the %s content pack in %s' % (carpack.PACK_KEY, installed) in caplog.text

    def test_no_pack_means_procedural_cars_and_the_log_says_how_to_get_the_pack(self, store, caplog):
        with caplog.at_level(logging.INFO, logger=carpack.log.name):
            assert carpack.models_for(store=store) is None
        assert 'cars: procedural' in caplog.text and 'release-assets.py --install' in caplog.text

    def test_procedural_cars_can_be_asked_for_where_the_pack_is_installed(self, store, installed, caplog):
        with caplog.at_level(logging.INFO, logger=carpack.log.name):
            assert carpack.models_for(procedural=True, store=store) is None
        assert 'cars: procedural, as asked' in caplog.text

    def test_a_directory_is_read_in_place_of_the_installed_pack(self, tmp_path, store, installed, caplog):
        write_car(tmp_path / 'mine', 'cargovan75')
        with caplog.at_level(logging.INFO, logger=carpack.log.name):
            models = carpack.models_for(str(tmp_path / 'mine'), store=store)
        assert models is not None and list(models.paths) == ['cargovan75']
        assert 'cars: modelled, from the files in %s' % (tmp_path / 'mine') in caplog.text

    def test_a_directory_with_no_car_in_it_is_refused(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            carpack.models_for(str(tmp_path))

    def test_an_installed_pack_holding_none_of_the_scenes_models_is_procedural_and_warned_of(self, tmp_path, store, caplog):
        staged = tmp_path / 'staged'
        (staged / 'hovercraft').mkdir(parents=True)
        (staged / 'hovercraft' / 'hovercraft.glb').write_bytes(b'glTF')
        dist = tmp_path / 'dist'
        dist.mkdir()
        built = archive.write(str(staged), str(dist / ARCHIVE))
        (tmp_path / 'unused').mkdir()
        _dist, entry = build_pack(tmp_path / 'unused')
        entry.update(sha256=archive.digest(built), marker='hovercraft/hovercraft.glb')
        declare(store, entry)
        install(store, dist, entry)
        with caplog.at_level(logging.INFO, logger=carpack.log.name):
            assert carpack.models_for(store=store) is None
        assert 'no car model found' in caplog.text

    def test_every_kind_the_scenes_place_has_a_model_among_those_the_pack_ships(self):
        shipped = set(PREFIXES)
        assert all(shipped.intersection(models) for kind, models in gltfcars.BODIES.items())


class TestTheCommandLine:
    @pytest.mark.parametrize('module', ['main', 'bridge_main'])
    def test_cars_and_procedural_cars_exclude_each_other(self, module, capsys):
        from importlib import import_module

        parse = import_module('openglcontext_raytrace_demo.%s' % module).arguments
        assert parse([]).cars is None and parse([]).procedural_cars is False
        assert parse(['--cars', 'here']).cars == 'here'
        assert parse(['--procedural-cars']).procedural_cars is True
        with pytest.raises(SystemExit):
            parse(['--cars', 'here', '--procedural-cars'])
        assert 'not allowed with' in capsys.readouterr().err

    def test_the_scenes_models_are_chosen_by_the_options(self, tmp_path, store, installed):
        assert showcase_main.car_models(None, True) is None
        write_car(tmp_path / 'mine', 'coupe50')
        models = showcase_main.car_models(str(tmp_path / 'mine'))
        assert models is not None and models.directory == tmp_path / 'mine'
