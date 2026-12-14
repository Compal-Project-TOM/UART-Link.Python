from enum import IntEnum, IntFlag


class TrackpadRequestTypeId(IntEnum):
    GET_DEVICE_ID = 0x01
    """Get device id (payload length: 0 byte)"""

    GET_INFORMATION = 0x02
    """Get device information (payload length: 0 byte)"""

    GET_FIRMWARE_VERSION = 0x03
    """Get firmware version (payload length: 0 byte)"""

    GET_SUPPORTED_FEATURES = 0x04
    """Get firmware supported features (payload length: 0 byte)"""

    GET_FEATURES = 0x05
    """Get firmware features (payload length: 0 byte)"""

    SET_SAMPLING_TIME = 0x10
    """Set sampling time (payload length: 4 bytes)"""

    SET_ADC_GAIN = 0x11
    """Set adc gain (payload length: 3 bytes)"""

    SET_REPORT_MODE = 0x12
    """Set which data to report while running (payload length: 1 byte)"""

    SET_FEATURES = 0x13
    """Enable / disable firmware features (payload length: 2 bytes)"""

    DO_CALIBRATION = 0x20
    """Do calibration (payload length: 0 byte)"""

    RUN = 0x21
    """Run (payload length: 0 byte)"""

    STOP = 0x22
    """Stop (payload length: 0 byte)"""

    GET_RUNTIME_POT_CODE = 0x23
    """Get the POT code each sensor is currently using (payload length: 0 byte)"""

    GET_AI_INFERENCE_TIME = 0x72
    """Get AI inference time (payload length: 0 byte)"""


class TrackpadResponseTypeId(IntEnum):
    DEVICE_ID = 0x81
    """Trackpad device ID (payload length: 16 bytes)"""

    EFFECTIVE_ACTIVE_AREAS = 0x82
    """Effective active area (payload length: 2 bytes)"""

    FIRMWARE_VERSION = 0x83
    """Firmware version (payload length: 128 bytes)"""

    SUPPORTED_FEATURES = 0x84
    """Firmware features supported by the device (payload length: 2 bytes)"""

    FEATURES = 0x85
    """Firmware features currently enabled (payload length: 2 bytes)"""

    CALIBRATION_DATA = 0x90
    """Calibration data (2 bytes per sensor, max 65530 bytes)"""

    RUNTIME_POT_CODE = 0x91
    """Runtime POT code (2 bytes per sensor, max 65530 bytes)"""

    SAMPLING_TIME = 0xA0
    """Sampling time (payload length: 4 bytes)"""

    ADC_GAIN = 0xA1
    """ADC gain (payload length: 3 bytes)"""

    AUTO_GAIN_ATTACK_THD = 0xA2
    """(Optional) Auto-gain attack threshold (payload length: 4 bytes)"""

    AUTO_GAIN_RELEASE_THD = 0xA3
    """(Optional) Auto gain release threshold (payload length: 4 bytes)"""

    AUTO_GAIN_RELEASE_DELAY_FRAMES = 0xA4
    """(Optional) Auto gain release delay frames (payload length: 4 bytes)"""

    REPORT_MODE = 0xA5
    """Report mode (payload length: 1 byte)"""

    SENSOR_FRAME_CHUNK = 0xB0
    """Sensor frame chunk (2 bytes per sensor, max 65530 bytes)"""

    AI_TOUCH_RESULT = 0xB1
    """AI touch result (payload length: 6 + 7N bytes, N = 0 ~ 5)"""

    SENSOR_FRAME_CHUNK_UV = 0xB2
    """Sensor frame chunk in uV (4 bytes per sensor, max 65532 bytes), replaces 0xB0 when Feature.HIGH_RES_SENSOR_OUTPUT is on"""

    SAMPLING_TOO_LONG = 0xE0
    """Sampling too long (payload length: 0 byte)"""

    COMMAND_NOT_SUPPORTED = 0xE1
    """Command not supported (payload length: 0 byte)"""

    AI_INFERENCE_TIME = 0xF2
    """AI inference time (payload length: 20 bytes)"""


class ReportMode(IntFlag):
    """Bits of Set Report Mode (0x12) and Report Mode (0xA5)."""

    NONE = 0x00

    SENSOR_FRAME_CHUNK = 0x01
    """Report Sensor Frame Chunk (0xB0, or 0xB2 when Feature.HIGH_RES_SENSOR_OUTPUT is on) while running"""

    AI_TOUCH_RESULT = 0x02
    """Report AI Touch Result (0xB1) while running"""


class Feature(IntFlag):
    """Bits of Set Features (0x13), Supported Features (0x84) and Features (0x85)."""

    NONE = 0x0000

    AUTO_RANGING = 0x0001
    """Auto-Ranging"""

    HIGH_RES_SENSOR_OUTPUT = 0x0002
    """High-resolution Sensor Output: report Sensor Frame Chunk as 0xB2 (uV) instead of 0xB0"""


class AdcGain(IntEnum):
    """ADC gain code for Set ADC Gain (0x11), same as firmware adc_gain_num."""

    GAIN_1 = 0b000
    GAIN_2 = 0b001
    GAIN_4 = 0b010
    GAIN_8 = 0b011
    GAIN_16 = 0b100
    GAIN_32 = 0b101
    GAIN_64 = 0b110
    GAIN_128 = 0b111

    @property
    def multiplier(self) -> int:
        """Actual gain value, e.g. GAIN_8 -> 8"""
        return 1 << self.value
