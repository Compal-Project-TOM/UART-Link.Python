# UART-Link.Python

Handle the communication between PC and Trackpad by UART

## Package framework

```text
uart_link/
  __init__.py         # public API export
  client.py           # send API + background receive thread + response callbacks
  response.py         # typed response models + payload decoders
  request.py          # typed request models + payload encoders
  config.py           # UART config dataclass
  transport.py        # pyserial transport wrapper
  models.py           # packet model
  protocol.py         # protocol interface + default framing implementation
  exceptions.py       # package exception hierarchy
```

## Install (editable)

```bash
pip install -e .
```

## Quick start

```python
from uart_link import (
  GetDeviceIdRequest,
  RunRequest,
  SensorFrameChunkResponse,
  UartConfig,
  SerialTransport,
  UartLinkClient,
)
import time

cfg = UartConfig(port="COM3", baudrate=3000000)
transport = SerialTransport(cfg)
client = UartLinkClient(transport)


def on_response(resp):
  print(f"{type(resp).__name__}: type_id=0x{resp.type_id:02X}")
  if isinstance(resp, SensorFrameChunkResponse):
    print(resp.sensor_values)


client.register_response_handler(on_response)
client.open()
try:
  client.send_request(GetDeviceIdRequest())
  client.send_request(RunRequest())

  # A background thread keeps receiving UART data and calls on_response
  # whenever a full packet is parsed and decoded.
  time.sleep(10)
finally:
  client.unregister_response_handler(on_response)
  client.close()
```

`open()` will start an internal background receive thread automatically.

### Device log text

Bytes that arrive outside of a packet (for example firmware log strings) are no longer dropped.
They are split into lines and delivered to text handlers:

```python
client.register_text_handler(lambda line: print("device:", line))
```

Handlers run on the receive thread. A trailing partial line is flushed after about 100 ms
of silence, and lines that are mostly non-printable bytes are discarded as noise.

### Firmware features and runtime POT code

```python
from uart_link import (
  Feature,
  GetFeaturesRequest,
  GetRuntimePotCodeRequest,
  GetSupportedFeaturesRequest,
  SetFeaturesRequest,
)

client.send_request(GetSupportedFeaturesRequest())  # answered with SupportedFeaturesResponse
client.send_request(GetFeaturesRequest())  # answered with FeaturesResponse
client.send_request(SetFeaturesRequest(Feature.AUTO_RANGING))  # Feature.NONE disables all
# High-resolution output: Sensor Frame Chunk arrives as SensorFrameChunkUvResponse (0xB2, int32 in uV)
client.send_request(SetFeaturesRequest(Feature.AUTO_RANGING | Feature.HIGH_RES_SENSOR_OUTPUT))
client.send_request(GetRuntimePotCodeRequest())  # answered with RuntimePotCodeResponse
```

## Example

Run:

```bash
py examples\read_uart.py --port COM3 --baudrate 3000000
```

## Product protocol customization

Current default frame in `DefaultTrackpadProtocol`:
`MAGIC(2: 0x55 0xAA) | TYPE_ID(1) | PAYLOAD_LEN(2) | PAYLOAD(N)`
for both RX (Control Board -> PC) and TX (PC -> Control Board).

If your product uses another frame format, create your own class inheriting
`TrackpadProtocol` and inject it into `UartLinkClient`.

## Changelog

### 0.7.0
- Follow protocol spec 0.7.0
- Add `Feature.HIGH_RES_SENSOR_OUTPUT` (Set Features bit 1)
- Add `SensorFrameChunkUvResponse` (0xB2): signed int32 sensor values in uV, reported instead of 0xB0 while the feature is on

### 0.6.0
- Follow protocol spec 0.6.0
- Add `GetSupportedFeaturesRequest` (0x04), `GetFeaturesRequest` (0x05) and `SetFeaturesRequest` (0x13) with `Feature` flags (Auto-Ranging)
- Add `SupportedFeaturesResponse` (0x84) and `FeaturesResponse` (0x85)
- Add `GetRuntimePotCodeRequest` (0x23) and `RuntimePotCodeResponse` (0x91)

### 0.5.1
- Add `AdcGain` enum (`GAIN_1` = 0b000 ~ `GAIN_128` = 0b111) matching the firmware `adc_gain_num` codes
- `SetAdcGainRequest` now only accepts `AdcGain` codes 0-7; other values raise `ValueError` (breaking: passing a multiplier such as 8 for x8 is rejected)
- Add `AdcGain.multiplier` and `AdcGainResponse.gain_multiplier` to get the actual gain value

### 0.5.0
- Follow protocol spec 0.5.0
- Add `SetReportModeRequest` (0x12) and `ReportModeResponse` (0xA5) with `ReportMode` flags
- Add `AiTouchResultResponse` (0xB1) for AI touch coordinates, with `AiTouchFinger` entries
- Add `GetAiInferenceTimeRequest` (0x72) and `AiInferenceTimeResponse` (0xF2)

### 0.4.0
- Add `register_text_handler` / `unregister_text_handler` to receive non-packet device log text
- Fix packets being lost when the magic bytes were split across two reads

### 0.3.2 (2026-09-03)
- Fix `DeviceIdResponse` payload decoding issue
- Fix `FirmwareVersionResponse` payload decoding issue

### 0.3.1 (2024-07-07)
- Fix pyproject.toml version mismatch issue

### 0.3.0 (2024-07-01)
- Add `TrackpadRequest` for sending request messages
- Rename `TrackpadMessage` to `TrackpadResponse` for receiving response messages

### 0.2.0 (2024-06-20)

- Add `TrackpadMessage` message feature. Now user can register a callback to receive different types of messages, Not
  `TrackpadPacket`.

### 0.1.0 (2024-06-20)

- Initial release