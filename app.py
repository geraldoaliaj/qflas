from pythonscripts.user_auth import login
from pythonscripts.db_utils import search_id,return_sk,delete_sk,save_sk,is_qname_db,change_qname,change_qpassword,change_qavatar,delete_quser,return_pk,return_qnickname
from pythonscripts.qchatrooms_utils import add_qchatroom
from pythonscripts.falcon512_utils import is_msg_valid
from pythonscripts.qreception_db_utils import save_chekin,return_online_users,checkout_qchatroom,return_pk_reception,return_sk_reception,return_qroomuuid
from pythonscripts.qchatrooms_db_utils import get_qchatrooms,load_qusers_chatrooms,delete_qchatroom_from_db,increase_qusers,decrease_qusers
from pythonscripts.qmessage_db_utils import save_qmessage,load_qmessages_chatrooms
from pythonscripts.token_handler import create_access_token,verify_token
from fastapi import FastAPI, Request, Form,File, UploadFile,WebSocket, WebSocketDisconnect,Query
from fastapi.responses import HTMLResponse,Response
from fastapi.templating import Jinja2Templates
from fastapi.responses import RedirectResponse,StreamingResponse
from starlette.status import HTTP_302_FOUND
from pythonscripts.signupform import singnupform
import time
import asyncio
import asyncpg
import json
from pythonscripts.user_handler import fetch_user
from pythonscripts.image_utils import load_image
from contextlib import asynccontextmanager
from pythonscripts.openai_utils import ai_answer
from pythonscripts.rabbittmq_agent import rabbitmq_agent,stream_messages



DATABASE_URL = "postgres://postgres:gero@localhost:5432/qflas"
RABBITMQ_URL = "amqp://guest:guest@localhost/"
templates = Jinja2Templates(directory="templates")
clients = set()
clients_manage_rooms = set()
clients_manage_qmessages = set()



@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup logic
    try:
        app.state.db = await asyncpg.connect(dsn=DATABASE_URL)
        # Optionally: start background tasks here

        yield  # App is now ready to serve requests

        # Shutdown logic
        await app.state.db.close()
    finally:
        # Shutdown logic
        await  app.state.db.close()
    

app = FastAPI(lifespan=lifespan)


async def verifay_endpoint_access(request: Request)-> str|None:

    try:
            token = request.cookies.get("access_token")

            if not token:
                return None

            payload = verify_token(token)
            if not payload:
                
                return None
            
            return payload["user_id"] 
           
    
    except Exception as e:
        return None
    
async def verifay_endpoint_access_websocket(token: str)-> str|None:

    try:
            if not token:
                return None

            payload = verify_token(token)
            if not payload:
                
                return None
            
            return payload["user_id"] 
           
    
    except Exception as e:
        return None


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request, "message": ""})



@app.post("/auth", response_class=HTMLResponse)
async def auth(request: Request, username: str = Form(...), password: str = Form(...), action: str = Form(...)):
    if action == "login":
        if await login( password , username ):
            try:
                token = create_access_token(data = {"user_id": await search_id(username)})
                response = RedirectResponse("/lobby", status_code=HTTP_302_FOUND)
                response.set_cookie(
                    key="access_token",
                    value=token,
                    httponly=False,
                    secure=False,         # Only send over HTTPS // add production
                    samesite="strict",   # Protect against CSRF
                    max_age=60 * 180      # 3 hour
                )
                return response
            except Exception as e:
                return templates.TemplateResponse("index.html", {"request": request, "message": "Token faill"})
        else:
           return templates.TemplateResponse("index.html", {"request": request, "message": "Login faill"})

    elif action == "signup":
           return RedirectResponse("/signupform", status_code=HTTP_302_FOUND)


@app.get("/signupform", response_class=HTMLResponse)
async def signup_form(request: Request):
    return templates.TemplateResponse("signupform.html", {"request": request})

@app.post("/signup",response_class=HTMLResponse)
async def signupform(request: Request,
                     username: str = Form(...),
                     password: str = Form(...) ,
                     nickname: str = Form(...), 
                     image: UploadFile = File(...), 
                     action: str = Form(...)):
    
    result , functionMes = await singnupform(username, password, nickname, image)
    if result:
      response = await auth(request,username,password,"login")
      return response
    else:
       return templates.TemplateResponse("signupform.html", {"request": request,"message": functionMes})
     


