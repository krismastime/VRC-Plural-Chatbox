# Version 0.4 VRC-Plural-Chatbox by Krismastime
# This file is used for experimental ui features
# I dont know anything about graphical interfaces when it comes to programming so if there are any issues let me know
import sys, json, vrchat_plural_library, asyncio, http.client, queue, time, traceback
from PyQt6.QtCore import (
    QSize,
    Qt,
    QRunnable,
    QThreadPool,
    QTimer,
    QObject,
    pyqtSlot,
    pyqtSignal
)
from PyQt6.QtWidgets import (
    QApplication,
    QMainWindow,
    QPushButton,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QCheckBox,
    QLabel,
    QComboBox,
    QTextEdit,
    QLineEdit,
    QTextBrowser,
    QGridLayout,
    QInputDialog,
    QDialog,
    QDialogButtonBox,
    QSizePolicy,
    QScrollArea,
    QScrollBar
)
from PyQt6.QtGui import QColor, QPalette

class Program():
    def __init__(self):
        super().__init__()

    def vrchat_plural_start(self,chatbox_preview,logger):
        vrchat_plural_library.taskcancelled = False
        save_data()
        Program.loop = asyncio.new_event_loop()
        self.loop.run_until_complete(vrchat_plural_library.main(load_settings(0),chatbox_preview,logger))

    def chatbox_fn(self, data):
        chatbox_preview.preview.setPlainText(data)
    
    def logging_fn(self, data):
        if "Ping-" in data:
            data = data.replace("Ping-ponged:","")
            MainWindow.ping.setText(str("Ping |"+data))
        else:
            log_text = output_log.log.toPlainText()
            if "(3s)" in data and "(3s)" in log_text[-20:]:
                if "x" in log_text[-14:]:
                    for i in range(-14,-1,1):
                        if "x" in log_text[i:i+1]:
                            x_dist = i
                            break
                        else:
                            x_dist = 0
                        continue
                else:
                    x_dist = 0
                if x_dist == 0:
                    log_prev = str(log_text+" x1")
                else:
                    try:
                        x_num = int(log_text[x_dist+1:])
                    except:
                        x_num = 0
                        pass
                    log_prev = str(log_text[:x_dist+1])+str(x_num+1)
            else:
                log_prev = str(log_text+"\n"+data)
            output_log.log.setPlainText(log_prev)
            try:
                if x_num > 2400:
                    stop_app()
                    output_log.log.setPlainText("Idle running, stopped automatically to prevent high memory usage")
            except:
                pass

class WorkerSignals(QObject):
    finished = pyqtSignal(int)
    error = pyqtSignal(tuple)
    result = pyqtSignal(object)
    chatboxlg = pyqtSignal(str)
    logger = pyqtSignal(str)

class Worker(QRunnable):

    def __init__(self, fn, *args, **kwargs):
        super().__init__()
        self.fn = fn
        self.args = args
        self.kwargs = kwargs
        self.signals = WorkerSignals()
        self.thread_id = kwargs.get("thread_id", 0)
        self.kwargs["chatbox_preview"] = self.signals.chatboxlg
        self.kwargs["logger"] = self.signals.logger
        self.is_running = True

    @pyqtSlot()
    def run(self):
        while self.is_running:
            try:
                result = self.fn(*self.args,**self.kwargs)
            except Exception:
                traceback.print_exc()
                exctype, value = sys.exc_info()[:2]
                self.signals.error.emit((exctype, value, traceback.format_exc()))
            else:
                self.signals.result.emit(result)
            finally:
                self.signals.finished.emit(self.thread_id)

    def stop(self):
        self.is_running = False


