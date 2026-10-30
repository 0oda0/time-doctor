"""Требование 5: проверка доступности настроенных серверов — без изменения времени.

Собственный SNTP-клиент на UDP/123: ни одна команда не меняет часы, запрос
только читает ответ сервера (offset/delay/stratum вычисляются локально из
временных меток ответа).
"""
import socket
import time

from ..config import parse_server

NTP_EPOCH = 2208988800  # секунды между 1900-01-01 (эпоха NTP) и 1970-01-01 (эпоха Unix)


def sntp_query(host, port=123, timeout=2.0):
    """Один SNTP-запрос. Исключений не бросает — всегда dict с reachable=True/False.

    Причина недоступности (A2) различается явно: не резолвится DNS, нет ответа
    за timeout, сетевая ошибка (ICMP unreachable/RST), ответ не похож на NTP,
    kiss-of-death.
    """
    res = {"server": host if port == 123 else f"{host}:{port}", "reachable": False}
    try:
        addr = socket.getaddrinfo(host, port, type=socket.SOCK_DGRAM)[0]
    except socket.gaierror:
        res["error"] = "имя не разрешается (DNS)"
        return res
    try:
        with socket.socket(addr[0], socket.SOCK_DGRAM) as s:
            s.settimeout(timeout)
            t1 = time.time()
            s.sendto(b"\x23" + 47 * b"\0", addr[4])  # LI=0 VN=4 mode=3 (client)
            data, _ = s.recvfrom(512)
            t4 = time.time()
    except socket.timeout:
        res["error"] = f"нет ответа за {timeout} с (недоступен/закрыт UDP {port})"
        return res
    except OSError as e:
        res["error"] = f"ошибка сети: {e.strerror or e}"
        return res
    if len(data) < 48 or data[0] & 7 != 4:
        res["error"] = "ответ не похож на NTP-сервер"
        return res
    if data[1] == 0:
        res["error"] = "kiss-of-death (stratum 0)"
        return res

    def ts(o):
        return int.from_bytes(data[o:o + 4], "big") + int.from_bytes(data[o + 4:o + 8], "big") / 2**32 - NTP_EPOCH

    t2, t3 = ts(32), ts(40)
    res.update(
        reachable=True, stratum=data[1], leap=data[0] >> 6,
        offset_s=((t2 - t1) + (t3 - t4)) / 2, delay_s=(t4 - t1) - (t3 - t2),
    )
    return res


def probe_servers(servers, timeout):
    """servers — список 'host' или 'host:port' (валидация — config.parse_server)."""
    return [sntp_query(*parse_server(s), timeout=timeout) for s in servers]