@app.get("/lobby", response_class=HTMLResponse)
async def manage_rooms(request: Request):
    user_id = await verifay_endpoint_access(request)
    if not user_id:
       return RedirectResponse("/", status_code=HTTP_302_FOUND)
    
    username , avatar = await fetch_user(user_id) 
    return templates.TemplateResponse("lobby.html", {
        "request": request,
        "username": username,
        "avatar_url": avatar
    })



@app.post("/managingrooms", response_class=HTMLResponse)
async def manage_personal_rooms(request: Request):
    user_id = await verifay_endpoint_access(request)
    if not user_id:
       return RedirectResponse("/", status_code=HTTP_302_FOUND)
        
    username , avatar = await fetch_user(user_id) 
    return templates.TemplateResponse("managingrooms.html", {
        "request": request,
        "username": username,
        "avatar_url": avatar
    })
    

@app.post("/accountSettings", response_class=HTMLResponse)
async def account_settings(request: Request):
    user_id = await verifay_endpoint_access(request)
    if not user_id:
       return RedirectResponse("/", status_code=HTTP_302_FOUND)
        
    username , avatar = await fetch_user(user_id) 
    return templates.TemplateResponse("account_settings.html", {
        "request": request,
        "username": username,
        "avatar_url": avatar
    })
    

@app.get("/logout")
def logout(request: Request):
    response = templates.TemplateResponse("logout.html", {"request": request})
    response.delete_cookie(key="access_token")
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, proxy-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


@app.get("/dowloand_sk")
async def download_sk(request: Request):
    user_id = await verifay_endpoint_access(request)
    if not user_id:
       return RedirectResponse("/", status_code=HTTP_302_FOUND)
    
    progres_message = ""
    message = await return_sk(user_id)
    # Return as downloadable file
    if message is not None:
            response = StreamingResponse(
                iter([message]),
                media_type="text/plain",
            )
            response.headers["Content-Disposition"] = "attachment; filename=sk_do-not-delete.txt"
            return response
    else:
            progres_message = "Private key is not in Qflas."
    
    username , avatar = await fetch_user(user_id)         
    response = templates.TemplateResponse("account_settings.html", {
                "request": request,
                "message":progres_message,
                "username": username,
                "avatar_url": avatar})
    return response


@app.get("/delete_sk_from_db")
async def delete_sk_from_db(request: Request):
    progres_message = ""
    try:
        user_id = await verifay_endpoint_access(request)
        if not user_id:
         return RedirectResponse("/", status_code=HTTP_302_FOUND)
        
        message = await return_sk(user_id)

        if message is not None:
            response = StreamingResponse(
                iter([message]),
                media_type="text/plain",
            )

            if await delete_sk(user_id):
              response.headers["Content-Disposition"] = "attachment; filename=sk_do-not-delete.txt"
              return response
            
    except Exception as e:
           progres_message = "Private key is not store in Qflas."
    
    progres_message = "Private key is not in Qflas."
    
    username , avatar = await fetch_user(user_id)         
    response = templates.TemplateResponse("account_settings.html", {
                "request": request,
                "message":progres_message,
                "username": username,
                "avatar_url": avatar})
    return response


@app.post("/upload_sk")
async def upload_sk_machine(request: Request,file: UploadFile = File(...),action: str = Form(...)):
    message = "The secret key is saved to the browser"
    try:
        can_save_sk = False
        user_id = await verifay_endpoint_access(request)
        if not user_id:
            return RedirectResponse("/", status_code=HTTP_302_FOUND)
        
        sk_in_bytes = await file.read()
        text = sk_in_bytes
        if text is None or not text.strip() or len(text)>10000:
            message = "The file is empty or invalid.Please upload a valid file."
        else:
            can_save_sk = True

    except Exception as e:
         message = 'Error please try again'

    if can_save_sk and action == "to_qflas":
         try:
             if await save_sk(user_id,text):
                message = "The secret key is saved to the qflas"
             else: message = "The secret key is not saved to the qflas, please try again"
         except Exception as e:
             message = "The secret key is not saved to the qflas, please try again"

    username , avatar = await fetch_user(user_id)         
    response = templates.TemplateResponse("account_settings.html", {
                    "request": request,
                    "message":message,
                    "username": username,
                    "avatar_url": avatar})

    if can_save_sk and action == "to_browser":
        response.set_cookie(
                key="qsecret_key",
                value=text,
                httponly=True,   
                max_age=60 * 180 , 
                samesite="lax",    
                secure=True       
            )
    
    return response



