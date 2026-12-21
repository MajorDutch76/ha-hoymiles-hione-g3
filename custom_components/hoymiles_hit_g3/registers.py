"""A bounded FC04 map adapted for HiOne G3 from the HIT-G3 integration.

Addresses are zero based. Multiword values are high word first, big endian.
Divisors are protocol divisors, not Home Assistant YAML multipliers.
Legacy total-power placeholders (26, 45, 73, 77, 87, 91) are never exposed.
"""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Register:
    """One physical input register value and its presentation metadata."""

    key: str
    name: str
    address: int
    dtype: str = "U16"
    divisor: int = 1
    unit: str | None = None
    device_class: str | None = None
    group: str = "core"
    diagnostic: bool = False
    enabled: bool = True
    minimum: float | None = None
    maximum: float | None = None

    @property
    def words(self) -> int:
        return 2 if self.dtype in ("I32", "U32", "H32") else 1


# Two reference module blocks verified on HiOne-20T-G3 over FC04.
# Do not assume these cover the entire battery on other firmware/topologies.
CELL_MODULE_BASES = (22235, 22535)

REGISTERS = (
    Register("operating_state", "Operating state", 0, maximum=6),
    Register("dsp_firmware", "Power DSP firmware", 1, diagnostic=True),
    Register("drm_mode", "DRM mode", 1060, diagnostic=True),
    Register("software_fault", "Software fault code", 19, "H32", diagnostic=True),
    Register("hardware_fault", "Hardware fault code", 21, "H32", diagnostic=True),
    *(
        register
        for string in range(1, 5)
        for register in (
            Register(
                f"pv{string}_voltage",
                f"PV{string} voltage",
                27 + (string - 1) * 3,
                divisor=10,
                unit="V",
                device_class="voltage",
                minimum=0,
                maximum=1200,
            ),
            Register(
                f"pv{string}_current",
                f"PV{string} current",
                28 + (string - 1) * 3,
                "I16",
                100,
                "A",
                "current",
                minimum=-1,
                maximum=100,
            ),
            Register(
                f"pv{string}_power",
                f"PV{string} power",
                29 + (string - 1) * 3,
                unit="W",
                device_class="power",
                minimum=0,
                maximum=40000,
            ),
        )
    ),
    Register(
        "battery_voltage",
        "Battery voltage",
        46,
        divisor=10,
        unit="V",
        device_class="voltage",
        group="battery",
        minimum=0,
        maximum=100,
    ),
    Register(
        "battery_current",
        "Battery current",
        48,
        "I32",
        100,
        "A",
        "current",
        group="battery",
        minimum=-1000,
        maximum=1000,
    ),
    Register(
        "battery_power",
        "Battery power",
        50,
        "I32",
        unit="W",
        device_class="power",
        group="battery",
        minimum=-60000,
        maximum=60000,
    ),
    Register(
        "dc_bus_voltage",
        "DC bus voltage",
        60,
        divisor=10,
        unit="V",
        device_class="voltage",
        diagnostic=True,
        minimum=0,
        maximum=1500,
    ),
    Register(
        "grid_frequency",
        "Grid frequency",
        66,
        divisor=100,
        unit="Hz",
        device_class="frequency",
        minimum=0,
        maximum=70,
    ),
    *(
        register
        for index, phase in enumerate(("a", "b", "c"))
        for register in (
            Register(
                f"inverter_voltage_{phase}",
                f"Inverter phase {phase.upper()} voltage",
                67 + index,
                divisor=10,
                unit="V",
                device_class="voltage",
                minimum=0,
                maximum=350,
            ),
            Register(
                f"inverter_current_{phase}",
                f"Inverter phase {phase.upper()} current",
                70 + index,
                "I16",
                100,
                "A",
                "current",
                minimum=-200,
                maximum=200,
            ),
            Register(
                f"inverter_power_{phase}",
                f"Inverter phase {phase.upper()} power",
                74 + index,
                "I16",
                unit="W",
                device_class="power",
            ),
            Register(
                f"inverter_reactive_power_{phase}",
                f"Inverter phase {phase.upper()} reactive power",
                78 + index,
                "I16",
                unit="var",
                device_class="reactive_power",
            ),
            Register(
                f"eps_voltage_{phase}",
                f"EPS phase {phase.upper()} voltage",
                81 + index,
                divisor=10,
                unit="V",
                device_class="voltage",
                minimum=0,
                maximum=350,
            ),
            Register(
                f"eps_current_{phase}",
                f"EPS phase {phase.upper()} current",
                84 + index,
                "I16",
                100,
                "A",
                "current",
                minimum=-200,
                maximum=200,
            ),
            Register(
                f"eps_power_{phase}",
                f"EPS phase {phase.upper()} power",
                92 + index,
                "I16",
                unit="W",
                device_class="power",
            ),
        )
    ),
    Register(
        "inverter_temperature",
        "Inverter heatsink temperature",
        113,
        "I16",
        unit="°C",
        device_class="temperature",
        group="temperature",
        minimum=-40,
        maximum=150,
    ),
    Register(
        "battery_heatsink_temperature",
        "Battery heatsink temperature",
        114,
        "I16",
        unit="°C",
        device_class="temperature",
        group="temperature",
        minimum=-40,
        maximum=150,
    ),
    Register(
        "internal_temperature",
        "Internal temperature",
        115,
        "I16",
        unit="°C",
        device_class="temperature",
        group="temperature",
        minimum=-40,
        maximum=150,
    ),
    Register(
        "reported_pv_power",
        "Reported PV power",
        190,
        "U32",
        unit="W",
        device_class="power",
        group="pv_total",
        diagnostic=True,
        maximum=40000,
    ),
    Register(
        "battery_max_charge_current",
        "Battery max charge current",
        1028,
        divisor=100,
        unit="A",
        device_class="current",
        group="battery",
        diagnostic=True,
    ),
    Register(
        "battery_charge_cutoff_voltage",
        "Battery charge cutoff voltage",
        1026,
        divisor=10,
        unit="V",
        device_class="voltage",
        group="battery",
        diagnostic=True,
    ),
    Register(
        "battery_discharge_cutoff_voltage",
        "Battery discharge cutoff voltage",
        1027,
        divisor=10,
        unit="V",
        device_class="voltage",
        group="battery",
        diagnostic=True,
    ),
    Register(
        "battery_max_discharge_current",
        "Battery max discharge current",
        1029,
        divisor=100,
        unit="A",
        device_class="current",
        group="battery",
        diagnostic=True,
    ),
    Register("bms_connected", "BMS connection", 1022, group="battery", maximum=1),
    Register("battery_fault_code", "BMS fault code", 1023, group="battery", diagnostic=True),
    Register(
        "battery_capacity",
        "Battery capacity",
        1024,
        divisor=10,
        unit="kWh",
        group="battery",
        minimum=0,
        maximum=500,
    ),
    Register(
        "battery_soc",
        "Battery state of charge",
        1025,
        unit="%",
        device_class="battery",
        group="battery",
        minimum=0,
        maximum=100,
    ),
    # HiOne G3 extended BMS block, observed over FC04 on HiOne-20T-G3.
    Register(
        "battery_soh",
        "Battery state of health",
        1910,
        unit="%",
        group="battery_extended",
        diagnostic=True,
        minimum=0,
        maximum=100,
    ),
    # App battery overview, observed with two modules on HiOne-20T-G3.
    # These are distinct from the documented 1028/1029 limit words.
    Register(
        "battery_bms_reported_max_charge_current",
        "BMS reported maximum charge current",
        1916,
        divisor=10,
        unit="A",
        device_class="current",
        group="battery_extended",
        diagnostic=True,
        maximum=3276.6,
    ),
    Register(
        "battery_bms_reported_max_discharge_current",
        "BMS reported maximum discharge current",
        1917,
        divisor=10,
        unit="A",
        device_class="current",
        group="battery_extended",
        diagnostic=True,
        maximum=3276.6,
    ),
    Register(
        "battery_cell_max_temperature",
        "Battery maximum cell temperature",
        1922,
        "I16",
        10,
        "°C",
        "temperature",
        group="battery_extended",
        diagnostic=True,
        minimum=-40,
        maximum=100,
    ),
    Register(
        "battery_cell_min_temperature",
        "Battery minimum cell temperature",
        1923,
        "I16",
        10,
        "°C",
        "temperature",
        group="battery_extended",
        diagnostic=True,
        minimum=-40,
        maximum=100,
    ),
    *(
        register
        for module, base in enumerate(CELL_MODULE_BASES, 1)
        for cell in range(1, 9)
        for register in (
            Register(
                f"battery_module_{module}_cell_{cell}_voltage",
                f"Battery module {module} cell {cell} voltage",
                base + cell - 1,
                divisor=1000,
                unit="V",
                device_class="voltage",
                group="battery_cells",
                diagnostic=True,
                enabled=False,
                minimum=1,
                maximum=5,
            ),
            Register(
                f"battery_module_{module}_cell_{cell}_temperature",
                f"Battery module {module} cell {cell} temperature",
                base + cell + 7,
                "I16",
                10,
                "°C",
                "temperature",
                group="battery_cells",
                diagnostic=True,
                enabled=False,
                minimum=-40,
                maximum=100,
            ),
        )
    ),
    Register(
        "load_from_pv_total",
        "Load energy from PV total",
        2064,
        "I32",
        10,
        "kWh",
        "energy",
        group="energy",
        minimum=0,
    ),
    Register(
        "load_from_battery_total",
        "Load energy from battery total",
        2066,
        "I32",
        10,
        "kWh",
        "energy",
        group="energy",
        minimum=0,
    ),
    Register(
        "load_from_grid_total",
        "Load energy from grid total",
        2068,
        "I32",
        10,
        "kWh",
        "energy",
        group="energy",
        minimum=0,
    ),
    Register("grid_meter_connected", "Grid meter connection", 1046, group="meter", maximum=1),
    *(
        Register(
            f"grid_power_{phase}",
            f"Grid phase {phase.upper()} power",
            1078 + index * 2,
            "I32",
            unit="W",
            device_class="power",
            group="meter",
            minimum=-200000,
            maximum=200000,
        )
        for index, phase in enumerate(("a", "b", "c"))
    ),
    *(
        Register(key, name, address, "U32", 10, "kWh", "energy", group="energy")
        for key, name, address in (
            ("pv_energy", "PV energy", 2000),
            ("pv1_energy", "PV1 energy", 2002),
            ("pv2_energy", "PV2 energy", 2004),
            ("pv3_energy", "PV3 energy", 2006),
            ("pv4_energy", "PV4 energy", 2008),
            ("battery_charge_energy", "Battery charge energy", 2028),
            ("battery_discharge_energy", "Battery discharge energy", 2030),
            ("grid_import_energy", "Grid import energy", 2040),
            ("grid_export_energy", "Grid export energy", 2048),
            ("load_energy", "Load energy", 2056),
        )
    ),
    *(
        Register(key, name, address, divisor=10, unit="kWh", device_class="energy", group="daily")
        for key, name, address in (
            ("pv_energy_today", "PV energy today", 2100),
            ("battery_charge_energy_today", "Battery charge energy today", 2114),
            ("battery_discharge_energy_today", "Battery discharge energy today", 2115),
            ("grid_import_energy_today", "Grid import energy today", 2120),
            ("grid_export_energy_today", "Grid export energy today", 2124),
            ("load_energy_today", "Load energy today", 2128),
            ("load_from_pv_today", "Load energy from PV today", 2132),
            ("load_from_battery_today", "Load energy from battery today", 2133),
            ("load_from_grid_today", "Load energy from grid today", 2134),
        )
    ),
    Register(
        "reported_load_power",
        "Reported load power",
        2169,
        "I16",
        unit="W",
        device_class="power",
        group="load",
        enabled=False,
        minimum=0,
    ),
)

