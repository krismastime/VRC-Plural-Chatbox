import json, asyncio, time, http.client, logging, threading, __main__
from pynput import mouse, keyboard
from http.cookiejar import Cookie, CookieJar
from datetime import timedelta, datetime
from libraries import websockets
from libraries.pythonosc import udp_client, dispatcher #ADD KEYBIND THINGS THOUGH THIS AND PYNPUT!!!!!
# dispatcher.map("/avatar/parameters/<command>", func())
import vrchatapi
from vrchatapi.api import authentication_api
from vrchatapi.api_client import ApiClient
from vrchatapi.configuration import Configuration
from vrchatapi.exceptions import UnauthorizedException
from vrchatapi.models.two_factor_auth_code import TwoFactorAuthCode
from vrchatapi.models.two_factor_email_code import TwoFactorEmailCode
from vrchatapi.api.users_api import UsersApi

global timeformat, pingtime, frontID, frontStart, message, chatbox, chatboxVisibility, timerVisibility, afk, aloop, vrc_loggedin, taskcancelled, cbx_unedited, client
client = udp_client.SimpleUDPClient("127.0.0.1",9000)
cbx_unedited = ""
timeformat = "digital"
pingtime = time.time()
frontID = []
frontStart = []
message = ""
chatbox = ""
timerVisibility = False
afk = False
aloop = ""
front = []
vrc_loggedin = False
taskcancelled = False

def update_avatar(avatar):
    global client
    try:
        log.emit("Updated avatar to "+avatar)
        client.send_message("/avatar/change",avatar)
    except Exception as e:
        log.emit("Unable to update avatar, ignoring.\n"+str(e))

async def update_chatbox(logger):
    global cbx, client
    while True:
        try:
            if chatboxVisibility == True:
                client.send_message("/chatbox/input",[cbx,True,False])
                if cbx != "":
                    logger.emit("Chatbox refreshed. (3s)")
            else:
                cbx = ""
                client.send_message("/chatbox/input",[cbx,True,False])
                while chatboxVisibility == False:
                    await asyncio.sleep(3)
        except Exception as e:
            cbx=""
            print("Unable to send chatbox update to OSC.")
            print(e)
        await asyncio.sleep(3)
    
async def fronter_format(fronters):
    global chatbox, cbx
    cbx = ""
    names = ""
    pronouns = ""
    for i in fronters:
        names = names+str(i)+"|"
        pronouns = pronouns+str(fronters[i]["pronouns"])+"|"
    names = names[:-1]
    pronouns = pronouns[:-1]
    try:
        update_avatar(fronters[i]["avatar"])
    except:
        return
    cbx = chatbox.replace("#fronter",names).replace("#pronouns",pronouns)
    cbxlog.emit(cbx)
    await asyncio.sleep(1)

async def chatbox_format(cbx):
    global chatbox
    chatbox = cbx
        
async def cancelcheck():
    while True:
        if taskcancelled == True:
            raise TerminateTG()
        await asyncio.sleep(1)

