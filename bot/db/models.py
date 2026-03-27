from sqlalchemy import Boolean, Column, ForeignKey, Integer, String, Table
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


user_devices = Table(
    "user_devices",
    Base.metadata,
    Column("user_id", ForeignKey("users.id"), primary_key=True),
    Column("device_id", ForeignKey("devices.id"), primary_key=True),
)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    tg_id = Column(Integer, unique=True, index=True, nullable=False)
    tg_username = Column(String, nullable=True)
    display_name = Column(String, nullable=True)
    is_admin = Column(Boolean, default=False, nullable=False)

    devices = relationship("Device", secondary=user_devices, back_populates="users")


class Device(Base):
    __tablename__ = "devices"

    id = Column(Integer, primary_key=True)
    mac_address = Column(String, unique=True, index=True, nullable=False)
    display_name = Column(String, nullable=False)
    is_online = Column(Boolean, default=False, nullable=False)

    users = relationship("User", secondary=user_devices, back_populates="devices")
