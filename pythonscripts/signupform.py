from fastapi import Form,File, UploadFile
import time
from pythonscripts.db_utils import is_qnickname_db,add_quser,is_qname_db
from pythonscripts.image_utils import load_image
from pythonscripts.password_manager import hash_password
from pythonscripts.falcon512_utils import create_keypairs

async def singnupform( 
                      qname: str = Form(...), 
                      password: str = Form(...),
                      qnickname: str = Form(...), 
                      imange: UploadFile = File(...)):
    try: 
        qavatar = await load_image(imange)
        
    except Exception as e:
        return [ False, "Image was not uploaded" ]

    try:
       if await is_qname_db(qname):
        return  [ False, "This username is taken" ]
    
    except Exception as e:
      return [ False, "Username was not uploaded" ]

    try:
       if await is_qnickname_db(qnickname):
        return  [ False, "This nickname is taken" ]
    
    except Exception as e:
      return [ False, "Nickname was not uploaded" ]
    
    try:
        qpassword_hash = hash_password(password)
    except Exception as e:
      return [ False, "Try another password" ]
    
    try:
            unix_timestamp = int(time.time())
            pk,sk = create_keypairs()
            is_quser_add = await add_quser(qname, qpassword_hash, qnickname , qavatar, pk, sk,unix_timestamp)
            if is_quser_add: return [ True, sk ]
            else: return [ False, "Error 404" ]
    except Exception as e:
            return [ False, "Please try again" ]
