"""What the scenes make at start-up is made once and read from the user's cache directory after that."""
from __future__ import annotations

import functools
import os

import numpy as np
import pytest
from OpenGLContext import diskcache

from openglcontext_raytrace_demo import ground, textures
from openglcontext_raytrace_demo.assets import kit, materials
from openglcontext_raytrace_demo.materials import Materials


@pytest.fixture(autouse=True)
def private_cache(tmp_path, monkeypatch):
    monkeypatch.setenv('XDG_CACHE_HOME', str(tmp_path))
    monkeypatch.setattr(diskcache, '_DEFAULTS', {})
    monkeypatch.setattr(kit, '_TEMPLATES', {})
    monkeypatch.setattr(materials, '_ENTRIES', dict(materials._ENTRIES))
    yield
    diskcache.enable()


def builder(size=1.0, light=3.0):
    made = kit.Builder('probe')
    made.add('chrome', kit.box((size, 1, 1)), kit.box((1, 1, 1)), matrix=kit.trs((0, 1, 0)))
    wheel = made.child('wheel', (2, 0, 0), (0, 1, 0, 0.5))
    wheel.add('rubber', kit.box((1, 1, 1)))
    wheel.light('SpotLight', 'lamp', location=(0, 1, 0), color=(1.0, 0.5, 0.25), intensity=light)
    made.wheel_names.append('wheel')
    return made


def forget_what_this_run_made():
    kit._TEMPLATES.clear()


class TestATemplateOnDisk:
    def test_a_template_read_back_is_the_template_that_was_made(self):
        fresh = kit.cached(('probe', 1.0), lambda: builder()).instance(light_scale=2.0)
        forget_what_this_run_made()
        stored = kit.cached(('probe', 1.0), lambda: pytest.fail('made again')).instance(light_scale=2.0)
        assert stored.triangles == fresh.triangles
        assert np.array_equal(stored.bounds, fresh.bounds)
        assert stored.material_names == fresh.material_names
        assert [type(child).__name__ for child in stored.children] == [type(child).__name__ for child in fresh.children]
        assert stored.lights[0].intensity == fresh.lights[0].intensity == 6.0
        assert tuple(stored.lights[0].color) == tuple(fresh.lights[0].color) == (1.0, 0.5, 0.25)
        assert stored.named['wheel'].rotation[3] == fresh.named['wheel'].rotation[3] == 0.5
        assert [wheel.translation[0] for wheel in stored.wheels] == [2.0]
        for node, expected in zip(stored.children, fresh.children, strict=True):
            geometry = getattr(node, 'geometry', None)
            if geometry is not None:
                assert np.array_equal(geometry.positions, expected.geometry.positions)
                assert np.array_equal(geometry.indices, expected.geometry.indices)

    def test_the_second_run_does_not_make_it(self):
        made = []
        kit.cached(('probe', 2.0), lambda: made.append(1) or builder())
        forget_what_this_run_made()
        kit.cached(('probe', 2.0), lambda: made.append(1) or builder())
        assert made == [1]

    def test_each_part_of_the_key_is_part_of_the_name(self):
        made = []
        for key in (('probe', 3.0), ('probe', 3.5), ('other', 3.0), 'probe'):
            kit.cached(key, lambda: made.append(1) or builder())
        assert len(made) == 4

    def test_a_key_that_cannot_be_named_keeps_the_template_in_this_run_only(self):
        made = []
        key = ('probe', object())
        kit.cached(key, lambda: made.append(1) or builder())
        kit.cached(key, lambda: made.append(1) or builder())
        assert made == [1]
        forget_what_this_run_made()
        kit.cached(key, lambda: made.append(1) or builder())
        assert made == [1, 1]

    def test_a_light_given_as_an_array_comes_back_with_its_numbers(self):
        made = builder()
        made.light('PointLight', 'bulb', location=np.array([0.0, 2.5, 1.0], 'f4'), intensity=np.float32(4.0))
        kit.cached(('array light', 1), lambda: made)
        forget_what_this_run_made()
        stored = kit.cached(('array light', 1), lambda: pytest.fail('made again')).instance()
        assert tuple(stored.named['bulb'].location) == (0.0, 2.5, 1.0)
        assert stored.named['bulb'].intensity == 4.0

    def test_a_template_whose_making_registers_its_material_is_not_stored(self):
        made = []

        def make():
            made.append(1)
            materials.register('probe:fur', lambda: materials.material('chrome'))
            return kit.Builder('furry').add('probe:fur', kit.box((1, 1, 1)))
        kit.cached(('furry', 1), make)
        directory = diskcache.default('showcase-templates').directory
        assert not os.path.isdir(directory) or os.listdir(directory) == []
        forget_what_this_run_made()
        del materials._ENTRIES['probe:fur']
        kit.cached(('furry', 1), make)
        assert made == [1, 1]

    def test_a_damaged_entry_is_made_again(self):
        kit.cached(('probe', 4.0), builder)
        forget_what_this_run_made()
        cache = diskcache.default('showcase-templates')
        for name in os.listdir(cache.directory):
            with open(os.path.join(cache.directory, name), 'r+b') as target:
                target.truncate(30)
        made = []
        kit.cached(('probe', 4.0), lambda: made.append(1) or builder())
        assert made == [1]

    def test_a_cache_that_keeps_nothing_makes_it_every_run(self):
        diskcache.disable()
        made = []
        for _ in range(2):
            forget_what_this_run_made()
            kit.cached(('probe', 5.0), lambda: made.append(1) or builder())
        assert made == [1, 1]


