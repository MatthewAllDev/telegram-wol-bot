from typing import Iterable, List, Optional

from sqlalchemy import delete, insert, select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.db.models import Device, User, user_devices


async def get_user_by_tg_id(session: AsyncSession, tg_id: int) -> Optional[User]:
    result = await session.execute(select(User).where(User.tg_id == tg_id))
    return result.scalar_one_or_none()


async def create_user(
    session: AsyncSession,
    tg_id: int,
    tg_username: Optional[str],
    display_name: Optional[str],
    is_admin: bool,
) -> User:
    user = User(
        tg_id=tg_id,
        tg_username=tg_username,
        display_name=display_name,
        is_admin=is_admin,
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


async def get_or_create_user(
    session: AsyncSession,
    tg_id: int,
    tg_username: Optional[str],
    display_name: Optional[str],
    is_admin: bool,
) -> User:
    user = await get_user_by_tg_id(session, tg_id)
    if user:
        return user
    return await create_user(session, tg_id, tg_username, display_name, is_admin)


async def list_users(session: AsyncSession) -> List[User]:
    result = await session.execute(select(User).order_by(User.id))
    return list(result.scalars().all())


async def list_devices(session: AsyncSession) -> List[Device]:
    result = await session.execute(select(Device).order_by(Device.id))
    return list(result.scalars().all())


async def list_user_devices(session: AsyncSession, user_id: int) -> List[Device]:
    result = await session.execute(
        select(Device)
        .join(Device.users)
        .where(User.id == user_id)
        .order_by(Device.id)
    )
    return list(result.scalars().all())


async def get_device_by_id(session: AsyncSession, device_id: int) -> Optional[Device]:
    result = await session.execute(select(Device).where(Device.id == device_id))
    return result.scalar_one_or_none()


async def get_device_by_mac(session: AsyncSession, mac_address: str) -> Optional[Device]:
    result = await session.execute(select(Device).where(Device.mac_address == mac_address))
    return result.scalar_one_or_none()


async def create_device(session: AsyncSession, mac_address: str, display_name: str) -> Device:
    device = Device(mac_address=mac_address, display_name=display_name)
    session.add(device)
    await session.commit()
    await session.refresh(device)
    return device


async def delete_device(session: AsyncSession, device: Device) -> None:
    await session.delete(device)
    await session.commit()


async def assign_device_to_user(session: AsyncSession, user: User, device: Device) -> None:
    exists = await session.execute(
        select(user_devices.c.user_id).where(
            user_devices.c.user_id == user.id,
            user_devices.c.device_id == device.id,
        )
    )
    if exists.first() is None:
        await session.execute(
            insert(user_devices).values(user_id=user.id, device_id=device.id)
        )
        await session.commit()


async def unassign_device_from_user(session: AsyncSession, user: User, device: Device) -> None:
    await session.execute(
        delete(user_devices).where(
            user_devices.c.user_id == user.id,
            user_devices.c.device_id == device.id,
        )
    )
    await session.commit()


async def set_user_admin(session: AsyncSession, user: User, is_admin: bool) -> None:
    user.is_admin = is_admin
    await session.commit()


async def set_user_display_name(session: AsyncSession, user: User, display_name: str) -> None:
    user.display_name = display_name
    await session.commit()


async def update_devices_status(session: AsyncSession, online_macs: Iterable[str]) -> None:
    online_set = {mac.lower() for mac in online_macs}
    result = await session.execute(select(Device))
    devices = list(result.scalars().all())
    for device in devices:
        device.is_online = device.mac_address.lower() in online_set
    await session.commit()
