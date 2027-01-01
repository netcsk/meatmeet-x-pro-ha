from custom_components.meatmeet_xpro.protocol import (
    ProbeReading,
    StatusPacket,
    TargetTemperaturePacket,
    build_target_temperature_command,
    parse_packet,
)


def test_probe_packet():
    data = bytes.fromhex(
        "4D 45 A6 31 01 1F 02 67 29 05 38 BC 11 21 00 64 "
        "C5 11 D5 11 00 00 00 00"
    )
    result = parse_packet(data)
    assert isinstance(result, ProbeReading)
    assert result.number == 1
    assert result.probe_id == "1F:02:67:29:05:38"
    assert result.internals == (45.4, 45.49, 45.65, 0.0, 0.0)
    assert result.ambient == 33
    assert result.battery == 100
    assert result.docked is False


def test_full_probe_packet_docked_vs_undocked():
    docked = bytes.fromhex(
        "4d 45 a6 31 01 1f 02 67 29 05 38 95 08 15 00 64 "
        "b2 08 96 08 ae 08 c0 08 00 00 01 01 00 00 00 00 "
        "00 00 00 00 00 7c 0a f1 02 00 00 00 00 bd 00 1d "
        "03 00 00 00 00 6e"
    )
    undocked = bytes.fromhex(
        "4d 45 a6 31 02 1f 02 68 22 01 6a e9 08 18 00 64 "
        "f2 08 f2 08 f2 08 f2 08 00 00 01 00 00 00 00 00 "
        "00 00 00 00 00 e7 8b 09 02 00 00 00 00 00 00 00 "
        "00 00 00 00 00 9a"
    )
    r1 = parse_packet(docked)
    r2 = parse_packet(undocked)
    assert isinstance(r1, ProbeReading)
    assert isinstance(r2, ProbeReading)
    assert r1.docked is True
    assert r2.docked is False


def test_probe_packet_clamps_battery():
    data = bytearray.fromhex(
        "4D 45 A6 31 02 1F 02 67 29 05 39 BC 11 21 00 FF "
        "C5 11 D5 11 00 00 00 00"
    )
    data[15] = 150
    result = parse_packet(bytes(data))
    assert isinstance(result, ProbeReading)
    assert result.number == 2
    assert result.battery == 100


def test_target_temperature_ack_and_unsolicited():
    ack = parse_packet(bytes.fromhex("4D 45 A9 08 1F 02 67 29 05 38 D8 0F"))
    assert isinstance(ack, TargetTemperaturePacket)
    assert ack.probe_id == "1F:02:67:29:05:38"
    assert ack.target_temp == 40.56

    push = parse_packet(bytes.fromhex("4D 45 A9 08 1F 02 67 29 05 38 F4 1A 0E"))
    assert isinstance(push, TargetTemperaturePacket)
    assert push.probe_id == "1F:02:67:29:05:38"
    assert push.target_temp == 69.0


def test_build_target_temperature_command():
    cmd = build_target_temperature_command("1F:02:67:29:05:38", 40.56)
    assert cmd == bytes.fromhex("4D 45 29 08 1F 02 67 29 05 38 D8 0F")


def test_display_unit_status():
    fahrenheit = parse_packet(bytes.fromhex("4D 45 83 01 00"))
    celsius = parse_packet(bytes.fromhex("4D 45 83 01 01"))
    assert isinstance(fahrenheit, StatusPacket)
    assert fahrenheit.command == 0x83
    assert fahrenheit.payload == 0
    assert isinstance(celsius, StatusPacket)
    assert celsius.command == 0x83
    assert celsius.payload == 1


def test_solicited_base_battery():
    result = parse_packet(bytes.fromhex("4D 45 86 01 54"))
    assert isinstance(result, StatusPacket)
    assert result.command == 0x86
    assert result.payload == 84


def test_usb_power_on_and_off():
    on_pkt = parse_packet(bytes.fromhex("4D 45 87 01 01 E6"))
    off_pkt = parse_packet(bytes.fromhex("4D 45 87 01 00"))
    assert isinstance(on_pkt, StatusPacket)
    assert on_pkt.payload == 1
    assert isinstance(off_pkt, StatusPacket)
    assert off_pkt.payload == 0


def test_bad_status_crc_is_ignored():
    assert parse_packet(bytes.fromhex("4D 45 87 01 01 E7")) is None
    assert parse_packet(bytes.fromhex("4D 45 A9 08 1F 02 67 29 05 38 F4 1A 0F")) is None

def test_sub_freezing_probe_temperatures() -> None:
    """Test negative Celsius internal readings with high positive unsigned ambient."""
    # 73 ff = -141 (-1.41°C / 29.46°F), 6a ff = -150 (-1.50°C), c8 = 200°C (392°F) ambient
    frame = bytes.fromhex(
        "4d 45 a6 31 01 1f 02 67 29 05 38 73 ff c8 00 64 "
        "6a ff 73 ff 6a ff 73 ff 00 00 01 00"
    )
    parsed = parse_packet(frame)
    assert isinstance(parsed, ProbeReading)
    assert parsed.internals == (-1.41, -1.5, -1.41, -1.5, -1.41)
    assert parsed.ambient == 200.0