@app.post("/update_qusername")
async def update_qusername(request: Request,newusername: str = Form(...)):

    user_id = await verifay_endpoint_access(request)
    if not user_id:
        return RedirectResponse("/", status_code=HTTP_302_FOUND)
    
    if await is_qname_db(newusername) or (len(newusername)>1000 or len(newusername)==0) :
        message = "This username can not be use"
    else:
        try:
            if await change_qname(user_id,newusername):
                message = f'User name was change to {newusername}'
            else:
                message = 'User name was not change'
        except Exception as e:
             message = 'Error please try again'    
      

    username , avatar = await fetch_user(user_id)         
    response = templates.TemplateResponse("account_settings.html", {
                    "request": request,
                    "message":message,
                    "username": username,
                    "avatar_url": avatar})
    return response



@app.post("/update_qpassword")
async def update_qpassword(request: Request,newqpassword: str = Form(...)):

    user_id = await verifay_endpoint_access(request)
    if not user_id:
        return RedirectResponse("/", status_code=HTTP_302_FOUND)
    
    if len(newqpassword)==0:
        message = "This password can not be use"
    else:
        try:
            if await change_qpassword(user_id,newqpassword):
                message = f'Password was change to {newqpassword}'
            else:
                message = 'Password was not change'
        except Exception as e:
             message = 'Error please try again'    
      

    username , avatar = await fetch_user(user_id)         
    response = templates.TemplateResponse("account_settings.html", {
                    "request": request,
                    "message":message,
                    "username": username,
                    "avatar_url": avatar})
    return response

@app.post("/update_qavatar")
async def update_qavatar(request: Request,image: UploadFile = File(...)):

    user_id = await verifay_endpoint_access(request)
    if not user_id:
        return RedirectResponse("/", status_code=HTTP_302_FOUND)
    if image is None:
        message = "Please uploand an imange"
    else:
        try:
            if await change_qavatar(user_id,await load_image(image)):
                message = 'Your Qflas avatar change'
            else:
                message = 'Your Qflas avatar has not change'
        except Exception as e:
             message = 'Error please try again'    
      

    username , avatar = await fetch_user(user_id)         
    response = templates.TemplateResponse("account_settings.html", {
                    "request": request,
                    "message":message,
                    "username": username,
                    "avatar_url": avatar})
    return response

@app.post("/delete_qflasAccount")
async def delete_qflas_user(request: Request):

    user_id = await verifay_endpoint_access(request)
    if not user_id:
        return RedirectResponse("/", status_code=HTTP_302_FOUND)
    
    try:
        if await delete_quser(user_id):
           return RedirectResponse("/logout", status_code=HTTP_302_FOUND)
        else:
            message = 'Error please try again'  
    except Exception as e:
        message = 'Error please try again' 
    
    username , avatar = await fetch_user(user_id)         
    response = templates.TemplateResponse("account_settings.html", {
                    "request": request,
                    "message":message,
                    "username": username,
                    "avatar_url": avatar})
    return response

@app.post("/create_newqchatroom")
async def create_newqchatroom(request: Request, qchatroomname: str = Form(...)):
    
    try:
        user_id = await verifay_endpoint_access(request)
        if not user_id:
            return RedirectResponse("/", status_code=HTTP_302_FOUND)
        
        if await add_qchatroom(user_id,qchatroomname):
            message = f'Room {qchatroomname} is been create'
        else:
           message = 'Error please try again' 
    except Exception as e:
        message = 'Error please try again' 
    

    username , avatar = await fetch_user(user_id)         
    response = templates.TemplateResponse("managingrooms.html", {
                    "request": request,
                    "message":message,
                    "username": username,
                    "avatar_url": avatar})
    return response
   
    

