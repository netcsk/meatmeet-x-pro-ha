DOMAIN = "meatmeet_xpro"

# The X Pro uses this service to expose its BLE characteristics.
SERVICE_UUID = "0000f5a0-0000-1000-8000-00805f9b34fb"
NOTIFY_CHAR_UUID = "0000f5a1-0000-1000-8000-00805f9b34fb"

BASE_NAME = "MeatMeet X Pro"

# X Pro normal telemetry frame:
# 00-01 ME
# 02-03 A6 31
# 04 probe number
# 05-10 six-byte probe identifier
# 11-12 internal 1, uint16 LE / 100 C
# 13 ambient, uint8 C
# 14 reserved/unknown
# 15 battery, uint8 %
# 16-17 internal 2
# 18-19 internal 3
# 20-21 internal 4
# 22-23 internal 5
TELEMETRY_HEADER = bytes((0x4D, 0x45, 0xA6, 0x31))

# Short status packet observed during reverse engineering.
STATUS_USB = 0x87

DEFAULT_STALE_SECONDS = 15