def time_text(whenfrom,timeformat):
    now = time.time()
    timespan = int(abs(now - (whenfrom)))
    delta = timedelta(seconds=timespan)
    if timeformat == "digital":
        fronttimespan = delta
    else:
        if timespan < 60:
            fronttimespan = "less than a minute"
        elif timespan > 60 and timespan < 3600:
            fronttimespan = str(timespan//60)+" mins"
        else:
            fronttimespan = str(timespan//3600)+" hrs "+str((timespan//60)-((timespan//3600)*60))+" mins"
    return str(fronttimespan)

def chat_format(i,fronters,pronouns):
    return i.replace("#fronter",fronters).replace("#pronouns",pronouns).replace("#time",time_text(max(frontStart),timeformat))

async def status_string(settings):
    global aloop, frontID

    try:
        current_user = vrc_login.current_user
        user_var = vrc_login.user_var
        while True:
            try:
                await asyncio.sleep(70)
                status = settings["chatboxes"]["status"] #Edit this to allow for more than 1 fronter, frontID is a list, check for list length
                status = status.replace("#fronter",str(settings["memberdict"][frontID[0]]["name"])).replace("#pronouns",str(settings["memberdict"][frontID[0]]["pronouns"]))
                request = {'statusDescription':status}
                print(request)
                user_var.update_user(user_id=settings["vrc_info"]["vrc_userid"],update_user_request=request)
            except Exception as e:
                print(e)
                await asyncio.sleep(10)
    except:
        print("Lost connection to VRChat API")

class read_options_from_ui:

    default_settings = {
        "visible_on_load":True,
        "enable_status":True,
        "vrc_info":{
            "vrc_user":"",
            "vrc_pass":"",
            "vrc_userid":"",
        },
        "chatboxes":{
            "generic":"#fronter\n#pronouns"
        },
        "keybinds":{
            "Close Programme":"ctrl+page down",
            "Toggle Time":"ctrl+page up",
            "Time Format":"alt+page up",
            "Toggle Chatbox":"ctrl+home",
            "Show AFK":"ctrl+up",
            "Force Update":"ctrl+u"
        },
        "memberdict":{
            "name":{
                "avatar":"Avatar ID",
                "pronouns":"Member Pronouns"
            }
        },
        "auths":{
            "auth":"unknown",
            "twoFactorAuth":"unknown"
        },
    }

    def get_options(filename="settings.json"):
        defaults = read_options_from_ui.default_settings
        noErrors = 0
        error = ""
        try:
            with open(filename) as file:
                settings = json.load(file)

            try:
                chatboxes = settings["chatboxes"]
            except:
                noErrors += 1
                error += "\nError retrieving chatbox."
                settings["chatboxes"] = defaults["chatboxes"]

            try:
                auth_cookie = settings["auths"]["auth"]
                twofa_cookie = settings["auths"]["twoFactorAuth"]
            except:
                noErrors += 1
                error += "\nError retrieving auth tokens."
                settings["auths"] = defaults["auths"]

            try:
                log_in = settings["enable_status"]
                if log_in != True and log_in != False:
                    error += "\nError determining if log in is True/False"
                    settings["enable_status"] = defaults["enable_status"]
                    noErrors += 1
            except:
                noErrors += 1
                error += "\nError retrieving log in value."
                settings["enable_status"] = defaults["enable_status"]

            try:
                keybinds = settings["keybinds"]
                try:
                    set_keybinds.update_keybinds(settings)
                except:
                    print("Unable to set 1 or more keybinds.")
            except:
                noErrors += 1
                error += "\nError retrieving keybinds."
                settings["keybinds"] = defaults["keybinds"]

            try:
                vrcconfig = Configuration(
                    username= settings["vrc_info"]["vrc_user"],
                    password= settings["vrc_info"]["vrc_pass"]
                )
                vrcUserID = settings["vrc_info"]["vrc_userid"]
            except:
                noErrors += 1
                error += "\nError retrieving VRChat Information."
                settings["vrc_info"] = defaults["vrc_info"]

            try:
                chatboxVisibility = settings["visible_on_load"]
                if chatboxVisibility != True and chatboxVisibility != False:
                    error += "\nError determining if visible on load is True/False"
                    settings["visible_on_load"] = defaults["visible_on_load"]
                    noErrors += 1
            except:
                noErrors += 1
                error += "\nError retrieving visible on load value."
                settings["visible_on_load"] = defaults["visible_on_load"]
                
            try:
                memberdict = settings["memberdict"]
            except:
                error += "\nError retrieving member dictionary."
                settings["memberdict"] = defaults["memberdict"]
                noErrors += 1

            if noErrors > 0:
                with open(filename,"w") as file:
                    json.dump(settings,file,indent=4)
                if noErrors == 1:
                    error += str("\nFixing "+str(noErrors)+" error in settings.json")
                else:
                    error += str("\nFixing "+str(noErrors)+" errors in settings.json")
                return error, settings
            else:
                with open(filename,"w") as file:
                    json.dump(settings,file,indent=4)
                return "Reloaded!", settings
        except:
            error = "Unable to parse, generating settings.json"
            with open(filename,"w") as file:
                json.dump(defaults,file,indent=4)
            return error, "X"


class TerminateTG(Exception):
    "Exception raised."

class set_keybinds():

    def cancel():
        print("Cancelling...")
        global taskcancelled, reconnect
        reconnect = False
        taskcancelled = True

    def time_format():
        print("Toggling time format...")
        global timeformat
        if timeformat == "digital":
            timeformat = "long"
        else:
            timeformat = "digital"

    def show_time():
        print("Toggling time...")
        global timerVisibility
        if timerVisibility == False:
            timerVisibility = True
        else:
            timerVisibility = False

    def show_chatbox():
        print("Toggling chatbox...")
        global chatboxVisibility
        if chatboxVisibility == False:
            chatboxVisibility = True
        else:
            chatboxVisibility = False

    def show_afk():
        print("Toggling afk...")
        global afk
        if afk == False:
            afk = True
        else:
            afk = False

    def update_keybinds(settings):
        keybinds = settings["keybinds"]
        # kb_reformat = {}
        # for i in keybinds:
        #     kb_reformat[i] = keybinds[i].replace("lctrl","<ctrl_l>").replace("rctrl","<ctrl_r>")
        # with keyboard.GlobalHotKeys({
        #     "": set_keybinds.cancel,
        #     "": set_keybinds.show_time,
        #     "": set_keybinds.time_format,
        #     "": set_keybinds.show_chatbox,
        #     "": set_keybinds.show_afk
        # }) as hotkeys:
        #     hotkeys.join()
        # keyboard.add_hotkey(keybinds["Close Programme"],set_keybinds.cancel)
        # keyboard.add_hotkey(keybinds["Toggle Time"],set_keybinds.show_time)
        # keyboard.add_hotkey(keybinds["Time Format"],set_keybinds.time_format)
        # keyboard.add_hotkey(keybinds["Toggle Chatbox"],set_keybinds.show_chatbox)
        # keyboard.add_hotkey(keybinds["Show AFK"],set_keybinds.show_afk)

def make_cookie(name, value):
    return Cookie(0, name, value,
                  None, False,
                  "api.vrchat.cloud", True, False,
                  "/", False,
                  False,
                  173106866300,
                  False,
                  None,
                  None, {})

class vrc_login:
    def __init__(self):
        super().__init__(self)
        vrc_login.status = ""

    def two_fa(vrcexception, authcode):
        if vrcexception == 0:
            print("Authorise via Email code")
            try:
                vrc_login.auth_api.verify2_fa_email_code(two_factor_email_code=TwoFactorEmailCode(authcode))
            except Exception as e:
                print(e)
        elif vrcexception == 1:
            print("Authorise via 2FA app code")
            vrc_login.auth_api.verify2_fa(two_factor_auth_code = TwoFactorAuthCode(authcode))
        vrc_login.current_user = vrc_login.auth_api.get_current_user()
        try:
            print("getting cookies")
            cookie_jar = vrc_login.api_client.rest_client.cookie_jar._cookies["api.vrchat.cloud"]["/"]
            print(cookie_jar)
            vrc_login.auths = {"auth":cookie_jar["auth"].value,"twoFactorAuth":cookie_jar["twoFactorAuth"].value}
            print("Saving auth cookies")
            vrc_login.save_cookies(vrc_login.auths)
            vrc_login.user_var = UsersApi(vrc_login.api_client)
            return vrc_login.current_user
        except:
            print("Unable to save auths")
            return "Unable to save auths"

    def save_cookies(auths):
        error, settings = read_options_from_ui.get_options()
        settings["auths"] = auths
        with open("settings.json","w") as file:
            json.dump(settings,file,indent=4)

    def getauthfromfile(usern,passw):
        error, settings = read_options_from_ui.get_options()
        auths = settings["auths"]

        vrc_config = Configuration(
            username = usern,
            password = passw,
        )

        vrc_login.api_client = ApiClient(vrc_config)
        vrc_login.api_client.user_agent = "vrchat_plural_library/1.4 kristen.e.lane2004@gmail.com"
        vrc_login.api_client.rest_client.cookie_jar.set_cookie(
            make_cookie("auth",auths["auth"])
        )
        vrc_login.api_client.rest_client.cookie_jar.set_cookie(
            make_cookie("twoFactorAuth",auths["twoFactorAuth"])
        )

        vrc_login.auth_api = authentication_api.AuthenticationApi(vrc_login.api_client)
        try:
            vrc_login.current_user = vrc_login.auth_api.get_current_user()
            return vrc_login.current_user

        except UnauthorizedException as e:

            if e.status == 200: #Exception for unauthorised login attempt, requires auth code
                if "Email 2 Factor Authentication" in e.reason: #maybe try async thread request instead
                    vrc_login.status = "Email authentication code requested."
                elif "2 Factor Authentication" in e.reason:
                    vrc_login.status = "Two-Factor authentication code requested."
                return vrc_login.status

            elif e.status == 401: #Exception for invalid login credentials
                return "Unable to sign in. Invalid username/email or password."
            
            else: #General exception from the server end
                return "Unable to sign in, API may be experiencing difficulties."

        except vrchatapi.exceptions.ApiException as e: #General exception from the user end
            return "Unable to sign in, you may have timed out."      
        
async def main(settings,chatbox_preview,logger):
    global frontID, frontStart, chatboxVisibility,taskcancelled, log,cbxlog
    log = logger
    cbxlog = chatbox_preview
    log = logger
    taskcancelled = False
    chatboxVisibility = settings["visible_on_load"]
    set_keybinds.update_keybinds(settings)
    print("Starting")
    while taskcancelled == False:
        try:
            async with asyncio.TaskGroup() as tg:
                tg.create_task(update_chatbox(logger))
                #tg.create_task(status_string(settings))
                tg.create_task(cancelcheck())
        except Exception as e:
            if taskcancelled == True:
                logger.emit("Closing...")
                chatbox_preview.emit("Not Connected")
                return
            else:
                logger.emit("Disconnected. Read exception for details:\n"+str(e))
                return