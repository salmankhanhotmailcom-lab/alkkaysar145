import struct
import unittest

from dpi_core import SplitPlan, find_http_split, find_split_plan, find_tls_sni_split, split_tcp_packet


def make_client_hello(hostname: bytes) -> bytes:
    server_name = b"\x00" + len(hostname).to_bytes(2, "big") + hostname
    server_name_list = len(server_name).to_bytes(2, "big") + server_name
    sni_extension = b"\x00\x00" + len(server_name_list).to_bytes(2, "big") + server_name_list
    extensions = sni_extension
    body = (
        b"\x03\x03"
        + bytes(range(32))
        + b"\x00"
        + b"\x00\x02\x13\x01"
        + b"\x01\x00"
        + len(extensions).to_bytes(2, "big")
        + extensions
    )
    handshake = b"\x01" + len(body).to_bytes(3, "big") + body
    return b"\x16\x03\x01" + len(handshake).to_bytes(2, "big") + handshake


class DpiCoreTests(unittest.TestCase):
    def test_http_request_split_after_method(self):
        payload = b"GET /page HTTP/1.1\r\nHost: example.com\r\n\r\n"
        plan = find_http_split(payload)
        self.assertEqual(plan.offset, 3)
        self.assertEqual(plan.protocol, "HTTP")
        self.assertEqual(payload[: plan.offset], b"GET")

    def test_other_http_methods_are_supported(self):
        self.assertEqual(find_http_split(b"POST / HTTP/1.1\r\n").offset, 4)
        self.assertIsNone(find_http_split(b"get / HTTP/1.1\r\n"))

    def test_tls_split_is_at_server_name(self):
        payload = make_client_hello(b"example.com")
        plan = find_tls_sni_split(payload)
        self.assertIsNotNone(plan)
        self.assertEqual(plan.protocol, "TLS/SNI")
        self.assertEqual(payload[plan.offset : plan.offset + 11], b"example.com")

    def test_malformed_or_unrelated_tls_is_unchanged(self):
        self.assertIsNone(find_tls_sni_split(b"\x16\x03\x01\x00\x20\x01"))
        self.assertIsNone(find_split_plan(b"\x17\x03\x03encrypted application data"))

    def test_tcp_split_preserves_payload_and_advances_sequence(self):
        from pydivert import Packet

        payload = b"GET / HTTP/1.1\r\nHost: example.com\r\n\r\n"
        ip_header = struct.pack(
            "!BBHHHBBH4s4s",
            0x45,
            0,
            40 + len(payload),
            1,
            0,
            64,
            6,
            0,
            b"\xc0\xa8\x01\x02",
            b"\x5d\xb8\xd8\x22",
        )
        tcp_header = struct.pack(
            "!HHIIHHHH",
            50000,
            80,
            0x11223344,
            0,
            (5 << 12) | 0x18,
            65535,
            0,
            0,
        )
        packet = Packet(ip_header + tcp_header + payload)

        first, second = split_tcp_packet(packet, SplitPlan(3, "HTTP"))

        self.assertEqual(first.tcp.payload, b"GET")
        self.assertEqual(second.tcp.payload, payload[3:])
        self.assertEqual(second.tcp.seq_num, 0x11223347)
        self.assertFalse(first.tcp.psh)
        self.assertFalse(first.tcp.fin)
        self.assertTrue(second.tcp.psh)


if __name__ == "__main__":
    unittest.main()
