import logging

from wakeonlan import send_magic_packet


logger = logging.getLogger(__name__)


def wake_device(mac_address: str) -> None:
    send_magic_packet(mac_address)
    logger.info("WoL sent to %s", mac_address)