class login_widget(QWidget):
    def __init__(self):
        super().__init__()
        login_widget.tb = ""
        layout = QVBoxLayout()
        login_widget.token = QLineEdit()
        self.token.setEchoMode(QLineEdit.EchoMode.Password)
        login_widget.status = QCheckBox(text="Enable Status Updating")
        
        login_widget.userid = QLineEdit()
        login_widget.user = QLineEdit()
        login_widget.passw = QLineEdit()
        self.passw.setEchoMode(QLineEdit.EchoMode.Password)
        login_widget.loginBtn = QPushButton(text="Log in")
        self.loginBtn.setEnabled(False)
        self.loginBtn.pressed.connect(self.login)

        self.passw.textChanged.connect(self.login_button_active)
        self.user.textChanged.connect(self.login_button_active)
        self.status.checkStateChanged.connect(self.status_active)

        login_widget.widgets = [self.user,self.passw,self.userid,self.status]

        layout.addWidget(self.status)
        layout.addWidget(QLabel(text="VRChat UserID"))
        layout.addWidget(self.userid)
        layout.addWidget(QLabel(text="VRChat Username or Email"))
        layout.addWidget(self.user)
        layout.addWidget(QLabel(text="VRChat Password"))
        layout.addWidget(self.passw)
        layout.addWidget(self.loginBtn)
        self.status_active()
        self.setLayout(layout)
    
    def status_active(self):
        if self.status.isChecked():
            self.user.setEnabled(True)
            self.passw.setEnabled(True)
            self.userid.setEnabled(True)
            self.login_button_active()
        else:
            self.user.setEnabled(False)
            self.passw.setEnabled(False)
            self.userid.setEnabled(False)
            self.loginBtn.setEnabled(False)

    def login_button_active(self):
        if len(self.user.text()) == 0 or len(self.passw.text()) == 0:
            self.loginBtn.setEnabled(False)
        else:
            self.loginBtn.setEnabled(True)
    
    def authorise(self,authcode):
        try:
            if "Email" in vrchat_plural_library.vrc_login.status:
                user = vrchat_plural_library.vrc_login.two_fa(0,authcode)
            elif "Two-Factor" in vrchat_plural_library.vrc_login.status:
                user = vrchat_plural_library.vrc_login.two_fa(1,authcode)
            return user
        
        except:
            return None
    
    def login(self):
        username = self.user.text()
        password = self.passw.text()
        login_widget.user = vrchat_plural_library.vrc_login.getauthfromfile(username,password)

        if "requested" in str(login_widget.user):
            start_options.traceback.setText(login_widget.user)
            login_widget.user = self.auth_box()

        elif "Unable" in str(login_widget.user):
            start_options.traceback.setText(login_widget.user)
            return
        
        if login_widget.user != None:
            start_options.traceback.setText("Logged in as "+login_widget.user.display_name)
        else:
            start_options.traceback.setText("Unable to log in")

    def auth_box(self):
        dialogue = QInputDialog()
        dialogue.setLabelText("Enter authentication code")
        dialogue.setWindowTitle("Authentication")

        clickedButton = dialogue.exec()

        user = None
        if clickedButton and len(dialogue.textValue()) > 0:
            user = self.authorise(dialogue.textValue())
        elif clickedButton and len(dialogue.textValue()) == 0:
            start_options.traceback.setText("Unable to log in, no authcode inputted")
        else:
            start_options.traceback.setText("Unable to log in, cancelled by user")
        
        return user

class CustomDialog(QDialog):
    def __init__(self,message="Error"):
        super().__init__()

        self.setWindowTitle("VRChat Pural Chatbox")

        QBtn = QDialogButtonBox.StandardButton.Ok

        self.buttonBox = QDialogButtonBox(QBtn)
        self.buttonBox.accepted.connect(self.accept)


        layout = QVBoxLayout()
        QMessage = QLabel(message)
        layout.addWidget(QMessage)
        layout.addWidget(self.buttonBox)
        self.setLayout(layout)

