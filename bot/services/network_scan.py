import asyncio
import logging
import re
import shutil
from typing import Iterable, Set

from sqlalchemy.ext.asyncio import async_sessionmaker

from bot.db.crud import update_devices_status


logger = logging.getLogger(__name__)

MAC_REGEX = re.compile(r"([0-9A-Fa-f]{2}[:\-]){5}([0-9A-Fa-f]{2})")


def _normalize_mac(mac: str) -> str:
    return mac.replace("-", ":").lower()


def _extract_macs(text: str) -> Set[str]:
    return {_normalize_mac(m.group(0)) for m in MAC_REGEX.finditer(text)}


async def _scan_with_arp_scan() -> Set[str]:
    proc = await asyncio.create_subprocess_exec(
        "arp-scan",
        "--localnet",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proc.communicate()
    if proc.returncode != 0:
        logger.warning("arp-scan failed: %s", stderr.decode(errors="ignore").strip())
        return set()
    return _extract_macs(stdout.decode(errors="ignore"))


def _resolve_scan_network(scan_cidr: str | None, src_ip: str) -> str:
    if scan_cidr:
        return scan_cidr
    return f"{src_ip}/24"


def _scan_with_scapy_sync(scan_cidr: str | None) -> Set[str]:
    from scapy.all import ARP, Ether, conf, srp
    import ipaddress

    iface, _, src_ip = conf.route.route("0.0.0.0")
    network = ipaddress.ip_network(_resolve_scan_network(scan_cidr, src_ip), strict=False)

    packet = Ether(dst="ff:ff:ff:ff:ff:ff") / ARP(pdst=str(network))
    answered, _ = srp(packet, timeout=2, iface=iface, verbose=False)
    macs = {str(rcv.hwsrc).lower() for _, rcv in answered}
    return macs


async def scan_network(scan_cidr: str | None = None) -> Set[str]:
    if shutil.which("arp-scan"):
        return await _scan_with_arp_scan()
    try:
        return await asyncio.to_thread(_scan_with_scapy_sync, scan_cidr)
    except Exception as exc:
        logger.warning("scapy scan failed: %s", exc)
        return set()


async def network_scan_loop(
    session_factory: async_sessionmaker,
    interval: int,
    scan_cidr: str | None,
    stop_event: asyncio.Event,
) -> None:
    logger.info("Network scan task started, interval=%s", interval)
    while not stop_event.is_set():
        try:
            macs = await scan_network(scan_cidr)
            async with session_factory() as session:
                await update_devices_status(session, macs)
            logger.info("Network scan complete: %s active", len(macs))
        except Exception as exc:
            logger.exception("Network scan error: %s", exc)
        await asyncio.sleep(interval)
