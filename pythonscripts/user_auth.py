from pythonscripts.db_utils import search_qpassword
from pythonscripts.password_manager import verify_password

async def login(password: str,username: str)-> bool:
    try:
        if verify_password(password,
                           await search_qpassword(username) ):
            return True
        else:
            return False
    except Exception as e:
            return False