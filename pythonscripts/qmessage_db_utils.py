from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker,declarative_base
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import select,text,delete,update
from sqlalchemy import Column, Integer, Text, CHAR, TIMESTAMP, func,ForeignKey, Boolean
from sqlalchemy.dialects.postgresql import UUID
import uuid

DATABASE_URL = "postgresql+asyncpg://postgres:gero@localhost:5432/qflas"
Base = declarative_base()

class QMessages(Base):
    __tablename__ = 'qmessages'

    qmessageuuid = Column(Text, primary_key=True)
    quser = Column(Integer, ForeignKey("qusers.id"))
    quser_nickname = Column(CHAR(60), nullable=False)
    qchatroomuuid = Column( UUID(as_uuid=True),ForeignKey("qchatrooms.qchatroomuuid"))
    qmessage = Column(CHAR(60), nullable=False)
    was_send = Column(TIMESTAMP, server_default=func.current_timestamp())
    report =  Column(Boolean, nullable=False, default=False, server_default="false")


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



async def save_qmessage(
    quser: int,
    quser_nickname: str,
    qmessage: str,
    qchatroomuuid: bytes,
    was_send: int
) -> bool:
    async with async_session() as session:

        try:
            
            insert_query = text("""
                INSERT INTO qmessages(quser,quser_nickname, qmessage, qchatroomuuid, was_send)
                VALUES (:quser, :quser_nickname, :qmessage, :qchatroomuuid, :was_send)
            """)

            # Execute the insert
            await session.execute(insert_query, {
                "quser": quser, #user_id
                "quser_nickname": quser_nickname,
                "qchatroomuuid": uuid.UUID(qchatroomuuid),
                "qmessage": qmessage,
                "was_send": was_send
            })

            # Commit transaction
            await session.commit()
            return True

        except Exception as e:
            await session.rollback()
            return False
        

async def  load_qmessages_chatrooms(qroomuuid: str):
    async with async_session() as session:
        result = await session.execute(
            select(
            QMessages.quser_nickname,
            QMessages.qmessage
        ).where(QMessages.qchatroomuuid == uuid.UUID(qroomuuid))
         .order_by(QMessages.was_send.asc())
        )
        rows = result.fetchall()
        data = [
        {
            "quser_nickname": row.quser_nickname,
            "qmessage": str(row.qmessage),
        }
        for row in rows
        ]
        return data