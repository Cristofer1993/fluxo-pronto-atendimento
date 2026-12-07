"""Interface Desktop, em português. Não mantém senhas ou credenciais de banco."""
import os
import sys
import time
from datetime import datetime, timezone
from urllib.parse import urlsplit
import httpx
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,
    QFormLayout,QLabel,QLineEdit,QPushButton,QStackedWidget,QTableWidget,QTableWidgetItem,
    QComboBox,QMessageBox,QDialog,QDialogButtonBox,QDateEdit,QHeaderView,QAbstractItemView,
    QScrollArea)
from PySide6.QtCore import QDate
from PySide6.QtGui import QColor, QBrush

URL = os.environ.get("MVP_API_URL","http://127.0.0.1:8000").rstrip("/")
STAGES=["Aguardando classificação de risco","Aguardando consulta","Em consulta","Finalizado"]
RISKS=["Vermelho — Emergência","Laranja — Muito urgente","Amarelo — Urgente",
       "Verde — Pouco urgente","Azul — Não urgente"]
SYMBOLS=["◆","▲","▲","●","●"]
RISK_COLORS=["#931d24","#8b4200","#785100","#176137","#144e8b"]
STYLE="""
QWidget {background:#f0f5fb;color:#142e4c;font-family:Segoe UI;font-size:15px;}
QLabel#heading {font-size:25px;font-weight:700;color:#173d6d;}
QLabel#sub {color:#3d526b;}
QLineEdit,QComboBox,QDateEdit {background:white;border:1px solid #6b819b;border-radius:6px;padding:7px;min-height:34px;}
QPushButton {background:#17487e;color:white;border:2px solid #17487e;border-radius:7px;padding:8px 16px;min-height:44px;min-width:44px;font-weight:600;}
QPushButton:hover {background:#0d3461;}
QPushButton:disabled {background:#dce4ed;color:#43536a;border-color:#8799ad;}
QPushButton:focus,QLineEdit:focus,QComboBox:focus,QDateEdit:focus,QTableWidget:focus {border:3px solid #a65a00;}
QTableWidget {background:white;alternate-background-color:#e8f0fa;border:1px solid #667b94;gridline-color:#c8d5e5;selection-background-color:#bfdbfe;selection-color:#142e4c;}
QHeaderView::section {background:#d8e5f4;color:#173d6d;padding:8px;border:0;font-weight:600;}
"""
class ApiError(Exception): pass

def plain_label(value="",name=""):
    l=QLabel(value)
    l.setTextFormat(Qt.TextFormat.PlainText)
    l.setWordWrap(True)
    if name: l.setObjectName(name)
    return l

def button(label,fn):
    b=QPushButton(label); b.clicked.connect(fn); return b

def field(form,label,widget):
    l=plain_label(label); l.setBuddy(widget)
    widget.setAccessibleName(label)
    form.addRow(l,widget)

def show_time(value):
    try:
        t=datetime.fromisoformat(value)
        if t.tzinfo is None: t=t.replace(tzinfo=timezone.utc)
        return t.astimezone().strftime("%d/%m/%Y %H:%M")
    except (TypeError,ValueError): return "—"

