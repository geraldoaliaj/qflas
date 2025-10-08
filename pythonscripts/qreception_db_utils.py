from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker,declarative_base
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import select,text,delete
from sqlalchemy import Column, Integer, Text,TIMESTAMP, func,ForeignKey,LargeBinary
from sqlalchemy.dialects.postgresql import UUID
from typing import Tuple
import uuid

DATABASE_URL = "postgresql+asyncpg://postgres:gero@localhost:5432/qflas"
Base = declarative_base()

class QReception(Base):
    __tablename__ = 'qreception'

    quser = Column(Integer, ForeignKey("qusers.id"))
    qchatroomuuid = Column(UUID(as_uuid=True),ForeignKey("qchatrooms.qchatroomuuid"))
    qchekin = Column(TIMESTAMP, server_default=func.current_timestamp(),primary_key=True)
    pk = Column(LargeBinary, nullable=False)
    sk = Column(LargeBinary, nullable=False)


engine = create_async_engine(
    DATABASE_URL,
    echo= False,
    pool_size=10,
    max_overflow=20,
    pool_timeout=30,
    pool_recycle=1800,
)

async_session = sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)



async def save_chekin(
    quser: str,
    qchatroomuuid: str,
    unix_timestamp: int,
    pk: bytes,
    sk: bytes
) -> bool:
    async with async_session() as session:
       
        try:
            
            insert_query = text("""
                INSERT INTO qreception(quser, qchatroomuuid, qchekin, pk, sk)
                VALUES (:quser, :qchatroomuuid, :unix_timestamp, :pk, :sk)
            """)

            # Execute the insert

            await session.execute(insert_query, {
                "quser": quser,
                "qchatroomuuid": uuid.UUID(qchatroomuuid),
                "unix_timestamp": unix_timestamp,
                "pk": pk,
                "sk": sk
            })


            # Commit transaction
            await session.commit()
            return True

        except Exception as e:
            await session.rollback()
            return False
        

async def return_online_users( qchatroomuuid: str):
    async with async_session() as session:
        result = await session.execute(
            select(
            QReception.quser,
        ).where(QReception.qchatroomuuid == uuid.UUID(qchatroomuuid))
        )
    rows = result.fetchall()
    data = [
    {
        "quser_id": row.quser,
    }
    for row in rows
    ]
    return data


async def return_qroomuuid(user_id: int) -> str:
        try:
            async with async_session() as session:
                async with async_session() as session:
                    quuid = uuid.uuid4()
                    quuid = await session.execute(
                        select(QReception.qchatroomuuid).where(
                            (QReception.quser == user_id)
                        )
                    )
                    return str(quuid.scalar_one_or_none())
        except SQLAlchemyError:
         return None    


async def checkout_qchatroom(user_id: int) -> bool:
    try:
        async with async_session() as session:
            async with session.begin():
                    result = await session.execute(
                        delete(QReception).where(QReception.quser == user_id)
                    )
            return result.rowcount > 0
    except SQLAlchemyError:
        return False

    

async def return_sk_reception(id: int) -> bytes | None:
    async with async_session() as session:
        result = await session.execute(
            select(QReception.sk).where(
                (QReception.quser == id)
            )
        )
    try:
       return result.scalar_one_or_none()
    except TypeError:
        return None
    


async def return_pk_reception(id: int) -> bytes | None:
    async with async_session() as session:
        result = await session.execute(
            select(QReception.pk).where(
                (QReception.quser == id)
            )
        )
    try:
       return result.scalar_one_or_none()
    except TypeError:
        return None