class member_widget(QWidget):
    def __init__(self):
        super().__init__()

        s, tb = load_settings(x=2)

        try:
            member_widget.memberdict = s["memberdict"]
        except:
            if "generating" in tb:
                dlg = CustomDialog(message="Unable to parse settings.json or file does not exist. Generating...")
                dlg.exec()
                sys.exit()

        member_widget.fronters = []
        member_widget.frontinfo = {}

        member_widget.layoutall = QVBoxLayout()
        member_widget.rows = QGridLayout()

        member_widget.rows_data = []
        # row = [[name,pronouns,avatar,front,deleteBtn],[]]

        member_widget.newMember = QHBoxLayout()

        member_widget.newName = QLineEdit()
        self.newName.setPlaceholderText("Name")
        self.newMember.addWidget(self.newName)
        member_widget.newPronouns = QLineEdit()
        self.newPronouns.setPlaceholderText("Pronouns")
        self.newMember.addWidget(self.newPronouns)
        member_widget.newAvatarID = QLineEdit()
        self.newAvatarID.setPlaceholderText("Avatar ID")
        self.newMember.addWidget(self.newAvatarID)
        

        member_widget.addMember = QPushButton(text="Add Member")
        self.addMember.clicked.connect(self.add_member)

        self.rows.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.layoutall.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.layoutall.addWidget(self.addMember)
        self.layoutall.addLayout(self.newMember)
        self.layoutall.addLayout(self.rows)
        self.setLayout(self.layoutall)
        self.list_members()

    def add_member(self):
        alert = QDialog()
        if len(self.newName.text()) < 1:
            dlg = CustomDialog(message="Member name cannot be empty")
            dlg.exec()
            return

        self.memberdict[self.newName.text()] = {"avatar":self.newAvatarID.text(),"pronouns":self.newPronouns.text()}

        self.newName.setText("")
        self.newPronouns.setText("")
        self.newAvatarID.setText("")
        self.list_members()
        return

    def list_members(self):

        # for i in memberdict:
        #     if i in settings["memberdict"]:
        #         print(memberdict[i][1])
        #         if memberdict[i][1] != settings["memberdict"][i]["pronouns"]:
        #             settings["memberdict"][i]["pronouns"] = memberdict[i][1]
        #     else:
        #         settings["memberdict"][i] = {
        #             "name":memberdict[i][0],
        #             "avatar":"",
        #             "pronouns":memberdict[i][1]
        #             }

        #for i in range(1,self.rows.rowCount()+1):
        #    for k in range(0,5):
        #        try:
        #            self.rows.takeAt(i,k)
        #        except:
        #            pass

        for i in self.rows_data:
            for k in i:
                try:
                    self.rows.removeWidget(k)
                except:
                    pass

        self.rows_data = []

        id_label = QLabel(text="Name")
        self.rows.addWidget(id_label,0,0)
        
        pronouns_label = QLabel(text="Pronouns")
        self.rows.addWidget(pronouns_label,0,1)

        front_label = QLabel(text="Fronting")
        self.rows.addWidget(front_label,0,3)

        avatar_label = QLabel(text="Avatar ID")
        self.rows.addWidget(avatar_label,0,2)

        delete_label = QLabel(text="Delete")
        self.rows.addWidget(delete_label,0,4)

        #member_widget.memberdict = memberdict

        for i in self.memberdict:
            print(i)
            if i != "name":
                i_data = []
                i_data.append(QLabel(text=i))
                i_data.append(QLabel(text=self.memberdict[i]["pronouns"]))
                i_data.append(QLineEdit(text=self.memberdict[i]["avatar"]))
                temp = QPushButton(text="✗")
                temp.setEnabled(False)
                temp.setCheckable(True)
                i_data.append(temp) ##↑↓
                i_data.append(QPushButton(text="🗑"))
                self.rows_data.append(i_data)

        try:
            for i in range(len(self.rows_data)):
                for k in range(0,len(self.rows_data[i])):
                    if k == 3:
                        try:
                            self.connect_front(self.rows_data[i][k],i)
                        except:
                            pass
                    elif k == 4:
                        try:
                            self.connect_delete(self.rows_data[i][k],i)
                        except Exception as e:
                            pass
                    self.rows.addWidget(self.rows_data[i][k],i+1,k)
        except:
            pass

        self.setLayout(self.layoutall)

    def connect_front(self, widget,num):
        widget.clicked.connect(lambda: self.front_toggle(num))

    def connect_delete(self,widget,num):
        widget.clicked.connect(lambda: self.delete_member(num))

    def front_toggle(self,i):
        if self.rows.itemAtPosition(i+1,3).widget().text() == "✗":
            self.rows.itemAtPosition(i+1,3).widget().setText("✓")
            self.fronters.append(str(self.rows_data[i][0].text()))
        else:
            self.rows.itemAtPosition(i+1,3).widget().setText("✗")
            self.fronters.remove(str(self.rows_data[i][0].text()))
            try:
                self.frontinfo.pop(str(self.rows_data[i][0].text()))
            except Exception as e:
                start_options.traceback.setText("Already removed from front.")

        if len(self.fronters) == 0:
            self.frontinfo = {}
        else:
            for i in self.fronters:
                self.frontinfo[i] = {"pronouns":self.memberdict[i]["pronouns"],"avatar":self.memberdict[i]["avatar"]}

        asyncio.run(vrchat_plural_library.fronter_format(self.frontinfo))
        return

    def gen_dict(self):
        generatedDict = {}
        try:
            for i in range(1,self.rows.rowCount()):
                generatedDict[self.rows.itemAtPosition(i,0).widget().text()] = {"avatar":self.rows.itemAtPosition(i,2).widget().text(),"pronouns":self.rows.itemAtPosition(i,1).widget().text()}
        except Exception as e:
            print(e)
        return generatedDict
    
    def delete_member(self,i):
        self.memberdict.pop(str(self.rows_data[i][0].text()))
        self.list_members()

