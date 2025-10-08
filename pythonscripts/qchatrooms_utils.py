from fastapi import Form
import time
from pythonscripts.qchatrooms_db_utils import save_qchatroom
from pythonscripts.db_utils import return_qnickname

async def add_qchatroom( 
                             quser_id: int,
                             qchatroomname: str = Form(...)) -> bool:
    
    try:  
         unix_timestamp = int(time.time())
         qmanagernickname = await return_qnickname(quser_id)
         if await save_qchatroom(quser_id,qmanagernickname,qchatroomname,unix_timestamp):
             return True
         else:
             return False  
    except Exception as e:
         print(e)
         return False