# Fixed, small ranges known to respond on the reference installation. Do not scan
# the gap between the low telemetry addresses and the energy block.
READ_BLOCKS = (
    ("core", 0, 100),
    ("temperature", 113, 3),
    ("pv_total", 190, 2),
    ("battery", 1021, 9),
    ("meter", 1046, 1),
    ("diagnostic", 1060, 1),
    ("meter", 1078, 6),
    ("energy", 2000, 58),
    ("energy", 2064, 8),
    ("daily", 2100, 36),
    ("load", 2169, 1),
    # Last and optional: an unsupported extended block cannot invalidate core data.
    ("battery_extended", 1900, 24),
    *(("battery_cells", base, 16) for base in CELL_MODULE_BASES),
)


def decode_register(raw: dict[int, int], register: Register) -> int | float | str | None:
    """Decode signed values before applying scaling; reject incomplete/invalid data."""
    words = [raw.get(register.address + index) for index in range(register.words)]
    if any(word is None for word in words):
        return None
    value = 0
    for word in words:
        value = (value << 16) | word
    bits = register.words * 16
    if register.dtype.startswith("I") and value & (1 << (bits - 1)):
        value -= 1 << bits
    if register.dtype == "H32":
        return f"0x{value:08X}"
    scaled = value / register.divisor if register.divisor != 1 else value
    if register.minimum is not None and scaled < register.minimum:
        return None
    if register.maximum is not None and scaled > register.maximum:
        return None
    return scaled


