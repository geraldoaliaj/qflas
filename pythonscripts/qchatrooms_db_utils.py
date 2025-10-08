from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker,declarative_base
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import select,text,delete,update
from sqlalchemy import Column, Integer, Text, CHAR, TIMESTAMP, func,ForeignKey
from sqlalchemy.dialects.postgresql import UUID
import uuid

DATABASE_URL = "postgresql+asyncpg://postgres:gero@localhost:5432/qflas"
Base = declarative_base()

class QChatRoom(Base):
    __tablename__ = 'qchatrooms'

    qchatroom_sn = Column(Integer,nullable=False)
    qchatroomuuid = Column( UUID(as_uuid=True),primary_key=True)
    qmanager_id = Column(Integer, ForeignKey("qusers.id"))
    qmanagernickname = Column(CHAR(60), nullable=False)
    qchatroomname = Column(Text, nullable=False)
    qusers = Column(Integer,nullable=False)
    creation_day = Column(TIMESTAMP, server_default=func.current_timestamp())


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



async def save_qchatroom(
    qmanager_id: str,
    qmanagernickname: str,
    qchatroomname: str,
    unix_timestamp: int
) -> bool:
    async with async_session() as session:
       
        try:
            
            insert_query = text("""
                INSERT INTO qchatrooms(qmanager_id, qmanagernickname ,qchatroomname, creation_day)
                VALUES (:qmanager_id, :qmanagernickname, :qchatroomname, :creation_day)
            """)

            # Execute the insert
            await session.execute(insert_query, {
                "qmanager_id": qmanager_id,
                "qmanagernickname": qmanagernickname,
                "qchatroomname": qchatroomname,
                "creation_day": unix_timestamp
            })

            # Commit transaction
            await session.commit()
            return True

        except Exception as e:
            await session.rollback()
            return False
        

async def get_qchatrooms():
    async with async_session() as session:
        stmt = select(
            QChatRoom.qchatroom_sn,
            QChatRoom.qchatroomuuid,
            QChatRoom.qmanagernickname,
            QChatRoom.qchatroomname,
            QChatRoom.qusers
        )
        result = await session.execute(stmt)
        data = [
            {
                "qchatroom_sn": row.qchatroom_sn,
                "qchatroomuuid": str(row.qchatroomuuid),
                "qmanagernickname": row.qmanagernickname,
                "qchatroomname": row.qchatroomname,
                "qusers": row.qusers
            }
            for row in result.fetchall()
        ]
        return data


async def  load_qusers_chatrooms(user_id: int):
    async with async_session() as session:
        result = await session.execute(
            select(
            QChatRoom.qchatroom_sn,
            QChatRoom.qchatroomuuid,
            QChatRoom.qmanagernickname,
            QChatRoom.qchatroomname,
            QChatRoom.qusers
        ).where(QChatRoom.qmanager_id == user_id)
        )
        rows = result.fetchall()
        data = [
        {
            "qchatroom_sn": row.qchatroom_sn,
            "qchatroomuuid": str(row.qchatroomuuid),
            "qmanagernickname": row.qmanagernickname,
            "qchatroomname": row.qchatroomname,
            "qusers": row.qusers
        }
        for row in rows
        ]
        return data


async def delete_qchatroom_from_db(qchatroom_uuid: str) -> bool:
    try:
        async with async_session() as session:
            async with session.begin():
                result = await session.execute(
                    delete(QChatRoom).where(QChatRoom.qchatroomuuid == uuid.UUID(qchatroom_uuid))
                )
            return result.rowcount > 0
    except SQLAlchemyError:
        return False
    


async def increase_qusers(qchatroom_uuid: str):

    async with async_session() as session:
     stmt = (
         update(QChatRoom)
        .where(QChatRoom.qchatroomuuid == uuid.UUID(qchatroom_uuid))
        .values(qusers=QChatRoom.qusers + 1)
     )
     result = await session.execute(stmt)
     await session.commit()
     return result.rowcount > 0
    

async def decrease_qusers(qchatroom_uuid: str) -> bool:
    async with async_session() as session: 
        stmt = (
            update(QChatRoom)
            .where(
                QChatRoom.qchatroomuuid == uuid.UUID(qchatroom_uuid),
                QChatRoom.qusers >= 0 
            )
            .values(qusers=QChatRoom.qusers - 1)
        )
        result = await session.execute(stmt)
        await session.commit()
        return result.rowcount > 0