class chatbox_preview(QWidget):
    def __init__(self):
        super().__init__()

        layout = QVBoxLayout()
        label = QLabel(text="Preview")

        chatbox_preview.preview = QTextBrowser()
        self.preview.setPlainText("Not Connected")

        layout.addWidget(label)
        layout.addWidget(self.preview)
        self.setLayout(layout)   
         
class output_log(QWidget):
    def __init__(self):
        super().__init__()

        layout = QVBoxLayout()
        label = QLabel(text="Log")

        output_log.log = QTextBrowser()

        layout.addWidget(label)
        layout.addWidget(self.log)
        self.setLayout(layout) 

class chatbox_widget(QWidget):
    def __init__(self):
        super().__init__()

        s, tb = load_settings(x=2)
        try:
            chatbox_widget.cbx_types = s["chatboxes"]
        except:
            if "generating" in tb:
                dlg = CustomDialog(message="Unable to parse settings.json or file does not exist. Generating...")
                dlg.exec()
                sys.exit()

        chatbox_widget.cbx_activecontent = ""

        chatbox_widget.layoutall = QVBoxLayout()

        chatbox_widget.rows = QGridLayout()
        chatbox_widget.rows_data = []
        # row = [[name,content,active,deleteBtn],[]]

        chatbox_widget.newCbx = QHBoxLayout()

        chatbox_widget.newCbxName = QLineEdit()
        self.newCbxName.setPlaceholderText("Chatbox Name")
        self.newCbxName.setMinimumHeight(50)
        self.newCbx.addWidget(self.newCbxName)
        chatbox_widget.newContent = QTextEdit()
        self.newContent.setPlaceholderText("Chatbox Text")
        self.newContent.setSizePolicy(QSizePolicy.Policy.Fixed,QSizePolicy.Policy.Expanding)
        self.newContent.setMaximumHeight(50)
        self.newCbx.addWidget(self.newContent)
        

        chatbox_widget.addCbx = QPushButton(text="Add Chatbox")
        self.addCbx.clicked.connect(self.add_member)

        self.rows.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.layoutall.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.layoutall.addWidget(self.addCbx)
        self.layoutall.addLayout(self.newCbx)
        self.layoutall.addLayout(self.rows)
        self.setLayout(self.layoutall)
        self.list_members()

    def add_member(self):
        alert = QDialog()
        if len(self.newCbxName.text()) < 1:
            dlg = CustomDialog(message="Chatbox name cannot be empty")
            dlg.exec()
            return

        self.cbx_types[self.newCbxName.text()] = self.newContent.toPlainText()

        self.newCbxName.setText("")
        self.newContent.setText("")
        self.list_members()
        return

    def list_members(self):

        for i in self.rows_data:
            for k in i:
                try:
                    self.rows.removeWidget(k)
                except:
                    pass


        id_label = QLabel(text="Chatbox")
        self.rows.addWidget(id_label,0,0)

        pronouns_label = QLabel(text="Content")
        self.rows.addWidget(pronouns_label,0,1)

        front_label = QLabel(text="Visible")
        self.rows.addWidget(front_label,0,2)

        delete_label = QLabel(text="Delete")
        self.rows.addWidget(delete_label,0,3)

        #chatbox_widget.memberdict = memberdict
        a = 0

        for i in self.cbx_types:
            if i != "name":
                i_data = []
                i_data.append(QLabel(text=i))
                tempcontent = QTextEdit()
                tempcontent.setPlainText(self.cbx_types[i])
                tempcontent.setReadOnly(True)
                tempcontent.setMaximumHeight(50)
                i_data.append(tempcontent)
                tempbutton = QPushButton(text="✗")
                tempbutton.setEnabled(False)
                tempbutton.setCheckable(True)
                i_data.append(tempbutton) ##↑↓
                i_data.append(QPushButton(text="🗑"))
                self.rows_data.append(i_data)
                

        try:
            for i in range(len(self.rows_data)):
                for k in range(0,len(self.rows_data[0])):
                    if k == 2:
                        try:
                            self.connect_front(self.rows_data[i][k],i)
                        except:
                            pass
                    elif k == 3:
                        try:
                            self.connect_delete(self.rows_data[i][k],i)
                        except:
                            pass
                    self.rows.addWidget(self.rows_data[i][k],i+1,k)
                    self.rows.setRowMinimumHeight(i,50)
        except:
            pass

        self.setLayout(self.layoutall)

    
    def connect_front(self, widget,num):
        widget.clicked.connect(lambda: self.front_toggle(num))

    def connect_delete(self,widget,num):
        widget.clicked.connect(lambda: self.delete_member(num))

    def front_toggle(self,i):
        self.cbx_activecontent = ""

        if self.rows.itemAtPosition(i+1,2).widget().text() == "✗":
            self.rows.itemAtPosition(i+1,2).widget().setText("✓")
            self.cbx_activecontent = str(self.rows_data[i][1].toPlainText())

            for k in range(len(self.rows_data)):
                if k != i:
                    self.rows.itemAtPosition(i+1,2).widget().setText("✗")
        else:
            self.rows.itemAtPosition(i+1,2).widget().setText("✗")
            self.cbx_activecontent = ""

        asyncio.run(vrchat_plural_library.chatbox_format(self.cbx_activecontent))
        return

    def gen_dict(self):
        generatedDict = {}
        try:
            for i in range(1,self.rows.rowCount()):
                generatedDict[self.rows.itemAtPosition(i,0).widget().text()] = self.rows.itemAtPosition(i,1).widget().toPlainText()
        except Exception as e:
            print(e)
        return generatedDict


    def delete_member(self,i):
        self.cbx_types.pop(str(self.rows_data[i][0].text()))
        self.list_members()

