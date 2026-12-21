from custom_components.meatmeet_xpro.protocol import ProbeReading, StatusPacket, parse_packet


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


def test_probe_packet_clamps_battery():
    data = bytearray.fromhex(
        "4D 45 A6 31 02 1F 02 67 29 05 39 BC 11 21 00 FF "
        "C5 11 D5 11 00 00 00 00"
    )
    # >100% is invalid; the parser clamps it.
    data[15] = 150
    result = parse_packet(bytes(data))
    assert isinstance(result, ProbeReading)
    assert result.number == 2
    assert result.battery == 100


def test_solicited_base_battery():
    result = parse_packet(bytes.fromhex("4D 45 86 01 54"))
    assert isinstance(result, StatusPacket)
    assert result.command == 0x86
    assert result.payload == 84


def test_solicited_usb_power_off():
    result = parse_packet(bytes.fromhex("4D 45 87 01 00"))
    assert isinstance(result, StatusPacket)
    assert result.command == 0x87
    assert result.payload == 0


def test_usb_power_on():
    result = parse_packet(bytes.fromhex("4D 45 87 01 01 E6"))
    assert isinstance(result, StatusPacket)
    assert result.command == 0x87
    assert result.payload == 1


def test_usb_power_off():
    result = parse_packet(bytes.fromhex("4D 45 87 01 00 E1"))
    assert isinstance(result, StatusPacket)
    assert result.command == 0x87
    assert result.payload == 0


def test_bad_status_crc_is_ignored():
    result = parse_packet(bytes.fromhex("4D 45 87 01 01 E7"))
    assert result is None


def test_bad_header_is_ignored():
    result = parse_packet(bytes.fromhex("00 00 87 01 01 E6"))
    assert result is None


def test_wrong_status_subcommand_is_ignored():
    result = parse_packet(bytes.fromhex("4D 45 87 02 01 E7"))
    assert result is None
