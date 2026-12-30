from dataclasses import dataclass


@dataclass(frozen=True)
class SplitPlan:
    offset: int
    protocol: str


HTTP_METHODS = (
    b"GET ",
    b"POST ",
    b"HEAD ",
    b"PUT ",
    b"DELETE ",
    b"OPTIONS ",
    b"PATCH ",
    b"CONNECT ",
    b"TRACE ",
)


def find_http_split(payload: bytes) -> SplitPlan | None:
    for method in HTTP_METHODS:
        if payload.startswith(method):
            return SplitPlan(len(method) - 1, "HTTP")
    return None


def find_tls_sni_split(payload: bytes) -> SplitPlan | None:
    if len(payload) < 9 or payload[:1] != b"\x16" or payload[5] != 0x01:
        return None

    record_length = int.from_bytes(payload[3:5], "big")
    record_end = 5 + record_length
    if record_end > len(payload) or record_end < 9:
        return None

    handshake_length = int.from_bytes(payload[6:9], "big")
    handshake_end = 9 + handshake_length
    if handshake_end > record_end:
        return None

    pos = 9 + 2 + 32
    if pos >= handshake_end:
        return None

    session_id_length = payload[pos]
    pos += 1 + session_id_length
    if pos + 2 > handshake_end:
        return None

    cipher_suites_length = int.from_bytes(payload[pos : pos + 2], "big")
    pos += 2 + cipher_suites_length
    if pos >= handshake_end:
        return None

    compression_length = payload[pos]
    pos += 1 + compression_length
    if pos + 2 > handshake_end:
        return None

    extensions_length = int.from_bytes(payload[pos : pos + 2], "big")
    pos += 2
    extensions_end = pos + extensions_length
    if extensions_end > handshake_end:
        return None

    while pos + 4 <= extensions_end:
        extension_type = int.from_bytes(payload[pos : pos + 2], "big")
        extension_length = int.from_bytes(payload[pos + 2 : pos + 4], "big")
        extension_end = pos + 4 + extension_length
        if extension_end > extensions_end:
            return None

        if extension_type == 0:
            names_pos = pos + 4
            if names_pos + 2 > extension_end:
                return None
            names_end = names_pos + 2 + int.from_bytes(payload[names_pos : names_pos + 2], "big")
            names_pos += 2
            if names_end > extension_end:
                return None

            while names_pos + 3 <= names_end:
                name_type = payload[names_pos]
                name_length = int.from_bytes(payload[names_pos + 1 : names_pos + 3], "big")
                name_start = names_pos + 3
                name_end = name_start + name_length
                if name_end > names_end:
                    return None
                if name_type == 0 and 0 < name_start < len(payload):
                    return SplitPlan(name_start, "TLS/SNI")
                names_pos = name_end
            return None
        pos = extension_end

    return None


def find_split_plan(payload: bytes) -> SplitPlan | None:
    return find_http_split(payload) or find_tls_sni_split(payload)


def split_tcp_packet(packet, plan: SplitPlan):
    payload = packet.tcp.payload
    if not 0 < plan.offset < len(payload):
        return None

    from pydivert import Packet

    def clone():
        return Packet(
            packet.raw.tobytes(),
            interface=packet.interface,
            direction=packet.direction,
            timestamp=packet.timestamp,
            loopback=packet.is_loopback,
            impostor=packet.is_impostor,
            sniffed=packet.is_sniffed,
            layer=packet.layer,
        )

    first = clone()
    second = clone()
    first.tcp.payload = payload[: plan.offset]
    first.tcp.psh = False
    first.tcp.fin = False
    second.tcp.payload = payload[plan.offset:]
    second.tcp.seq_num = (packet.tcp.seq_num + plan.offset) & 0xFFFFFFFF
    return first, second
