"""Street furniture and clutter, re-exported from the modules that build them: lamps, pumps, furniture, shop and bikes."""
from __future__ import annotations

from openglcontext_raytrace_demo.assets.bikes import bicycle, motorbike
from openglcontext_raytrace_demo.assets.furniture import (
    air_conditioner_unit,
    bench,
    bollard,
    bus_shelter,
    dumpster,
    fire_hydrant,
    pallet_stack,
    road_sign,
    traffic_cone,
    trash_can,
    tyre_stack,
)
from openglcontext_raytrace_demo.assets.lamps import cable_span, pole_with_wires, security_floodlight, street_lamp, traffic_light
from openglcontext_raytrace_demo.assets.pumps import gas_pump, newspaper_box, vending_machine
from openglcontext_raytrace_demo.assets.shop import shop_window

__all__ = [
    'air_conditioner_unit', 'bench', 'bicycle', 'bollard', 'bus_shelter', 'cable_span', 'dumpster', 'fire_hydrant', 'gas_pump',
    'motorbike', 'newspaper_box', 'pallet_stack', 'pole_with_wires', 'road_sign', 'security_floodlight', 'shop_window',
    'street_lamp', 'traffic_cone', 'traffic_light', 'trash_can', 'tyre_stack', 'vending_machine',
]