def active_registers(
    pv_strings: int, has_battery: bool, has_grid_meter: bool
) -> tuple[Register, ...]:
    """Expose only hardware enabled in the configuration."""
    return tuple(
        reg
        for reg in REGISTERS
        if not (
            reg.key.startswith("pv") and reg.key[2:3].isdigit() and int(reg.key[2]) > pv_strings
        )
        and not (not has_battery and (reg.group == "battery" or reg.key.startswith("battery_")))
        and not (
            not has_grid_meter
            and (
                reg.group == "meter"
                or reg.key.startswith("grid_import_")
                or reg.key.startswith("grid_export_")
            )
        )
    )


def battery_diagnostic_words(raw: dict[int, int]) -> dict[str, int]:
    """Return only already-read BMS words, with no inferred meanings or identifiers."""
    return {
        str(address): raw[address]
        for start, count in ((1021, 9), (1900, 24))
        for address in range(start, start + count)
        if address in raw
    }


def decode_snapshot(
    raw: dict[int, int],
    registers: tuple[Register, ...],
    pv_strings: int,
    positive_export: bool = True,
) -> dict:
    """Build a fresh snapshot; missing parts never turn into a fabricated zero."""
    values = {reg.key: decode_register(raw, reg) for reg in registers}
    if values.get("bms_connected") != 1:
        for key in tuple(values):
            if key in {
                "battery_voltage",
                "battery_current",
                "battery_power",
                "battery_capacity",
                "battery_soc",
                "battery_fault_code",
                "battery_max_charge_current",
                "battery_max_discharge_current",
                "battery_charge_cutoff_voltage",
                "battery_discharge_cutoff_voltage",
            }:
                values[key] = None
    # A nonzero BMS voltage and valid SOC distinguish a populated extended
    # block from firmware returning zero-filled or incomplete registers.
    if (
        values.get("bms_connected") != 1
        or not 0 < raw.get(1911, 0) <= 1000
        or not 0 <= raw.get(1909, -1) <= 100
    ):
        for reg in registers:
            if reg.group == "battery_extended":
                values[reg.key] = None
    cell_min = values.get("battery_cell_min_temperature")
    cell_max = values.get("battery_cell_max_temperature")
    if cell_min is not None and cell_max is not None and cell_min > cell_max:
        values["battery_cell_min_temperature"] = None
        values["battery_cell_max_temperature"] = None
    if "battery_cell_max_temperature" in values:
        values["battery_cell_temperature_delta"] = (
            round(cell_max - cell_min, 1)
            if cell_min is not None and cell_max is not None and cell_max >= cell_min
            else None
        )
    if any(reg.group == "battery_cells" for reg in registers):
        monitored_voltages = []
        pack_voltage = values.get("battery_voltage")
        for module in range(1, len(CELL_MODULE_BASES) + 1):
            voltage_keys = [f"battery_module_{module}_cell_{cell}_voltage" for cell in range(1, 9)]
            temperature_keys = [
                f"battery_module_{module}_cell_{cell}_temperature" for cell in range(1, 9)
            ]
            voltages = [values.get(key) for key in voltage_keys]
            temperatures = [values.get(key) for key in temperature_keys]
            # Require a full recognizable module, including a cell voltage sum
            # matching the independently measured pack voltage.
            valid = (
                values.get("bms_connected") == 1
                and pack_voltage is not None
                and pack_voltage > 0
                and all(v is not None for v in voltages + temperatures)
                and abs(sum(voltages) - pack_voltage) <= 3
            )
            if valid:
                monitored_voltages.extend(voltages)
            else:
                for key in voltage_keys + temperature_keys:
                    values[key] = None
        complete = len(monitored_voltages) == 8 * len(CELL_MODULE_BASES)
        values["battery_monitored_cell_min_voltage"] = min(monitored_voltages) if complete else None
        values["battery_monitored_cell_max_voltage"] = max(monitored_voltages) if complete else None
        values["battery_monitored_cell_voltage_delta"] = (
            round((max(monitored_voltages) - min(monitored_voltages)) * 1000) if complete else None
        )
    if values.get("grid_meter_connected") != 1:
        for phase in ("a", "b", "c"):
            if f"grid_power_{phase}" in values:
                values[f"grid_power_{phase}"] = None

    def total(key: str, parts: tuple[str, ...], multiplier: int = 1) -> None:
        components = [values.get(part) for part in parts]
        values[key] = (
            sum(components) * multiplier if all(value is not None for value in components) else None
        )

    total("pv_power", tuple(f"pv{string}_power" for string in range(1, pv_strings + 1)))
    total("inverter_power", tuple(f"inverter_power_{phase}" for phase in ("a", "b", "c")))
    total(
        "inverter_reactive_power",
        tuple(f"inverter_reactive_power_{phase}" for phase in ("a", "b", "c")),
    )
    total("eps_power", tuple(f"eps_power_{phase}" for phase in ("a", "b", "c")))
    if "grid_meter_connected" in values:
        total(
            "grid_net_power",
            tuple(f"grid_power_{phase}" for phase in ("a", "b", "c")),
            -1 if positive_export else 1,
        )
        power = values["grid_net_power"]
        values["grid_import_power"] = max(power, 0) if power is not None else None
        values["grid_export_power"] = max(-power, 0) if power is not None else None
    if "battery_power" in values:
        power = values["battery_power"]
        values["battery_charge_power"] = max(-power, 0) if power is not None else None
        values["battery_discharge_power"] = max(power, 0) if power is not None else None
    return values