class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        parsed=urlsplit(URL)
        if parsed.scheme!="https" and not (parsed.scheme=="http" and parsed.hostname in ("127.0.0.1","localhost","::1")):
            raise ValueError("Use HTTPS para acessar um servidor remoto.")
        if parsed.username or parsed.password: raise ValueError("Não inclua credenciais na URL.")
        self.http=httpx.Client(base_url=URL,timeout=4,trust_env=False)
        self.token=None; self.role=None; self.rows=[]; self.offset=0; self.last_action=time.monotonic()
        self.setWindowTitle("Sistema de Gerenciamento do Fluxo de Pacientes")
        self.resize(1240,820)
        self.setMinimumSize(740,540)
        shell=QWidget(); outer=QVBoxLayout(shell); outer.setContentsMargins(24,18,24,18)
        outer.addWidget(plain_label("Pronto Atendimento | Hospital de Caridade São Francisco","heading"))
        outer.addWidget(plain_label("MVP acadêmico • ambiente de demonstração • somente dados fictícios","sub"))
        self.stack=QStackedWidget(); outer.addWidget(self.stack,1)
        scroll=QScrollArea(); scroll.setWidgetResizable(True); scroll.setWidget(shell); self.setCentralWidget(scroll)
        self.login_page(); self.panel_page(); self.result_page()
        self.stack.setCurrentIndex(0)
        self.timer=QTimer(self); self.timer.timeout.connect(self.check_idle); self.timer.start(1000)

    def request(self,method,path,**kw):
        headers={"Authorization":"Bearer "+self.token} if self.token else {}
        try:
            r=self.http.request(method,path,headers=headers,**kw)
        except httpx.HTTPError:
            raise ApiError("Não foi possível conectar ao servidor. Confira a conexão.")
        if r.status_code==401 and self.token:
            self.clear_session()
            raise ApiError("Sessão encerrada. Entre novamente.")
        if not r.is_success:
            try: detail=r.json().get("detail","Operação não concluída.")
            except ValueError: detail="Operação não concluída."
            raise ApiError(detail if isinstance(detail,str) else "Confira os dados informados.")
        if self.token: self.last_action=time.monotonic()
        return r.json()

    def login_page(self):
        page=QWidget(); page_layout=QVBoxLayout(page); page_layout.addStretch()
        card=QWidget(); card.setMaximumWidth(640); layout=QVBoxLayout(card)
        page_layout.addWidget(card,0,Qt.AlignmentFlag.AlignHCenter); page_layout.addStretch()
        layout.addWidget(plain_label("Acesso ao sistema","heading"))
        layout.addWidget(plain_label("Informe suas credenciais para acessar as funcionalidades autorizadas."))
        form=QFormLayout(); self.login=QLineEdit(); self.login.setMaxLength(50)
        self.password=QLineEdit(); self.password.setMaxLength(128); self.password.setEchoMode(QLineEdit.EchoMode.Password)
        field(form,"Usuário",self.login); field(form,"Senha",self.password); layout.addLayout(form)
        self.login_msg=plain_label(); layout.addWidget(self.login_msg)
        b=button("Entrar",self.sign_in); layout.addWidget(b)
        self.password.returnPressed.connect(self.sign_in)
        layout.addWidget(plain_label("Após entrar: registrar atendimento • acompanhar pacientes • atualizar etapas."))
        self.stack.addWidget(page)

    def sign_in(self):
        user=self.login.text().strip(); pwd=self.password.text()
        self.password.clear()
        if not user or not pwd:
            self.login_msg.setText("⚠ Informe usuário e senha."); return
        try:
            data=self.request("POST","/login",json={"login":user,"senha":pwd})
            self.token=data["token"]; self.role=data["perfil"]; self.last_action=time.monotonic()
            self.profile.setText("Perfil: "+{"recepcao":"Recepção","enfermagem":"Enfermagem","administracao":"Administração"}[self.role])
            self.reg.setEnabled(self.role=="recepcao"); self.new_btn.setEnabled(self.role=="recepcao")
            self.patient_btn.setEnabled(self.role=="recepcao")
            self.risk_btn.setEnabled(False); self.stage_btn.setEnabled(False)
            self.login_msg.clear(); self.offset=0; self.stack.setCurrentIndex(1); self.refresh(); self.table.setFocus()
        except ApiError as e: self.login_msg.setText("⚠ "+str(e))

    def panel_page(self):
        page=QWidget(); layout=QVBoxLayout(page)
        row=QHBoxLayout(); row.addWidget(plain_label("Painel de Atendimentos","heading"),1)
        self.profile=plain_label(); row.addWidget(self.profile); row.addWidget(button("Sair",self.logout)); layout.addLayout(row)
        layout.addWidget(plain_label("Atendimentos ativos — selecione uma linha para acompanhar ou atualizar."))
        self.table=QTableWidget(0,6); self.table.setAccessibleName("Lista de atendimentos ativos")
        self.table.setHorizontalHeaderLabels(["Atendimento","Paciente","Registro","Entrada","Classificação","Etapa atual"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table.setAlternatingRowColors(True); self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.itemSelectionChanged.connect(self.select_row); layout.addWidget(self.table,1)
        row=QHBoxLayout(); row.addWidget(button("Anterior",self.prev)); row.addWidget(button("Atualizar painel",self.refresh)); row.addWidget(button("Próxima",self.next))
        self.page_info=plain_label(); row.addWidget(self.page_info,1); layout.addLayout(row)
        form=QFormLayout(); self.reg=QLineEdit(); self.reg.setMaxLength(30); field(form,"Registro do paciente (obrigatório)",self.reg); layout.addLayout(form)
        row=QHBoxLayout(); self.new_btn=button("Novo Atendimento",self.register); self.patient_btn=button("Cadastrar paciente",self.create_patient)
        row.addWidget(self.new_btn); row.addWidget(self.patient_btn); layout.addLayout(row)
        self.selected=plain_label("Nenhum atendimento selecionado."); layout.addWidget(self.selected)
        form=QFormLayout(); self.risk=QComboBox(); self.risk.addItem("Selecione a classificação","")
        for symbol,risk in zip(SYMBOLS,RISKS): self.risk.addItem(symbol+" "+risk,risk)
        self.stage=QComboBox(); self.stage.addItems(STAGES)
        field(form,"Classificação de Risco",self.risk); field(form,"Etapa do Atendimento",self.stage); layout.addLayout(form)
        row=QHBoxLayout(); self.risk_btn=button("Salvar Classificação",self.save_risk); self.stage_btn=button("Salvar Alteração",self.save_stage)
        row.addWidget(self.risk_btn); row.addWidget(self.stage_btn); row.addWidget(button("Cancelar",self.cancel)); layout.addLayout(row)
        layout.addWidget(plain_label("Classificação de risco somente por enfermagem autorizada. Tab / Shift+Tab para navegar."))
        self.panel_msg=plain_label(); layout.addWidget(self.panel_msg); self.stack.addWidget(page)

    def clear_panel(self):
        self.rows=[]; self.table.setRowCount(0); self.reg.clear(); self.selected.setText("Nenhum atendimento selecionado.")
        self.panel_msg.clear(); self.page_info.clear(); self.risk.setCurrentIndex(0); self.stage.setCurrentIndex(0)
        self.risk_btn.setEnabled(False); self.stage_btn.setEnabled(False)

    def refresh(self):
        try:
            start=time.perf_counter()
            data=self.request("GET","/atendimentos",params={"offset":self.offset,"limite":100})
            self.table.clearSelection(); self.rows=data; self.table.setRowCount(len(data))
            for i,r in enumerate(data):
                risk=r["classificacao"]
                risk_display=(SYMBOLS[RISKS.index(risk)]+" "+risk) if risk in RISKS else risk or "— Pendente"
                for j,val in enumerate([f"ATD{r['id']:06d}",r["paciente"],r["registro"],show_time(r["entrada"]),risk_display,r["etapa"]]):
                    item=QTableWidgetItem(str(val))
                    if j==4 and risk in RISKS: item.setForeground(QBrush(QColor(RISK_COLORS[RISKS.index(risk)])))
                    self.table.setItem(i,j,item)
            self.page_info.setText(f"Página {self.offset//100+1} • {len(data)} registros")
            self.select_row(); self.panel_msg.clear()
            if os.environ.get("MVP_MEDIR")=="1":
                self.table.viewport().repaint()
                print(f"painel: {time.perf_counter()-start:.4f} s",flush=True)
        except ApiError as e: self.error(e)

    def prev(self):
        if self.offset>=100: self.offset-=100; self.refresh()
    def next(self):
        if len(self.rows)==100: self.offset+=100; self.refresh()

    def select_row(self):
        ix=self.table.currentRow(); selected=self.table.selectionModel().hasSelection()
        row=self.rows[ix] if selected and 0<=ix<len(self.rows) else None
        allowed=bool(row and self.role=="enfermagem")
        self.risk_btn.setEnabled(allowed); self.stage_btn.setEnabled(allowed)
        self.risk.setEnabled(allowed); self.stage.setEnabled(allowed)
        if row:
            self.selected.setText(f"Selecionado: ATD{row['id']:06d} — {row['paciente']}")
            self.risk.setCurrentIndex(max(0,self.risk.findData(row["classificacao"])))
            self.stage.setCurrentIndex(STAGES.index(row["etapa"]) if row["etapa"] in STAGES else 0)
        else: self.selected.setText("Nenhum atendimento selecionado.")

    def cancel(self):
        self.reg.clear(); self.table.clearSelection(); self.select_row(); self.panel_msg.setText("Alterações não confirmadas descartadas.")

    def error(self,e):
        if not self.token: self.login_msg.setText("⚠ "+str(e)); return
        self.result_title.setStyleSheet("color:#931d24;")
        self.result_title.setText("⚠ Operação não concluída")
        self.result_detail.setText(str(e)); self.stack.setCurrentIndex(2)

    def success(self,msg,data):
        self.result_title.setStyleSheet("color:#176137;")
        self.result_title.setText("✓ "+msg)
        self.result_detail.setText(f"Atendimento: ATD{data['id']:06d}\nPaciente: {data['paciente']}\nEntrada: {show_time(data['entrada'])}\nEtapa: {data['etapa']}")
        self.stack.setCurrentIndex(2)

    def register(self):
        try:
            data=self.request("POST","/atendimentos",json={"numero_registro":self.reg.text().strip()})
            self.reg.clear(); self.success("Atendimento registrado com sucesso",data)
        except ApiError as e: self.error(e)

    def create_patient(self):
        dlg=QDialog(self); dlg.setWindowTitle("Cadastrar paciente fictício"); layout=QFormLayout(dlg)
        name=QLineEdit(); name.setMaxLength(150); reg=QLineEdit(); reg.setMaxLength(30)
        dob=QDateEdit(QDate(1990,1,1)); dob.setCalendarPopup(True); dob.setDisplayFormat("dd/MM/yyyy")
        field(layout,"Nome (obrigatório)",name); field(layout,"Registro (obrigatório)",reg); field(layout,"Nascimento (obrigatório)",dob)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Save|QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Salvar")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancelar")
        layout.addRow(buttons); buttons.accepted.connect(dlg.accept); buttons.rejected.connect(dlg.reject)
        if dlg.exec():
            try:
                self.request("POST","/pacientes",json={"nome":name.text(),"numero_registro":reg.text(),"data_nascimento":dob.date().toString("yyyy-MM-dd")})
                self.reg.setText(reg.text()); self.panel_msg.setText("✓ Cadastro concluído. Registre a entrada quando desejar.")
            except ApiError as e: self.error(e)

    def save_risk(self):
        i=self.table.currentRow()
        if not 0<=i<len(self.rows) or not self.table.selectionModel().hasSelection(): return
        try:
            if not self.risk.currentData(): raise ApiError("Selecione uma classificação válida.")
            data=self.request("PATCH",f"/atendimentos/{self.rows[i]['id']}/risco",json={"classificacao":self.risk.currentData()})
            self.success("Classificação registrada com sucesso",data)
        except ApiError as e: self.error(e)

    def save_stage(self):
        i=self.table.currentRow()
        if not 0<=i<len(self.rows) or not self.table.selectionModel().hasSelection(): return
        try:
            data=self.request("PATCH",f"/atendimentos/{self.rows[i]['id']}/etapa",json={"etapa":self.stage.currentText()})
            self.success("Etapa atualizada com sucesso",data)
        except ApiError as e: self.error(e)

    def result_page(self):
        page=QWidget(); layout=QVBoxLayout(page); layout.addStretch()
        layout.addWidget(plain_label("Resultado da Operação","heading"))
        self.result_title=plain_label("", "heading"); self.result_detail=plain_label()
        layout.addWidget(self.result_title); layout.addWidget(self.result_detail)
        layout.addWidget(button("Voltar ao Painel",self.back)); layout.addWidget(button("Sair",self.logout)); layout.addStretch()
        self.stack.addWidget(page)

    def back(self):
        if self.token: self.stack.setCurrentIndex(1); self.refresh()
    def clear_session(self):
        self.token=None; self.role=None; self.clear_panel()
        self.result_title.clear(); self.result_detail.clear(); self.password.clear()
        self.stack.setCurrentIndex(0)
    def logout(self):
        try:
            if self.token: self.request("POST","/logout")
        except ApiError:
            pass # servidor também aplica expiração; token é descartado no cliente.
        self.clear_session(); self.login_msg.setText("Sessão encerrada.")
    def check_idle(self):
        if self.token and time.monotonic()-self.last_action>=900: self.logout()
    def closeEvent(self,event):
        self.logout(); self.http.close(); event.accept()

def main():
    app=QApplication(sys.argv); app.setStyleSheet(STYLE)
    try: win=Window()
    except ValueError as e:
        QMessageBox.critical(None,"Configuração inválida",str(e)); return 1
    win.show(); return app.exec()

if __name__=="__main__":
    sys.exit(main())
