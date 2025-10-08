from passlib.context import CryptContext
from pythonscripts.db_utils import get_user_profile
from typing import Tuple


pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")


async def fetch_user(id:int)->Tuple [str,str]:
      header="data:image/webp;base64,"

      #A black imange mean error in fetching the users data
      error = header + "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8Xw8AAgMBAfeM6j8AAAAASUVORK5CYII="
      try:

         nick , imange = await get_user_profile(id)
         return await get_user_profile(id)
            
      except Exception as e:
            return "Error", error 