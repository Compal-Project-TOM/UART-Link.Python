import unittest

from uart_link import (
    DefaultTrackpadProtocol,
    Feature,
    FeaturesResponse,
    GetFeaturesRequest,
    GetRuntimePotCodeRequest,
    GetSupportedFeaturesRequest,
    RuntimePotCodeResponse,
    SetFeaturesRequest,
    SupportedFeaturesResponse,
    TrackpadPacket,
    TrackpadRequest,
)
from uart_link.response import default_trackpad_response_decoder


def decode(type_id: int, payload: bytes):
    return default_trackpad_response_decoder(TrackpadPacket(type_id=type_id, payload=payload))


class FeatureRequestTest(unittest.TestCase):
    def test_encoded_frames(self) -> None:
        protocol = DefaultTrackpadProtocol()
        cases = [
            (GetSupportedFeaturesRequest(), "55aa040000"),
            (GetFeaturesRequest(), "55aa050000"),
            (SetFeaturesRequest(Feature.AUTO_RANGING), "55aa1300020001"),
            (SetFeaturesRequest(Feature.NONE), "55aa1300020000"),
            (GetRuntimePotCodeRequest(), "55aa230000"),
        ]
        for request, frame in cases:
            with self.subTest(frame=frame):
                self.assertEqual(protocol.encode(request.to_packet()).hex(), frame)

    def test_invalid_features(self) -> None:
        for value in (-1, 0x10000):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    SetFeaturesRequest(value)

    def test_set_features_payload_length_checked(self) -> None:
        with self.assertRaises(ValueError):
            TrackpadRequest(type_id=0x13, payload=b"\x01")


class FeatureResponseTest(unittest.TestCase):
    def test_feature_responses(self) -> None:
        for type_id, response_type in ((0x84, SupportedFeaturesResponse), (0x85, FeaturesResponse)):
            with self.subTest(type_id=type_id):
                resp = decode(type_id, b"\x00\x01")
                self.assertIsInstance(resp, response_type)
                self.assertEqual(resp.features, Feature.AUTO_RANGING)
                self.assertEqual(decode(type_id, b"\x00\x00").features, Feature.NONE)
                with self.assertRaises(ValueError):
                    decode(type_id, b"\x01")

    def test_runtime_pot_code(self) -> None:
        resp = decode(0x91, bytes([0x00, 0x05, 0x01, 0x02]))
        self.assertIsInstance(resp, RuntimePotCodeResponse)
        self.assertEqual(resp.sensor_values, (5, 258))
        with self.assertRaises(ValueError):
            decode(0x91, b"\x00")


if __name__ == "__main__":
    unittest.main()
