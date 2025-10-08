from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker,declarative_base
from sqlalchemy.exc import SQLAlchemyError
import base64
from sqlalchemy import select,text,update,delete
from sqlalchemy import Column, Integer, Text, CHAR, LargeBinary, TIMESTAMP, func
from typing import Tuple
from pythonscripts.password_manager import hash_password

DATABASE_URL = "postgresql+asyncpg://postgres:gero@localhost:5432/qflas"
Base = declarative_base()

class QUser(Base):
    __tablename__ = 'qusers'

    id = Column(Integer, primary_key=True)
    qname = Column(Text, nullable=False)
    qpassword_hash = Column(Text, nullable=False)
    qnickname = Column(CHAR(60), nullable=False)
    qavatar = Column(LargeBinary, nullable=True)
    pk = Column(LargeBinary, nullable=False)
    sk = Column(LargeBinary, nullable=True)
    qsignup = Column(TIMESTAMP, server_default=func.current_timestamp())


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


async def add_quser(
    qname: str,
    qpassword_hash: str,
    qnickname: str,
    qavatar_base64: str,
    pk: bytes,
    sk: bytes,
    unix_timestamp: int
) -> bool:
    async with async_session() as session:
       
        try:
            
            # Decode Base64 avatar to bytes
            qavatar_bytes = base64.b64decode(qavatar_base64)

            # Use SQLAlchemy text() for raw SQL with bind params
            insert_query = text("""
                INSERT INTO qusers(qname, qpassword_hash, qnickname, qavatar, pk, sk, qsignup)
                VALUES (:qname, :qpassword_hash, :qnickname, :qavatar, :pk, :sk, :qsignup)
            """)

            # Execute the insert
            await session.execute(insert_query, {
                "qname": qname,
                "qpassword_hash": qpassword_hash,
                "qnickname": qnickname,
                "qavatar": qavatar_bytes,
                "pk": pk,
                "sk": sk,
                "qsignup": unix_timestamp
            })

            # Commit transaction
            await session.commit()
            return True

        except Exception as e:
            await session.rollback()
            return False



async def user_exists_db(qname: str, qpassword_hash: str) -> bool:
    async with async_session() as session:
        result = await session.execute(
            select(QUser).where(
                (QUser.qname == qname) & (QUser.qpassword_hash == qpassword_hash)
            )
        )

        return result.scalar_one_or_none() is not None
    


async def is_qnickname_db(qnickname: str) -> bool:
    async with async_session() as session:
        result = await session.execute(
            select(QUser).where(
                (QUser.qnickname == qnickname)
            )
        )

        return result.scalar_one_or_none() is not None
    


async def is_qname_db(qname: str) -> bool:
    async with async_session() as session:
        result = await session.execute(
            select(QUser).where(
                (QUser.qname == qname)
            )
        )

        return result.scalar_one_or_none() is not None
    


async def search_qpassword(qname: str) -> str | None:
    async with async_session() as session:
        result = await session.execute(
            select(QUser.qpassword_hash).where(
                (QUser.qname == qname)
            )
        )

        return result.scalar_one_or_none()
    


async def search_id(qname: str) -> str | None:
    async with async_session() as session:
        result = await session.execute(
            select(QUser.id).where(
                (QUser.qname == qname)
            )
        )

        return result.scalar_one_or_none()
     


async def get_user_profile(id: int) -> Tuple[str, str]:
    async with async_session() as session:
        result = await session.execute(
            select(QUser.qnickname, QUser.qavatar).where(QUser.id == id)
        )
        row = result.one_or_none()
        if row:
            nickname, avatar_b64 = row

            b64 = base64.b64encode(avatar_b64).decode('utf-8')   # encode then decode
            avatar = "data:image/webp;base64," + b64

            return nickname , avatar
        return None


async def return_qnickname(id: int) -> str:
    async with async_session() as session:
        result = await session.execute(
            select(QUser.qnickname).where(QUser.id == id)
        )
    return result.scalar_one_or_none()

async def return_sk(id: int) -> bytes | None:
    async with async_session() as session:
        result = await session.execute(
            select(QUser.sk).where(
                (QUser.id == id)
            )
        )
    try:
       return result.scalar_one_or_none()
    except TypeError:
        return None
    


async def return_pk(id: int) -> bytes | None:
    async with async_session() as session:
        result = await session.execute(
            select(QUser.pk).where(
                (QUser.id == id)
            )
        )
    try:
       return result.scalar_one_or_none()
    except TypeError:
        return None



async def delete_sk(id: int) -> bool:
    try:
        async with async_session() as session:
            async with session.begin(): 
                result = await session.execute(
                    update(QUser)
                    .where(QUser.id == id)
                    .values(sk=None)
                )
            return result.rowcount > 0
    except SQLAlchemyError as e:
        return False
    


async def save_sk(id: int,sk: bytes) -> bool:
    try:
        sk_bytes = base64.b64decode(sk)
        async with async_session() as session:
            async with session.begin(): 
                result = await session.execute(
                    update(QUser)
                    .where(QUser.id == id)
                    .values(sk=sk_bytes)
                )
            return result.rowcount > 0
    except SQLAlchemyError as e:
        return False
    
    
async def change_qname(id: int,newqname: str) -> bool:
    try:
        async with async_session() as session:
            async with session.begin(): 
                result = await session.execute(
                    update(QUser)
                    .where(QUser.id == id)
                    .values(qname=newqname)
                )
            return result.rowcount > 0
    except SQLAlchemyError as e:
        return False
    

    
async def change_qpassword(id: int, newqpassword: bytes) -> bool:
    try:
        async with async_session() as session:
            async with session.begin(): 
                result = await session.execute(
                    update(QUser)
                    .where(QUser.id == id)
                    .values(qpassword_hash=hash_password(newqpassword))
                )
            return result.rowcount > 0
    except SQLAlchemyError as e:
        return False


async def change_qavatar(id: int, qavatar: str) -> bool:
    try:
        async with async_session() as session:
            async with session.begin(): 
                result = await session.execute(
                    update(QUser)
                    .where(QUser.id == id)
                    .values(qavatar=base64.b64decode(qavatar))
                )
            return result.rowcount > 0
    except SQLAlchemyError as e:
        return False
    

async def delete_quser(id: int) -> bool:
    try:
        async with async_session() as session:
            async with session.begin():
                result = await session.execute(
                    delete(QUser).where(QUser.id == id)
                )
            return result.rowcount > 0
    except SQLAlchemyError:
        return False



