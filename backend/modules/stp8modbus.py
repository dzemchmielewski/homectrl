from typing import Callable
from pymodbus.client import ModbusTcpClient, ModbusBaseClient, AsyncModbusTcpClient

_INT32_NAN  = -0x80000000
_UINT32_NAN = 0xFFFFFFFF
UNIT = 3

def to_int32(regs):
    """Converts two registers (16-bit) to signed int32."""
    value = (regs[0] << 16) | regs[1]
    if value & 0x80000000:
        value -= 0x100000000
    return value

def to_uint32(regs):
    return (regs[0] << 16) | regs[1]

def to_fix2(regs):
    """S32 with scale 0.01"""
    v = to_int32(regs)
    return None if v == _INT32_NAN else round(v * 0.01, 2)

def to_ufx2(regs):
    """U32 with scale 0.01"""
    v = to_uint32(regs)
    return None if v == _UINT32_NAN else round(v * 0.01, 2)

def to_fix3(regs):
    """S32 with scale 0.001"""
    v = to_int32(regs)
    return None if v == _INT32_NAN else round(v * 0.001, 3)

def to_temp(regs):
    """S32 temperature, scale 0.1 °C"""
    v = to_int32(regs)
    return None if v == _INT32_NAN else round(v * 0.1, 1)


# (key, label, address, count, decoder)

REGISTER_MAP: dict[str, tuple[str, int, int, Callable]] = {
    # AC
    "ac_power_w": ("AC Power (W)", 30775, 2, lambda r: None if to_int32(r) == _INT32_NAN else to_int32(r)),
    "grid_voltage_l1": ("Grid Voltage L1 (V)", 30783, 2, to_ufx2),
    "grid_voltage_l2": ("Grid Voltage L2 (V)", 30785, 2, to_ufx2),
    "grid_voltage_l3": ("Grid Voltage L3 (V)", 30787, 2, to_ufx2),
    "grid_freq_hz": ("Grid Frequency (Hz)", 30803, 2, to_ufx2),

    # DC string 1
    "dc_voltage_1_v": ("DC Voltage String 1 (V)", 30771, 2, to_fix2),
    "dc_current_1_a": ("DC Current String 1 (A)", 30769, 2, to_fix3),
    "dc_power_1_w": ("DC Power String 1 (W)", 30773, 2, lambda r: None if to_int32(r) == _INT32_NAN else to_int32(r)),

    # DC string 2
    "dc_voltage_2_v": ("DC Voltage String 2 (V)", 30959, 2, to_fix2),
    "dc_current_2_a": ("DC Current String 2 (A)", 30957, 2, to_fix3),
    "dc_power_2_w": ("DC Power String 2 (W)", 30961, 2, lambda r: None if to_int32(r) == _INT32_NAN else to_int32(r)),

    # Energy
    "energy_today_wh": ("Daily Yield (Wh)", 30535, 2, lambda r: None if to_uint32(r) == _UINT32_NAN else to_uint32(r)),
    "energy_total_wh": ("Total Yield (Wh)", 30529, 2, lambda r: None if to_uint32(r) == _UINT32_NAN else to_uint32(r)),

    # Device
    "temperature_c": ("Internal Temperature (C)", 30953, 2, to_temp),
    "status": ("Device Status", 30201, 2, lambda r: to_uint32(r)),
}

STATUS_LABELS = {307: "Ok", 455: "Warning", 35: "Fault", 303: "Off"}


async def read(client: ModbusBaseClient, key: str, on_value: Callable = lambda x: x):
    if key not in REGISTER_MAP:
        raise ValueError(f"Key {key} doesn't exist in registered map")
    label, address, count, decoder = REGISTER_MAP[key]
    rr = await client.read_holding_registers(address=address, count=count, device_id=UNIT)
    value = None if rr.isError() else decoder(rr.registers)
    return {"key": key, "label": label, "value": on_value(value)}


async def read_all(client: ModbusBaseClient) -> dict:
    result = {}
    for key, (label, address, count, decode) in REGISTER_MAP.items():
        rr = await client.read_holding_registers(address=address, count=count, device_id=UNIT)
        value = None if rr.isError() else decode(rr.registers)
        result[key] = {"label": label, "value": value}
    status_val = result["status"]["value"]
    result["status"]["label_value"] = STATUS_LABELS.get(status_val, "Unknown")
    return result


if __name__ == '__main__':

    import json
    import asyncio

    async def run():
        print("start")
        client = AsyncModbusTcpClient('inverter.home', port=502)
        print(dir(client))
        if not await client.connect():
            print("Connection failed")
            return
        try:
            print(json.dumps(await read(client,'energy_today_wh'), indent=2))
            print(json.dumps(await read_all(client), indent=2))
        finally:
            client.close()
            print("end")

    asyncio.run(run())