@app.delete("/delete_qchatroom/{chatroom_uuid}")
async def delete_chatroom(chatroom_uuid: str):
    if not await delete_qchatroom_from_db(chatroom_uuid):
         return {"message":"Error please try again"}
    return {"message": "Chatroom deleted successfully"}


@app.post("/chekin_qchatroom/{qchatroom_name}")
async def enter_qchatroom(request: Request,
                          qchatroom_name: str, 
                          qchatroom_uuid: str = Form(...)):

    message = f'Conect to {qchatroom_name}'
    http = 'lobby.html'
    has_sk = True
    user_id = await verifay_endpoint_access(request)
    if not user_id:
        return RedirectResponse("/", status_code=HTTP_302_FOUND)
    try:
        qsecret_key = request.cookies.get("qsecret_key")    
        if qsecret_key is None:
            qsecret_key = await return_sk(user_id)
        if qsecret_key is None:
           message = 'Please uploand your sk' 
           has_sk = False
    except Exception as e:
         message = 'Please uploand your sk' 
         has_sk = False
    
   
    if has_sk:
        try:
            unix_timestamp = int(time.time())
            if not await save_chekin(user_id, qchatroom_uuid, unix_timestamp, await return_pk(user_id), qsecret_key):
                message = "Erro please try again later"
                raise ValueError("Erro please try again later")
               
            if not await increase_qusers(qchatroom_uuid):
                message = "Erro please try again later"
                raise ValueError("Erro please try again later")
            
            http = f'chekin_qchatroom.html'    
        except Exception as e:
            message = "Erro please try again later"

    #Value that control the auto scroll 
    #to the last message
    visit_room = "visit_"+qchatroom_uuid
    print(visit_room)
    username , avatar = await fetch_user(user_id)         
    response = templates.TemplateResponse(http, {
                            "request": request,
                            "qchatroom_name": qchatroom_name,
                            "qchatroom_uuid": qchatroom_uuid,
                            "message":message,
                             visit_room: 'false',
                            "username": username,
                            "avatar_url": avatar})
    return response
    
#To handel the back and forth of broswer arrows
@app.get("/chekin_qchatroom/{qchatroom_name}")
async def enter_qchatroom(request: Request):
    user_id = await verifay_endpoint_access(request)
    if not user_id:
        return RedirectResponse("/", status_code=HTTP_302_FOUND)
    username , avatar = await fetch_user(user_id)         
    response = templates.TemplateResponse('lobby.html', {
                            "request": request,
                            "username": username,
                            "avatar_url": avatar})
    return response


@app.post("/messaging_broker")
async def messaging_broker(request: Request,newqmessage: str = Form(...)):
    user_id = await verifay_endpoint_access(request)
    if not user_id:
        return RedirectResponse("/", status_code=HTTP_302_FOUND)

    msg_validation = is_msg_valid(newqmessage, await return_pk_reception(user_id), await  return_sk_reception(user_id))
   
    if msg_validation:
            quser_nickname = await return_qnickname(user_id)
            qroomuuid = await return_qroomuuid(user_id)
            was_send = int(time.time())
            try:
                    await save_qmessage(user_id,quser_nickname, newqmessage, qroomuuid, was_send)

                # Broadcast to RabbitMQ
                    await rabbitmq_agent.publish(
                        qroomuuid,
                        json.dumps({
                            "quser_nickname": quser_nickname,
                            "qmessage": newqmessage,
                        })
                    )
            except Exception as e:
                return Response(status_code=404)
            
    return Response(status_code=200)
   
