"""Offline tests for connection handling; stdlib only, HA and pymodbus are stubbed.

Run from the repository root: python3 -m unittest discover -s tests -v
"""
import asyncio
import importlib.util
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1] / "custom_components" / "siemens_logo_modbus"


class CoordinatorStub:
    def __class_getitem__(cls, item):
        return cls

    def __init__(self, hass, *args, **kwargs):
        self.hass = hass
        self.base_shutdowns = 0
        self.refreshes = 0

    async def async_shutdown(self):
        self.base_shutdowns += 1

    async def async_request_refresh(self):
        self.refreshes += 1


class UpdateFailed(Exception):
    pass


class FakeClient:
    """In-memory Logo coils behind the pymodbus client interface."""

    reachable = True

    def __init__(self, **kwargs):
        self.connected = False
        self.connects = 0
        self.coils = {}
        self.writes = []

    async def connect(self):
        self.connects += 1
        self.connected = self.reachable
        return self.connected

    def close(self):
        self.connected = False

    async def write_coil(self, address, value, **kwargs):
        if not self.connected:
            raise ConnectionError("not connected")
        await asyncio.sleep(0)
        self.coils[address] = value
        self.writes.append((address, value))
        return SimpleNamespace(isError=lambda: False)


def load_coordinator():
    stubs = {}
    for name, attributes in {
        "homeassistant.core": {"HomeAssistant": object},
        "homeassistant.helpers.update_coordinator": {
            "DataUpdateCoordinator": CoordinatorStub, "UpdateFailed": UpdateFailed,
        },
        "pymodbus": {},
        "pymodbus.client": {"AsyncModbusTcpClient": FakeClient},
        "pymodbus.client.mixin": {
            "ModbusClientMixin": type(
                "Mixin", (), {"read_discrete_inputs": lambda self, address, device_id=1: None}
            ),
        },
        "pymodbus.exceptions": {"ModbusException": type("ModbusException", (Exception,), {})},
    }.items():
        stubs[name] = ModuleType(name)
        stubs[name].__dict__.update(attributes)
    package = ModuleType("logo_test")
    package.__path__ = [str(ROOT)]
    stubs["logo_test"] = package
    with patch.dict(sys.modules, stubs):
        for name in ("const", "coordinator"):
            spec = importlib.util.spec_from_file_location(f"logo_test.{name}", ROOT / f"{name}.py")
            module = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = module
            spec.loader.exec_module(module)
    return module


logo = load_coordinator()
M10_TO_M14 = range(8265, 8270)


class ShutdownTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        hass = SimpleNamespace(async_create_task=lambda coro: asyncio.create_task(coro))
        self.subject = logo.SiemensLogoCoordinator(hass, {
            "host": "logo", "port": 510, "refresh_interval": 2, "input_count": 1, "output_count": 1,
        })
        self.client = self.subject._client

    def selector_bits(self):
        return [self.client.coils[address] for address in M10_TO_M14]

    async def test_shutdown_closes_connection_and_blocks_reconnect(self):
        await self.subject.async_write_coil(8192, True)
        await self.subject.async_shutdown()
        await self.subject.async_shutdown()
        self.assertFalse(self.client.connected)
        self.assertEqual(self.subject.base_shutdowns, 2)
        with self.assertRaises(UpdateFailed):
            await self.subject.async_write_coil(8192, False)
        self.assertEqual(self.client.connects, 1)

    async def test_shutdown_resets_selector_at_once_before_closing(self):
        await self.subject.async_write_m_selector(21)
        self.assertEqual(self.selector_bits(), [True, False, True, False, True])
        async with asyncio.timeout(0.5):  # well under the normal 1 s delay
            await self.subject.async_shutdown()
        self.assertEqual(self.selector_bits(), [False] * 5)
        self.assertFalse(self.client.connected)

    async def test_shutdown_during_reset_lets_it_finish(self):
        with patch.object(logo, "M_SELECTOR_RESET_S", 0.01):
            await self.subject.async_write_m_selector(31)
            while len(self.client.writes) < 7:  # five set, two already reset
                await asyncio.sleep(0)
            await self.subject.async_shutdown()
        self.assertEqual(self.selector_bits(), [False] * 5)
        self.assertEqual(len(self.client.writes), 10)

    async def test_selector_still_resets_after_delay(self):
        with patch.object(logo, "M_SELECTOR_RESET_S", 0.05):
            await self.subject.async_write_m_selector(31)
            await asyncio.sleep(0.01)
            self.assertEqual(self.selector_bits(), [True] * 5)
            await self.subject._m_selector_reset_task
        self.assertEqual(self.selector_bits(), [False] * 5)
        self.assertEqual(self.subject.refreshes, 2)
        self.assertTrue(self.client.connected)

    async def test_shutdown_with_unreachable_logo_still_completes(self):
        await self.subject.async_write_m_selector(1)
        self.client.connected = self.client.reachable = False
        with self.assertLogs(logo.__name__, level="WARNING"):
            await self.subject.async_shutdown()
        self.assertFalse(self.client.connected)


if __name__ == "__main__":
    unittest.main()