class TestTheGround:
    def counted(self, monkeypatch):
        calls = []
        for name in ('concrete_apron', 'asphalt_road', 'concrete_plain'):
            original = getattr(textures, name)

            @functools.wraps(original)
            def counting(*args, _original=original, **kwargs):
                calls.append(_original.__name__)
                return _original(*args, **kwargs)
            monkeypatch.setattr(textures, name, counting)
        return calls

    def test_a_second_ground_makes_none_of_its_maps(self, monkeypatch):
        calls = self.counted(monkeypatch)
        first = ground.Ground(Materials(), 0.3)
        assert calls.count('concrete_apron') > 3 and calls.count('asphalt_road') >= 1
        calls.clear()
        second = ground.Ground(Materials(), 0.3)
        assert calls == []
        assert len(second.nodes) == len(first.nodes)

    def test_the_resolution_is_part_of_what_is_stored(self, monkeypatch):
        calls = self.counted(monkeypatch)
        ground.Ground(Materials(), 0.3)
        calls.clear()
        ground.Ground(Materials(), 0.35)
        assert calls.count('concrete_apron') > 3


class TestTheSkylinesDistrict:
    """The blocks between the site and the towers, kept as geometry."""

    @staticmethod
    def skyline(seed=2, **named):
        from openglcontext_raytrace_demo import skyline
        return skyline.Skyline(Materials(), 0.25, seed=seed, count=2, **named)

    @staticmethod
    def blocks_built(monkeypatch):
        from openglcontext_raytrace_demo import skyline
        calls = []
        original = skyline.Skyline.add_block

        def counting(self, *args, **kwargs):
            calls.append(1)
            return original(self, *args, **kwargs)
        monkeypatch.setattr(skyline.Skyline, 'add_block', counting)
        return calls

    def test_a_second_skyline_builds_no_blocks_and_has_the_same_geometry(self, monkeypatch):
        calls = self.blocks_built(monkeypatch)
        first = self.skyline()
        built = len(calls)
        second = self.skyline()
        assert built > 100 and len(calls) == built
        assert first._kits.keys() == second._kits.keys()
        for key, stored in first._kits.items():
            made, read = stored.geometries(), second._kits[key].geometries()
            assert made.keys() == read.keys()
            for role in made:
                for field in made[role]._fields:
                    assert np.array_equal(getattr(made[role], field), getattr(read[role], field)), (key, role, field)
        assert len(first.nodes) == len(second.nodes)
        assert len(first.chains) == len(second.chains)

    @pytest.mark.parametrize('named', [{'seed': 3}, {'midrise': False}])
    def test_another_seed_or_plan_builds_its_blocks(self, monkeypatch, named):
        self.skyline()
        calls = self.blocks_built(monkeypatch)
        self.skyline(**named)
        assert len(calls) > 100

    def test_a_damaged_entry_builds_the_blocks_again(self, monkeypatch):
        self.skyline()
        cache = diskcache.default('showcase-skyline')
        for name in os.listdir(cache.directory):
            with open(os.path.join(cache.directory, name), 'r+b') as target:
                target.truncate(30)
        calls = self.blocks_built(monkeypatch)
        self.skyline()
        assert len(calls) > 100


class TestTheDrainsBars:
    def test_the_bars_are_the_blocks_one_at_a_time_would_make(self):
        from OpenGLContext.scenegraph import surfaces

        from openglcontext_raytrace_demo import layout

        floors, bars, rails = ground.drain_grate(-3.0, 3.0, 4.2)
        merged = surfaces.merge(bars)
        pieces = []
        segments = 3
        for i in range(segments):
            a, b = -3.0 + 6.0 * i / segments, -3.0 + 6.0 * (i + 1) / segments
            y = layout.ground_height((a + b) / 2.0, 4.2)
            for k in range(int((b - a) / 0.045)):
                pieces.append(surfaces.moved(surfaces.block((0.012, 0.016, 0.3)), (a + (k + 0.5) * 0.045, y + 0.016, 4.2)))
        want = surfaces.merge(pieces)
        for field in want._fields:
            assert np.allclose(getattr(merged, field), getattr(want, field), atol=1e-5), field


class TestLetteredRecipes:
    def test_a_face_of_another_size_or_date_is_another_key(self, tmp_path):
        from openglcontext_raytrace_demo import recipes, textures

        first = tmp_path / 'a.ttf'
        first.write_bytes(next(iter(_any_font_bytes())))
        one = recipes.lettered_recipe(textures.painted_sign, ['A'], font=str(first)).key()
        assert one == recipes.lettered_recipe(textures.painted_sign, ['A'], font=str(first)).key()
        first.write_bytes(first.read_bytes() + b'\0')
        assert recipes.lettered_recipe(textures.painted_sign, ['A'], font=str(first)).key() != one

    def test_other_lettering_is_another_key(self):
        from openglcontext_raytrace_demo import recipes, textures

        assert recipes.lettered_recipe(textures.painted_sign, ['A']).key() != recipes.lettered_recipe(textures.painted_sign, ['B']).key()


def _any_font_bytes():
    from OpenGLContext.scenegraph import lettering

    yield lettering.find_font().read_bytes()


class TestTheClipsAFigureBuilds:
    def test_every_clip_the_scene_plays_is_built(self):
        import re
        from pathlib import Path

        from openglcontext_raytrace_demo.assets import people

        source = Path(people.__file__).parent
        named = {match for path in source.glob('*.py') for match in re.findall(r"'([A-Za-z]+_Loop)'", path.read_text())}
        assert named
        assert named <= people.CLIP_NAMES
