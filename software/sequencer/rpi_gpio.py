#!/usr/bin/env python3
"""Optocoupler shutter trigger via Raspberry Pi GPIO (gpiozero).

The GPIO drives the LED of a PC817 / LTV-817 optocoupler (DIP-4: pin 1 LED
anode, pin 2 LED cathode, pin 4 collector, pin 3 emitter) through a series
resistor. A 4N35 is a DIP-6 with a different pinout (pin 5 collector, pin 4
emitter, pin 3 not connected); see electronics/shutter_trigger.md. Logical "on" means the isolated contact is closed (shutter release
asserted). With active_low=True the GPIO sinks the LED current instead.

Safety: the pin is initialised in the released state, and close() always
releases it, so the Canon New F-1 is not left stuck in Bulb.

SPDX-License-Identifier: MIT
Copyright (c) 2026 Vladimir Rumanko / BLUEGEM
"""

from __future__ import annotations

import time

DEFAULT_PIN = 17  # BCM 17 = physical pin 11


class GPIOError(RuntimeError):
    pass


class StubOutputDevice:
    """Minimal output-device stub for tests on machines without gpiozero.

    Records logical on/off transitions in history.
    """

    def __init__(self, pin: int, active_high: bool = True, initial_value: bool = False):
        self.pin = pin
        self.active_high = active_high
        self.value = bool(initial_value)
        self.closed = False
        self.history: list[bool] = [self.value]

    def on(self) -> None:
        self.value = True
        self.history.append(True)

    def off(self) -> None:
        self.value = False
        self.history.append(False)

    def close(self) -> None:
        self.off()
        self.closed = True


def make_mock_factory():
    """Return a gpiozero MockFactory, or None if gpiozero is unavailable."""
    try:
        from gpiozero.pins.mock import MockFactory
    except ImportError:
        return None
    return MockFactory()


class RPiGPIOShutter:
    """Shutter release output through an optocoupler."""

    def __init__(self, pin: int = DEFAULT_PIN, active_low: bool = False,
                 pin_factory=None, device_factory=None):
        """
        pin_factory: optional gpiozero pin factory (e.g. MockFactory) for tests.
        device_factory: optional callable(pin, active_high, initial_value) -> device
                        with on()/off()/close(); overrides gpiozero entirely.
        """
        self.pin = pin
        self.active_low = active_low
        self.closed = False
        if device_factory is not None:
            self.dev = device_factory(pin, not active_low, False)
        else:
            try:
                from gpiozero import DigitalOutputDevice
            except ImportError as exc:
                raise GPIOError(
                    "gpiozero is not installed; install Raspberry Pi requirements with "
                    "'pip install -r software/requirements-rpi.txt'") from exc
            try:
                self.dev = DigitalOutputDevice(pin, active_high=not active_low,
                                               initial_value=False, pin_factory=pin_factory)
            except Exception as exc:
                raise GPIOError(f"cannot initialise GPIO BCM {pin}: {exc}") from exc
        # Safe initial state: release contact open.
        self.dev.off()

    @property
    def is_asserted(self) -> bool:
        if self.closed:
            return False
        return bool(self.dev.value)

    def shutter_open(self) -> None:
        """Assert the release (contact closed)."""
        if self.closed:
            raise GPIOError("shutter GPIO already closed")
        self.dev.on()

    def shutter_close(self) -> None:
        """Release the shutter (contact open). Safe to call repeatedly."""
        try:
            self.dev.off()
        except Exception:
            pass

    def shutter_trigger(self, pulse_ms: int) -> None:
        """Momentary release pulse."""
        self.shutter_open()
        try:
            if pulse_ms > 0:
                time.sleep(pulse_ms / 1000.0)
        finally:
            self.shutter_close()

    def close(self) -> None:
        if self.closed:
            return
        self.shutter_close()
        try:
            self.dev.close()
        except Exception:
            pass
        self.closed = True

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False
