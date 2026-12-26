from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base


class URL(Base):
    __tablename__ = "urls"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    long_url: Mapped[str] = mapped_column(unique=True, nullable=False)
    slug: Mapped[str] = mapped_column(unique=True)
    clicks: Mapped[int] = mapped_column(default=0)