class options_widget(QWidget):
    def __init__(self):
        super().__init__()
        
        layout = QVBoxLayout()

        visibleOnStart = QCheckBox(text="Chatbox Visible by Default")
        generic = QTextEdit()
        time_digital = QTextEdit()
        time_full = QTextEdit()
        afk = QTextEdit()
        status = QTextEdit()

        options_widget.widgets = [visibleOnStart,generic,time_digital,time_full,afk,status]

        layout.addWidget(QLabel(text="Default Chatbox"))
        layout.addWidget(generic)
        layout.addWidget(QLabel(text="Short Time"))
        layout.addWidget(time_digital)
        layout.addWidget(QLabel(text="Long Time"))
        layout.addWidget(time_full)
        layout.addWidget(QLabel(text="Away Message"))
        layout.addWidget(afk)
        layout.addWidget(QLabel(text="Status Message (if logged in)"))
        layout.addWidget(status)
        layout.addWidget(visibleOnStart)
        self.setLayout(layout)

class start_options(QWidget):
    def __init__(self,parent=None):
        super().__init__(parent)
        
        start_options.startBtn = QPushButton("Start",self)
        self.startBtn.setCheckable(True)
        self.startBtn.setEnabled(True)
        self.startBtn.clicked.connect(self.start_button)
        self.reloadBtn = QPushButton("Import Settings",self)
        self.reloadBtn.clicked.connect(self.reload_button)
        self.saveBtn = QPushButton("Save Settings",self) #Make it so you cannot save before members have been gathered
        self.saveBtn.clicked.connect(self.save_button)
        self.resetBtn = QPushButton("Reset Settings",self)
        self.resetBtn.clicked.connect(self.reset_button)

        layout = QVBoxLayout()

        layouttop = QHBoxLayout()
        layouttop.addWidget(self.startBtn)
        layouttop.addWidget(self.reloadBtn)
        layouttop.addWidget(self.saveBtn)
        layouttop.addWidget(self.resetBtn)

        self.traceback = QLabel("")
        start_options.traceback = self.traceback

        layout.addWidget(self.traceback)
        layout.addLayout(layouttop)
        self.setLayout(layout)
    
    def start_button(self):
        member_widget.fronters = []
        member_widget.frontinfo = {}

        if self.startBtn.isChecked():

            if len(member_widget.memberdict) > 1:
                self.startBtn.setText("Stop")
                self.start()
                for i in range(len(member_widget.memberdict)):
                    member_widget.rows.itemAtPosition(i,3).widget().setEnabled(True)
                for i in range(len(chatbox_widget.cbx_types)+1):
                    chatbox_widget.rows.itemAtPosition(i,2).widget().setEnabled(True)

            else:
                start_options.traceback.setText("Member list cannot be empty, gather members first.")
                self.startBtn.setChecked(False)
                for i in range(len(member_widget.memberdict)):
                    member_widget.rows.itemAtPosition(i,3).widget().setEnabled(False)
                    try:
                        member_widget.rows.itemAtPosition(i,3).widget().setChecked(False)
                        member_widget.rows.itemAtPosition(i,3).widget().setText("✗")
                    except:
                        pass

                for i in range(len(chatbox_widget.cbx_types)+1):
                    chatbox_widget.rows.itemAtPosition(i,2).widget().setEnabled(False)
                    try:
                        chatbox_widget.rows.itemAtPosition(i,2).widget().setChecked(False)
                        chatbox_widget.rows.itemAtPosition(i,2).widget().setText("✗")
                    except:
                        pass

                vrchat_plural_library.taskcancelled = True
                stop_app()
        else:
            self.startBtn.setText("Start")
            for i in range(len(member_widget.memberdict)):
                member_widget.rows.itemAtPosition(i,3).widget().setEnabled(False)
                try:
                    member_widget.rows.itemAtPosition(i,3).widget().setChecked(False)
                    member_widget.rows.itemAtPosition(i,3).widget().setText("✗")
                except:
                    pass
            for i in range(len(chatbox_widget.cbx_types)+1):
                chatbox_widget.rows.itemAtPosition(i,2).widget().setEnabled(False)
                try:
                    chatbox_widget.rows.itemAtPosition(i,2).widget().setChecked(False)
                    chatbox_widget.rows.itemAtPosition(i,2).widget().setText("✗")
                except:
                    pass
            chatbox_preview.preview.setPlainText("Not Connected")
            vrchat_plural_library.set_keybinds.cancel()
            vrchat_plural_library.taskcancelled = True
            stop_app()

    def reload_button(self):
        try:
            settings, tracebackText = load_settings(2)
            self.traceback.setText(tracebackText)
        except Exception as e:
            self.traceback.setText("Unable to read or generate settings")
            print(e)
    
    def save_button(self):
        try:
            save_data()
        except:
            self.traceback.setText("Unable to save to settings")
    
    def reset_button(self):
        with open("settings.json","w") as file:
            file.write("")
        load_settings(2)
        self.traceback.setText("Reset settings to defaults")

    def start(self):
        output_log.log.setPlainText("Starting...")
        program = Program()
        start_options.startup = Worker(program.vrchat_plural_start)
        self.startup.signals.chatboxlg.connect(program.chatbox_fn)
        self.startup.signals.logger.connect(program.logging_fn)
        MainWindow.threadpool.start(self.startup)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("VRChat Plural Chatbox")
        self.setMinimumSize(QSize(500,500))
        self.setBaseSize(QSize(2000,600))

        MainWindow.threadpool = QThreadPool()

        MainWindow.ping = QLabel()

        self.draw_layout()


    def draw_layout(self):
        layout = QGridLayout()

        #layout.addWidget(login_widget(),0,0,alignment=Qt.AlignmentFlag.AlignTop)
        layout.addWidget(QLabel(text="Status updating coming in future update!"),0,0,alignment=Qt.AlignmentFlag.AlignTop)
        layout.addWidget(output_log(),2,0,alignment=Qt.AlignmentFlag.AlignTop)
        layout.addWidget(start_options(),3,0,alignment=Qt.AlignmentFlag.AlignBottom)

        layout.addWidget(member_widget(),0,1,alignment=Qt.AlignmentFlag.AlignTop)
        layout.addWidget(chatbox_preview(),2,1,alignment=Qt.AlignmentFlag.AlignTop)
        layout.addWidget(chatbox_widget(),1,1,alignment=Qt.AlignmentFlag.AlignBottom)
        layout.addWidget(self.ping,3,1,alignment=Qt.AlignmentFlag.AlignBottom)

        widget = QWidget()
        widget.setLayout(layout)
        self.setCentralWidget(widget)

    def closeEvent(self, event):
        output_log.log.setPlainText("Closing Application.")
        try:
            vrchat_plural_library.taskcancelled = True
            start_options.startup.stop()
            self.threadpool.waitForDone()
        except:
            pass
        event.accept()


