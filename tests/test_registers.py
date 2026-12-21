"""Check the actual G3 differences, signs, totals and failed-read behavior."""

import pytest

from custom_components.hoymiles_hit_g3.registers import (
    READ_BLOCKS,
    REGISTERS,
    Register,
    active_registers,
    battery_diagnostic_words,
    decode_register,
    decode_snapshot,
)


def test_g3_current_power_frequency_and_unsigned_energy(raw):
    values = decode_snapshot(raw, active_registers(4, True, True), 4)
    assert values["battery_current"] == -20
    assert values["battery_power"] == -1040
    assert values["battery_charge_power"] == 1040
    assert values["battery_discharge_power"] == 0
    assert values["grid_frequency"] == 50
    assert values["pv_energy"] == 6000
    assert values["pv_power"] == 1600
    assert values["reported_pv_power"] == 1590
    assert values["inverter_power"] == 1800
    assert values["eps_power"] == 600
    assert (
        decode_register(
            {2000: 32768, 2001: 0}, next(reg for reg in REGISTERS if reg.key == "pv_energy")
        )
        == 214748364.8
    )


def test_net_grid_power_is_split_after_balancing_phases(raw):
    values = decode_snapshot(raw, active_registers(4, True, True), 4)
    assert values["grid_net_power"] == 300
    assert values["grid_import_power"] == 300
    assert values["grid_export_power"] == 0
    reverse = decode_snapshot(raw, active_registers(4, True, True), 4, positive_export=False)
    assert reverse["grid_import_power"] == 0
    assert reverse["grid_export_power"] == 300


def test_reactive_power_and_battery_limits_match_the_reference_scaling(raw):
    values = decode_snapshot(raw, active_registers(4, True, True), 4)
    assert values["drm_mode"] == 2
    assert values["inverter_reactive_power_a"] == -150
    assert values["inverter_reactive_power"] == -115
    assert values["battery_max_charge_current"] == 100
    assert values["battery_charge_cutoff_voltage"] == 56.5
    assert values["battery_discharge_cutoff_voltage"] == 44
    assert values["battery_max_discharge_current"] == 125


def test_missing_phase_does_not_make_a_false_zero(raw):
    raw.pop(1079)
    raw.pop(32)
    raw.pop(80)
    values = decode_snapshot(raw, active_registers(4, True, True), 4)
    assert values["grid_net_power"] is None
    assert values["grid_import_power"] is None
    assert values["grid_export_power"] is None
    assert values["pv_power"] is None
    assert values["inverter_power"] == 1800
    assert values["inverter_reactive_power"] is None


def test_offline_peripherals_do_not_erase_lifetime_counters(raw):
    raw[1022] = 0
    raw[1046] = 0
    values = decode_snapshot(raw, active_registers(4, True, True), 4)
    assert values["battery_power"] is None
    assert values["battery_soc"] is None
    assert values["grid_power_a"] is None
    assert values["grid_net_power"] is None
    assert values["battery_charge_energy"] == 1000
    assert values["grid_import_energy"] == 2000


def test_batteryless_two_input_system(raw):
    registers = active_registers(2, False, False)
    values = decode_snapshot(raw, registers, 2)
    assert values["pv_power"] == 800
    assert values["grid_frequency"] == 50
    assert "pv3_power" not in values
    assert "battery_power" not in values
    assert "battery_max_charge_current" not in values
    assert "bms_connected" not in values
    assert "grid_net_power" not in values


@pytest.mark.parametrize("soc", [101, 2005, 65535])
def test_invalid_soc_is_unavailable(raw, soc):
    raw[1025] = soc
    assert decode_snapshot(raw, active_registers(4, True, True), 4)["battery_soc"] is None


def test_fault_bits_and_negative_temperature():
    assert decode_register({19: 1, 20: 2}, Register("fault", "Fault", 19, "H32")) == "0x00010002"
    assert decode_register({115: 65526}, Register("temp", "Temperature", 115, "I16")) == -10


def test_read_ranges_cover_catalog_without_scanning_dead_zone():
    assert all(count <= 100 for _, _, count in READ_BLOCKS)
    assert not any(start < 1800 and start + count > 1101 for _, start, count in READ_BLOCKS)
    for reg in REGISTERS:
        assert any(
            start <= reg.address and start + count >= reg.address + reg.words
            for _, start, count in READ_BLOCKS
        )
    assert not {26, 45, 73, 77, 87, 91}.intersection(reg.address for reg in REGISTERS)


def test_load_source_energy_counters(raw):
    values = decode_snapshot(raw, active_registers(4, True, True), 4)
    assert values["load_from_pv_total"] == 12
    assert values["load_from_battery_total"] == 23
    assert values["load_from_grid_total"] == 6554.1
    assert values["load_from_pv_today"] == 1.2
    assert values["load_from_battery_today"] == 2.3
    assert values["load_from_grid_today"] == 3.4
    raw[2064] = 65535
    raw[2065] = 65535
    raw.pop(2067)
    values = decode_snapshot(raw, active_registers(4, True, True), 4)
    assert values["load_from_pv_total"] is None
    assert values["load_from_battery_total"] is None


def test_disconnected_bms_limits_are_unavailable(raw):
    raw[1022] = 0
    values = decode_snapshot(raw, active_registers(4, True, True), 4)
    for key in (
        "battery_max_charge_current",
        "battery_max_discharge_current",
        "battery_charge_cutoff_voltage",
        "battery_discharge_cutoff_voltage",
    ):
        assert values[key] is None