@app.post("/open_AI")
async def open_AI(request: Request,question: str = Form(...)):
    user_id = await verifay_endpoint_access(request)
    if not user_id:
        return RedirectResponse("/", status_code=HTTP_302_FOUND)
    
    openAI_answer =  await ai_answer(question)  # your async function
    return {"answer": openAI_answer}


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    clients.add(websocket)
    try:
        token =  websocket.cookies.get("access_token")
        user_id = await verifay_endpoint_access_websocket(token)
        if not user_id:
             clients.remove(websocket)
        else:                       
                try:
                    #Check is the quser is ofline on the room
                    check_out_room =  await return_qroomuuid(user_id)
                    if check_out_room is not None:
                        if await checkout_qchatroom(user_id):
                            try:
                              await decrease_qusers(check_out_room)
                            except Exception as e:
                                #This is just when the counter for users
                                #is under zero
                                pass
                        
                    while True: 
                        await asyncio.sleep(1) 
                        chatrooms = await get_qchatrooms()
                        await websocket.send_json({"chatrooms": chatrooms})
                except WebSocketDisconnect:
                    clients.discard(websocket)
    except Exception as e:
         clients_manage_rooms.discard(websocket)


@app.websocket("/ws_manage_rooms")
async def websocket_endpoint__manage_rooms(websocket: WebSocket):
    await websocket.accept()
    clients_manage_rooms.add(websocket)
    try:
        token =  websocket.cookies.get("access_token")
        user_id = await verifay_endpoint_access_websocket(token)
        if not user_id:
             clients_manage_rooms.remove(websocket)
        else:    
            try:
                while True:
                    chatrooms = await load_qusers_chatrooms(user_id)
                    await websocket.send_json({"chatrooms": chatrooms})
            except WebSocketDisconnect:
                clients_manage_rooms.remove(websocket)
                
    except Exception as e:
         clients_manage_rooms.remove(websocket)




@app.websocket("/ws_oline_qusers")
async def websocket_endpoint__manage_rooms(websocket: WebSocket,qchatroom_uuid: str = Query(...)):
    await websocket.accept()
    clients_manage_rooms.add(websocket)
    try:
        token =  websocket.cookies.get("access_token")
        user_id = await verifay_endpoint_access_websocket(token)
        if not user_id:
             clients_manage_rooms.remove(websocket)
        else:    
            try:
                while True:
                    qusers = await return_online_users(qchatroom_uuid)
                    users = []
                    for quser in qusers:
                        nick, image = await fetch_user(quser["quser_id"])  # await the coroutine
                        users.append({
                            "avatarUrl":image,
                            "name": nick
                        })

                    await websocket.send_json({"users": users})
            except WebSocketDisconnect:
                #Check is the quser is ofline on the room
                #If this conection close the user left the room
                #Handel gohst-users in the romms:
                if await checkout_qchatroom(user_id):
                    try:
                        await decrease_qusers(qchatroom_uuid)
                    except Exception as e:
                        #This is just when the counter for users
                        #is under zero
                        pass

                clients_manage_rooms.discard(websocket)
                RedirectResponse("/lobby", status_code=HTTP_302_FOUND)
                clients_manage_rooms.discard(websocket)
    except Exception as e:
          RedirectResponse("/lobby", status_code=HTTP_302_FOUND)
          clients_manage_rooms.discard(websocket)


#Websocket that hanbel the messaging 
@app.websocket("/ws_messaging_broker")
async def websocket_endpoint__manage_rooms(websocket: WebSocket, qchatroom_uuid: str = Query(...)):
    await websocket.accept()
    clients_manage_qmessages.add(websocket)
    try:
        token =  websocket.cookies.get("access_token")
        user_id = await verifay_endpoint_access_websocket(token)
        if not user_id:
             clients_manage_qmessages.remove(websocket)
        else:    
            try:
                #Loand all messages for first time
                qmessages = await load_qmessages_chatrooms(qchatroom_uuid)
                await websocket.send_json({"qmessages": qmessages})
                while True:
              
                    qmessages = await stream_messages(qchatroom_uuid)
                    await websocket.send_json({"qmessages": qmessages})
            except WebSocketDisconnect:
                clients_manage_qmessages.discard(websocket)
                RedirectResponse("/lobby", status_code=HTTP_302_FOUND)
                clients_manage_qmessages.discard(websocket)
    except Exception as e:
          RedirectResponse("/lobby", status_code=HTTP_302_FOUND)
          clients_manage_qmessages.discard(websocket)



