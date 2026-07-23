import sys
import sqlite3
import pandas as pd
from PyQt6.QtCore import QRegularExpression, Qt
from PyQt6.QtGui import QRegularExpressionValidator
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QPushButton, QTreeWidget, QTreeWidgetItem, 
                             QLineEdit, QComboBox, QTabWidget, QMessageBox, QLabel, 
                             QFileDialog, QHeaderView, QGroupBox, QSplitter)

class TraceabilityApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Gereksinim ve İzlenebilirlik Yöneticisi - V12 (Ayrı Matris Sayfaları)")
        self.resize(1050, 750)

        # Bellek Depoları ve Aktif Proje Durumu
        self.sys_reqs = []      
        self.derived_reqs = []  
        self.active_project = None

        # Sadece rakam ve nokta girişine izin veren doğrulayıcı
        regex = QRegularExpression("^[0-9.]+$")
        self.numeric_validator = QRegularExpressionValidator(regex)

        # Veritabanını Başlat
        self.init_db()

        # Ana Arayüz Kurulumu
        main_layout = QVBoxLayout()

        # 1. ÜST PANEL: Proje Yönetimi
        db_group = QGroupBox("Proje Yönetimi ve Veritabanı")
        db_layout = QHBoxLayout()

        self.proj_combo = QComboBox()
        load_btn = QPushButton("Seçili Projeyi Yükle")
        load_btn.clicked.connect(self.load_project)

        self.new_proj_input = QLineEdit()
        self.new_proj_input.setPlaceholderText("Yeni Proje Adı Yazın")
        new_proj_btn = QPushButton("Yeni Proje Oluştur")
        new_proj_btn.clicked.connect(self.create_project)

        save_btn = QPushButton("Mevcut Projeyi Veritabanına Kaydet")
        save_btn.setStyleSheet("background-color: #2196F3; color: white; font-weight: bold;")
        save_btn.clicked.connect(self.save_project)

        db_layout.addWidget(QLabel("Kayıtlı Projeler:"))
        db_layout.addWidget(self.proj_combo)
        db_layout.addWidget(load_btn)
        db_layout.addSpacing(20)
        db_layout.addWidget(self.new_proj_input)
        db_layout.addWidget(new_proj_btn)
        db_layout.addSpacing(20)
        db_layout.addWidget(save_btn)
        
        db_group.setLayout(db_layout)
        main_layout.addWidget(db_group)

        self.active_lbl = QLabel("Aktif Proje: Yok (Lütfen bir proje oluşturun veya yükleyin)")
        self.active_lbl.setStyleSheet("color: #d32f2f; font-weight: bold; font-size: 14px;")
        main_layout.addWidget(self.active_lbl)

        # 2. ALT PANEL: Sekmeler
        self.tabs = QTabWidget()
        self.setup_sys_tab()
        self.setup_derived_tab()
        self.setup_export_tab()
        self.tabs.currentChanged.connect(self.update_parent_combo)
        
        main_layout.addWidget(self.tabs)

        central_widget = QWidget()
        central_widget.setLayout(main_layout)
        self.setCentralWidget(central_widget)

        self.load_project_list()

    # --- VERİTABANI VE PROJE METOTLARI ---
    def init_db(self):
        self.conn = sqlite3.connect("database.db")
        self.cursor = self.conn.cursor()
        self.cursor.execute('''CREATE TABLE IF NOT EXISTS sys_reqs 
                             (project_name TEXT, req_id TEXT, method TEXT, desc TEXT)''')
        self.cursor.execute('''CREATE TABLE IF NOT EXISTS derived_reqs 
                             (project_name TEXT, req_id TEXT, req_type TEXT, parent_id TEXT, method TEXT, desc TEXT)''')
        self.conn.commit()

    def load_project_list(self):
        self.proj_combo.clear()
        self.cursor.execute("SELECT DISTINCT project_name FROM sys_reqs UNION SELECT DISTINCT project_name FROM derived_reqs")
        projects = [row[0] for row in self.cursor.fetchall()]
        if projects:
            self.proj_combo.addItems(projects)

    def create_project(self):
        p_name = self.new_proj_input.text().strip()
        if not p_name:
            QMessageBox.warning(self, "Hata", "Lütfen yeni bir proje adı girin.")
            return
            
        self.active_project = p_name
        self.active_lbl.setText(f"Aktif Proje: {self.active_project}")
        self.active_lbl.setStyleSheet("color: #388e3c; font-weight: bold; font-size: 14px;")
        
        self.sys_reqs = []
        self.derived_reqs = []
        self.refresh_tables()
        self.new_proj_input.clear()
        QMessageBox.information(self, "Bilgi", f"'{p_name}' projesi oluşturuldu. Verilerinizi girdikten sonra kaydetmeyi unutmayın.")

    def save_project(self):
        if not self.active_project:
            QMessageBox.warning(self, "Hata", "Lütfen önce bir proje oluşturun veya yükleyin.")
            return
            
        self.cursor.execute("DELETE FROM sys_reqs WHERE project_name=?", (self.active_project,))
        self.cursor.execute("DELETE FROM derived_reqs WHERE project_name=?", (self.active_project,))

        for req in self.sys_reqs:
            self.cursor.execute("INSERT INTO sys_reqs VALUES (?, ?, ?, ?)", 
                                (self.active_project, req['ID'], req['Method'], req['Desc']))
        for req in self.derived_reqs:
            self.cursor.execute("INSERT INTO derived_reqs VALUES (?, ?, ?, ?, ?, ?)", 
                                (self.active_project, req['ID'], req['Type'], req['Parent'], req['Method'], req['Desc']))
        
        self.conn.commit()
        self.load_project_list()
        self.proj_combo.setCurrentText(self.active_project)
        QMessageBox.information(self, "Başarılı", "Proje veritabanına kaydedildi.")

    def load_project(self):
        p_name = self.proj_combo.currentText()
        if not p_name: return
        
        self.active_project = p_name
        self.active_lbl.setText(f"Aktif Proje: {self.active_project}")
        self.active_lbl.setStyleSheet("color: #388e3c; font-weight: bold; font-size: 14px;")

        self.cursor.execute("SELECT req_id, method, desc FROM sys_reqs WHERE project_name=?", (p_name,))
        self.sys_reqs = [{'ID': row[0], 'Method': row[1], 'Desc': row[2]} for row in self.cursor.fetchall()]

        self.cursor.execute("SELECT req_id, req_type, parent_id, method, desc FROM derived_reqs WHERE project_name=?", (p_name,))
        self.derived_reqs = [{'ID': row[0], 'Type': row[1], 'Parent': row[2], 'Method': row[3], 'Desc': row[4]} for row in self.cursor.fetchall()]

        self.refresh_tables()
        QMessageBox.information(self, "Başarılı", f"'{p_name}' projesinin tüm kayıtları başarıyla yüklendi.")

    def refresh_tables(self):
        # --- Sistem Gereksinimleri Ağacı ---
        self.sys_tree.clear()
        sys_items = {}
        sorted_sys = sorted(self.sys_reqs, key=lambda x: [int(p) if p.isdigit() else p for p in x['ID'].replace("SGS-", "").split(".")])

        for req in sorted_sys:
            raw_id = req['ID'].replace("SGS-", "")
            parts = raw_id.split(".")
            parent_item = self.sys_tree.invisibleRootItem()

            for i in range(len(parts) - 1, 0, -1):
                parent_raw = ".".join(parts[:i])
                parent_id = f"SGS-{parent_raw}"
                if parent_id in sys_items:
                    parent_item = sys_items[parent_id]
                    break

            item = QTreeWidgetItem(parent_item)
            item.setText(0, req['ID'])
            item.setText(1, req['Method'])
            item.setText(2, req['Desc'])
            sys_items[req['ID']] = item
            item.setExpanded(True)

        # --- Donanım Gereksinimleri Ağacı ---
        self.hw_tree.clear()
        hw_items = {}
        hw_reqs = [r for r in self.derived_reqs if r['Type'] == 'Donanım']
        sorted_hw = sorted(hw_reqs, key=lambda x: [int(p) if p.isdigit() else p for p in x['ID'].replace("DGÖ-", "").split(".")])

        for req in sorted_hw:
            raw_id = req['ID'].replace("DGÖ-", "")
            parts = raw_id.split(".")
            parent_item = self.hw_tree.invisibleRootItem()

            for i in range(len(parts) - 1, 0, -1):
                parent_raw = ".".join(parts[:i])
                parent_id = f"DGÖ-{parent_raw}"
                if parent_id in hw_items:
                    parent_item = hw_items[parent_id]
                    break

            item = QTreeWidgetItem(parent_item)
            item.setText(0, req['ID'])
            item.setText(1, req['Parent'])
            item.setText(2, req['Method'])
            item.setText(3, req['Desc'])
            hw_items[req['ID']] = item
            item.setExpanded(True)

        # --- Yazılım Gereksinimleri Ağacı ---
        self.sw_tree.clear()
        sw_items = {}
        sw_reqs = [r for r in self.derived_reqs if r['Type'] == 'Yazılım']
        sorted_sw = sorted(sw_reqs, key=lambda x: [int(p) if p.isdigit() else p for p in x['ID'].replace("YGÖ-", "").split(".")])

        for req in sorted_sw:
            raw_id = req['ID'].replace("YGÖ-", "")
            parts = raw_id.split(".")
            parent_item = self.sw_tree.invisibleRootItem()

            for i in range(len(parts) - 1, 0, -1):
                parent_raw = ".".join(parts[:i])
                parent_id = f"YGÖ-{parent_raw}"
                if parent_id in sw_items:
                    parent_item = sw_items[parent_id]
                    break

            item = QTreeWidgetItem(parent_item)
            item.setText(0, req['ID'])
            item.setText(1, req['Parent'])
            item.setText(2, req['Method'])
            item.setText(3, req['Desc'])
            sw_items[req['ID']] = item
            item.setExpanded(True)
            
        self.update_parent_combo()

    # --- SEKME VE UI KURULUMU METOTLARI ---
    def setup_sys_tab(self):
        tab = QWidget()
        layout = QVBoxLayout()
        input_layout = QVBoxLayout()
        
        row1 = QHBoxLayout()
        self.sys_id_input = QLineEdit()
        self.sys_id_input.setPlaceholderText("Sadece Nümerik ID (Örn: 1 veya 1.2)")
        self.sys_id_input.setValidator(self.numeric_validator) 
        
        self.sys_method_combo = QComboBox()
        self.sys_method_combo.addItems(["Test", "Analiz", "İnceleme (Inspection)", "Gösterim (Demonstration)"])
        
        row1.addWidget(QLabel("Gereksinim ID (SGS- otomatik eklenir):"))
        row1.addWidget(self.sys_id_input)
        row1.addWidget(QLabel("Doğrulama Yöntemi:"))
        row1.addWidget(self.sys_method_combo)

        row2 = QHBoxLayout()
        self.sys_desc_input = QLineEdit()
        self.sys_desc_input.setPlaceholderText("Gereksinim Açıklaması")
        add_btn = QPushButton("Sistem Gereksinimi Ekle")
        add_btn.clicked.connect(self.add_sys_req)
        
        row2.addWidget(QLabel("Açıklama:"))
        row2.addWidget(self.sys_desc_input)
        row2.addWidget(add_btn)

        input_layout.addLayout(row1)
        input_layout.addLayout(row2)

        action_layout = QHBoxLayout()
        del_btn = QPushButton("Seçili Sistemi Sil")
        del_btn.clicked.connect(self.del_sys_req)
        
        import_btn = QPushButton("Excel'den İçe Aktar")
        import_btn.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold;")
        import_btn.clicked.connect(self.import_sys_reqs)
        
        action_layout.addWidget(del_btn)
        action_layout.addWidget(import_btn)

        self.sys_tree = QTreeWidget()
        self.sys_tree.setHeaderLabels(["ID", "Doğrulama Yöntemi", "Açıklama"])
        self.sys_tree.setAlternatingRowColors(True)
        self.sys_tree.header().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)

        layout.addLayout(input_layout)
        layout.addWidget(self.sys_tree)
        layout.addLayout(action_layout)
        tab.setLayout(layout)
        self.tabs.addTab(tab, "Sistem Gereksinimleri")

    def setup_derived_tab(self):
        tab = QWidget()
        layout = QVBoxLayout()
        
        input_layout = QVBoxLayout()
        
        row1 = QHBoxLayout()
        self.der_type_combo = QComboBox()
        self.der_type_combo.addItems(["Donanım", "Yazılım"])
        self.der_type_combo.currentTextChanged.connect(self.update_der_placeholder)
        
        self.der_id_input = QLineEdit()
        self.update_der_placeholder()
        self.der_id_input.setValidator(self.numeric_validator)
        
        self.der_parent_combo = QComboBox()
        
        row1.addWidget(QLabel("Tip:"))
        row1.addWidget(self.der_type_combo)
        row1.addWidget(QLabel("Türetilmiş ID (Ön ek otomatik eklenir):"))
        row1.addWidget(self.der_id_input)
        row1.addWidget(QLabel("Bağlı Üst ID:"))
        row1.addWidget(self.der_parent_combo)

        row2 = QHBoxLayout()
        self.der_method_combo = QComboBox()
        self.der_method_combo.addItems(["Test", "Analiz", "İnceleme (Inspection)", "Gösterim (Demonstration)"])
        self.der_desc_input = QLineEdit()
        self.der_desc_input.setPlaceholderText("Gereksinim Açıklaması")
        add_btn = QPushButton("Türetilmiş Ger. Ekle")
        add_btn.clicked.connect(self.add_derived_req)

        row2.addWidget(QLabel("Yöntem:"))
        row2.addWidget(self.der_method_combo)
        row2.addWidget(QLabel("Açıklama:"))
        row2.addWidget(self.der_desc_input)
        row2.addWidget(add_btn)

        input_layout.addLayout(row1)
        input_layout.addLayout(row2)
        layout.addLayout(input_layout)

        splitter = QSplitter(Qt.Orientation.Vertical)

        # 1. Donanım Bölümü
        hw_widget = QWidget()
        hw_layout = QVBoxLayout()
        hw_layout.setContentsMargins(0, 10, 0, 0)
        hw_label = QLabel("<b>🔧 Türetilmiş Donanım Gereksinimleri</b>")
        hw_label.setStyleSheet("color: #d84315; font-size: 14px;")
        
        self.hw_tree = QTreeWidget()
        self.hw_tree.setHeaderLabels(["ID", "Bağlı Üst ID", "Doğrulama Yöntemi", "Açıklama"])
        self.hw_tree.setAlternatingRowColors(True)
        self.hw_tree.header().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        
        del_hw_btn = QPushButton("Seçili Donanım Gereksinimini Sil")
        del_hw_btn.clicked.connect(self.del_hw_req)

        hw_layout.addWidget(hw_label)
        hw_layout.addWidget(self.hw_tree)
        hw_layout.addWidget(del_hw_btn)
        hw_widget.setLayout(hw_layout)

        # 2. Yazılım Bölümü
        sw_widget = QWidget()
        sw_layout = QVBoxLayout()
        sw_layout.setContentsMargins(0, 10, 0, 0)
        sw_label = QLabel("<b>💻 Türetilmiş Yazılım Gereksinimleri</b>")
        sw_label.setStyleSheet("color: #1565c0; font-size: 14px;")
        
        self.sw_tree = QTreeWidget()
        self.sw_tree.setHeaderLabels(["ID", "Bağlı Üst ID", "Doğrulama Yöntemi", "Açıklama"])
        self.sw_tree.setAlternatingRowColors(True)
        self.sw_tree.header().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        
        del_sw_btn = QPushButton("Seçili Yazılım Gereksinimini Sil")
        del_sw_btn.clicked.connect(self.del_sw_req)

        sw_layout.addWidget(sw_label)
        sw_layout.addWidget(self.sw_tree)
        sw_layout.addWidget(del_sw_btn)
        sw_widget.setLayout(sw_layout)

        splitter.addWidget(hw_widget)
        splitter.addWidget(sw_widget)
        
        layout.addWidget(splitter)
        tab.setLayout(layout)
        self.tabs.addTab(tab, "Türetilmiş Gereksinimler")

    def setup_export_tab(self):
        tab = QWidget()
        layout = QVBoxLayout()
        info_label = QLabel("Tüm verileri, ayrı donanım ve yazılım matris sayfaları dahil Excel olarak dışa aktar.")
        export_btn = QPushButton("Excel'e Aktar")
        export_btn.setMinimumHeight(50)
        export_btn.clicked.connect(self.export_to_excel)

        layout.addWidget(info_label)
        layout.addWidget(export_btn)
        layout.addStretch()
        tab.setLayout(layout)
        self.tabs.addTab(tab, "Dışa Aktar")

    def update_der_placeholder(self):
        if self.der_type_combo.currentText() == "Donanım":
            self.der_id_input.setPlaceholderText("Örn: 1 veya 1.1")
        else:
            self.der_id_input.setPlaceholderText("Örn: 1 veya 1.1")

    def update_parent_combo(self):
        self.der_parent_combo.clear()
        for req in self.sys_reqs:
            self.der_parent_combo.addItem(req['ID'])
        for req in self.derived_reqs:
            self.der_parent_combo.addItem(req['ID'])

    # --- VERİ EKLEME/SİLME İŞLEMLERİ ---
    def check_active_project(self):
        if not self.active_project:
            QMessageBox.warning(self, "Hata", "Lütfen önce bir proje oluşturun veya yükleyin!")
            return False
        return True

    def add_sys_req(self):
        if not self.check_active_project(): return
            
        raw_id = self.sys_id_input.text().strip()
        desc = self.sys_desc_input.text().strip()
        method = self.sys_method_combo.currentText()

        if not raw_id or not desc:
            QMessageBox.warning(self, "Hata", "Lütfen tüm alanları doldurun.")
            return

        r_id = f"SGS-{raw_id}"

        if any(r['ID'] == r_id for r in self.sys_reqs):
            QMessageBox.warning(self, "Hata", "Bu ID zaten mevcut!")
            return

        self.sys_reqs.append({'ID': r_id, 'Desc': desc, 'Method': method})
        self.refresh_tables()
        self.sys_id_input.clear()
        self.sys_desc_input.clear()

    def import_sys_reqs(self):
        if not self.check_active_project(): return
            
        path, _ = QFileDialog.getOpenFileName(self, "Excel Dosyası Seç", "", "Excel Dosyaları (*.xlsx *.xls)")
        if not path: return
            
        try:
            df = pd.read_excel(path)
            success_count = 0
            if 'Sistem Gereksinimi ID' not in df.columns or 'Açıklama' not in df.columns:
                QMessageBox.warning(self, "Hata", "Excel dosyasında 'Sistem Gereksinimi ID' ve 'Açıklama' sütunları bulunamadı.")
                return

            for index, row in df.iterrows():
                r_id = str(row.get('Sistem Gereksinimi ID', '')).strip()
                desc = str(row.get('Açıklama', '')).strip()
                
                if pd.isna(row.get('Sistem Gereksinimi ID')) or not r_id or r_id == "nan": continue
                if any(r['ID'] == r_id for r in self.sys_reqs): continue

                method = str(row.get('Doğrulama Yöntemi', 'Test')).strip()
                if method == "nan": method = "Test"

                self.sys_reqs.append({'ID': r_id, 'Desc': desc, 'Method': method})
                success_count += 1
                
            self.refresh_tables()
            QMessageBox.information(self, "Başarılı", f"{success_count} adet sistem gereksinimi içe aktarıldı.")
        except Exception as e:
            QMessageBox.critical(self, "Hata", f"Dosya okunurken hata oluştu:\n{str(e)}")

    def del_sys_req(self):
        item = self.sys_tree.currentItem()
        if item:
            r_id = item.text(0)
            self.sys_reqs = [r for r in self.sys_reqs if r['ID'] != r_id]
            self.refresh_tables()

    def add_derived_req(self):
        if not self.check_active_project(): return
            
        raw_id = self.der_id_input.text().strip()
        desc = self.der_desc_input.text().strip()
        r_type = self.der_type_combo.currentText()
        parent = self.der_parent_combo.currentText()
        method = self.der_method_combo.currentText()

        if not raw_id or not desc or not parent:
            QMessageBox.warning(self, "Hata", "Lütfen tüm alanları doldurun. En az 1 Üst Gereksinim seçilmelidir.")
            return

        if r_type == "Donanım":
            r_id = f"DGÖ-{raw_id}"
        else:
            r_id = f"YGÖ-{raw_id}"

        if any(r['ID'] == r_id for r in self.derived_reqs):
            QMessageBox.warning(self, "Hata", "Bu ID zaten mevcut!")
            return

        self.derived_reqs.append({'ID': r_id, 'Type': r_type, 'Parent': parent, 'Desc': desc, 'Method': method})
        self.refresh_tables()
        self.der_id_input.clear()
        self.der_desc_input.clear()

    def del_hw_req(self):
        item = self.hw_tree.currentItem()
        if item:
            r_id = item.text(0)
            self.derived_reqs = [r for r in self.derived_reqs if r['ID'] != r_id]
            self.refresh_tables()

    def del_sw_req(self):
        item = self.sw_tree.currentItem()
        if item:
            r_id = item.text(0)
            self.derived_reqs = [r for r in self.derived_reqs if r['ID'] != r_id]
            self.refresh_tables()

    def export_to_excel(self):
        if not self.check_active_project(): return
        if not self.sys_reqs and not self.derived_reqs:
            QMessageBox.warning(self, "Hata", "Dışa aktarılacak veri yok.")
            return

        path, _ = QFileDialog.getSaveFileName(self, "Excel Kaydet", f"{self.active_project}_Traceability.xlsx", "Excel Dosyaları (*.xlsx)")
        if not path: return

        df_sys = pd.DataFrame(self.sys_reqs).rename(columns={'ID': 'Sistem Gereksinimi ID', 'Method': 'Doğrulama Yöntemi', 'Desc': 'Açıklama'})
        df_der = pd.DataFrame(self.derived_reqs).rename(columns={'ID': 'Türetilmiş ID', 'Type': 'Tip', 'Parent': 'Bağlı Üst ID', 'Method': 'Doğrulama Yöntemi', 'Desc': 'Açıklama'})

        if not df_der.empty:
            df_sw = df_der[df_der['Tip'] == 'Yazılım'].drop(columns=['Tip'])
            df_hw = df_der[df_der['Tip'] == 'Donanım'].drop(columns=['Tip'])
        else:
            df_sw = pd.DataFrame()
            df_hw = pd.DataFrame()

        # Ayrı Donanım Matrisi
        hw_trace_data = [{"Türetilmiş ID": req['ID'], "Bağlı Sistem ID": req['Parent']} for req in self.derived_reqs if req['Type'] == 'Donanım']
        hw_matrix_df = pd.DataFrame(hw_trace_data)
        if hw_matrix_df.empty:
            hw_matrix_df = pd.DataFrame(columns=["Türetilmiş ID", "Bağlı Sistem ID"])

        # Ayrı Yazılım Matrisi
        sw_trace_data = [{"Türetilmiş ID": req['ID'], "Bağlı Sistem ID": req['Parent']} for req in self.derived_reqs if req['Type'] == 'Yazılım']
        sw_matrix_df = pd.DataFrame(sw_trace_data)
        if sw_matrix_df.empty:
            sw_matrix_df = pd.DataFrame(columns=["Türetilmiş ID", "Bağlı Sistem ID"])

        try:
            with pd.ExcelWriter(path, engine='openpyxl') as writer:
                if not df_sys.empty: df_sys.to_excel(writer, sheet_name='Sistem Gereksinimleri', index=False)
                if not df_hw.empty: df_hw.to_excel(writer, sheet_name='Donanım Gereksinimleri', index=False)
                if not df_sw.empty: df_sw.to_excel(writer, sheet_name='Yazılım Gereksinimleri', index=False)
                hw_matrix_df.to_excel(writer, sheet_name='Donanım İzlenebilirlik Matrisi', index=False)
                sw_matrix_df.to_excel(writer, sheet_name='Yazılım İzlenebilirlik Matrisi', index=False)
                
            QMessageBox.information(self, "Başarılı", "Donanım ve Yazılım matrisleri ayrı sayfalar halinde Excel dosyasına kaydedildi!")
        except Exception as e:
            QMessageBox.critical(self, "Hata", f"Dosya kaydedilirken hata oluştu:\n{str(e)}")

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = TraceabilityApp()
    window.show()
    sys.exit(app.exec())