def test_extended_bms_hione_observed_values(raw):
    raw.update({1909: 10, 1910: 100, 1911: 255, 1922: 286, 1923: 255})
    registers = active_registers(4, True, True)
    values = decode_snapshot(raw, registers, 4)
    assert values["battery_soh"] == 100
    assert values["battery_cell_max_temperature"] == 28.6
    assert values["battery_cell_min_temperature"] == 25.5
    assert values["battery_cell_temperature_delta"] == 3.1
    assert values["battery_max_charge_current"] == 100
    raw[1922] = 32767
    assert decode_snapshot(raw, registers, 4)["battery_cell_max_temperature"] is None
    raw[1022] = 0
    assert decode_snapshot(raw, registers, 4)["battery_soh"] is None


def test_extended_bms_zero_or_missing_block_is_unavailable(raw):
    registers = active_registers(4, True, True)
    assert decode_snapshot(raw, registers, 4)["battery_soh"] is None
    raw.update({1909: 0, 1910: 0, 1911: 0, 1922: 0, 1923: 0})
    assert decode_snapshot(raw, registers, 4)["battery_soh"] is None
    assert "battery_soh" not in decode_snapshot(raw, active_registers(4, False, True), 4)


def test_extended_bms_reversed_temperature_range_is_unavailable(raw):
    raw.update({1909: 10, 1910: 100, 1911: 255, 1922: 255, 1923: 286})
    values = decode_snapshot(raw, active_registers(4, True, True), 4)
    assert values["battery_cell_max_temperature"] is None
    assert values["battery_cell_min_temperature"] is None
    assert values["battery_cell_temperature_delta"] is None


def test_two_hione_modules_from_observed_cells(raw):
    raw[46] = 255
    v1 = (3200, 3200, 3199, 3199, 3200, 3200, 3200, 3200)
    t1 = (284, 275, 277, 275, 268, 266, 264, 268)
    v2 = (3201, 3200, 3200, 3200, 3201, 3201, 3201, 3200)
    t2 = (270, 262, 267, 265, 257, 257, 255, 257)
    raw.update(enumerate(v1 + t1, 22235))
    raw.update(enumerate(v2 + t2, 22535))
    regs = active_registers(4, True, True)
    values = decode_snapshot(raw, regs, 4)
    assert values["battery_module_1_cell_3_voltage"] == 3.199
    assert values["battery_module_2_cell_7_temperature"] == 25.5
    assert values["battery_monitored_cell_min_voltage"] == 3.199
    assert values["battery_monitored_cell_max_voltage"] == 3.201
    assert values["battery_monitored_cell_voltage_delta"] == 2
    raw.pop(22535)
    values = decode_snapshot(raw, regs, 4)
    assert values["battery_module_1_cell_3_voltage"] == 3.199
    assert values["battery_module_2_cell_7_temperature"] is None
    assert values["battery_monitored_cell_voltage_delta"] is None
    raw[1022] = 0
    assert decode_snapshot(raw, regs, 4)["battery_module_1_cell_3_voltage"] is None


def test_documented_bms_fault_code(raw):
    registers = active_registers(4, True, True)
    raw[1023] = 0
    assert decode_snapshot(raw, registers, 4)["battery_fault_code"] == 0
    raw[1023] = 16
    assert decode_snapshot(raw, registers, 4)["battery_fault_code"] == 16
    del raw[1023]
    assert decode_snapshot(raw, registers, 4)["battery_fault_code"] is None
    raw[1023] = 16
    raw[1022] = 0
    assert decode_snapshot(raw, registers, 4)["battery_fault_code"] is None
    assert "battery_fault_code" not in decode_snapshot(raw, active_registers(4, False, True), 4)


def test_raw_bms_diagnostics_are_bounded_and_do_not_fill_missing_words():
    raw = {0: 3, 1022: 1, 1023: 0, 1916: 3140, 1917: 1240, 1924: 55, 22235: 3200}
    assert battery_diagnostic_words(raw) == {"1022": 1, "1023": 0, "1916": 3140, "1917": 1240}
    assert battery_diagnostic_words({}) == {}


def test_hione_bms_reported_current_limits(raw):
    raw.update({1909: 9, 1910: 100, 1911: 255, 1916: 3140, 1917: 1240, 1028: 0, 1029: 0})
    registers = active_registers(4, True, True)
    charge = "battery_bms_reported_max_charge_current"
    discharge = "battery_bms_reported_max_discharge_current"
    values = decode_snapshot(raw, registers, 4)
    assert values[charge] == 314
    assert values[discharge] == 124
    assert values["battery_max_charge_current"] == 0
    assert values["battery_max_discharge_current"] == 0
    raw.update({1916: 32767, 1917: 65535})
    values = decode_snapshot(raw, registers, 4)
    assert values[charge] is None
    assert values[discharge] is None
    raw.update({1916: 0, 1917: 0})
    values = decode_snapshot(raw, registers, 4)
    assert values[charge] == 0
    assert values[discharge] == 0
    raw.pop(1916)
    assert decode_snapshot(raw, registers, 4)[charge] is None
    raw.update({1916: 3140, 1917: 1240, 1022: 0})
    values = decode_snapshot(raw, registers, 4)
    assert values[charge] is None
    assert values[discharge] is None
    assert charge not in decode_snapshot(raw, active_registers(4, False, True), 4)