def getCheckboxState(state):
    if state == True:
        return 2
    else:
        return 0
    
def load_settings(x=0):
    tb, s = vrchat_plural_library.read_options_from_ui.get_options()
    if x == 0:
        return s
    elif x == 1:
        return tb
    elif x == 2:
        return s, tb
    else:
        return

def save_data():
    try:
        save_memberdict = member_widget.gen_dict(member_widget)
        print(save_memberdict)
        save_cbxdict = chatbox_widget.gen_dict(chatbox_widget)
        print(save_cbxdict)
    except Exception as e:
        print(e)

    try:
        auths = vrchat_plural_library.vrc_login.auths
    except:
        with open("settings.json") as file:
            settings = json.load(file)
        auths = settings["auths"]
    
    collection = {
        "auths":auths,
        "memberdict": save_memberdict,
        "chatboxes": save_cbxdict
        }

    with open("settings.json","w") as file:
        json.dump(collection,file,indent=4)
    start_options.traceback.setText("Saved!")
    print("saved")

def stop_app():
        try:
            output_log.log.setPlainText("")
            vrchat_plural_library.taskcancelled = True
            start_options.startup.stop()
            MainWindow.threadpool.waitForDone()
        except:
            pass

app = QApplication(sys.argv)

window = MainWindow()
window.show()

sys.exit(app.exec())