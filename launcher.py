import customtkinter as ctk
import minecraft_launcher_lib as mclib
import subprocess
import uuid
import threading
import os
import json
import urllib.request
import urllib.parse
import tkinter as tk
from PIL import Image
from io import BytesIO

class ZAALauncher(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Başlık ve Pencere Ayarları
        self.title("ZAA LAUNCHER")
        self.geometry("1020x680")
        
        # Logo ve İkon
        try:
            icon_path = os.path.join(os.path.dirname(os.path.realpath(__file__)), "logoicon.png")
            if os.path.exists(icon_path):
                img = tk.PhotoImage(file=icon_path)
                self.wm_iconphoto(True, img)
        except:
            pass
        
        # Dosya Yolları
        self.minecraft_directory = os.path.join(os.getenv("APPDATA"), ".zaa_launcher")
        self.accounts_file = os.path.join(self.minecraft_directory, "accounts_v2.json")
        self.settings_file = os.path.join(self.minecraft_directory, "launcher_settings.json")
        
        if not os.path.exists(self.minecraft_directory): 
            os.makedirs(self.minecraft_directory)

        self.mods_directory = os.path.join(self.minecraft_directory, "mods")
        self.screenshots_directory = os.path.join(self.minecraft_directory, "screenshots")
        self.avatars_directory = os.path.join(self.minecraft_directory, "avatars")
        
        for folder in [self.mods_directory, self.screenshots_directory, self.avatars_directory]:
            if not os.path.exists(folder): 
                os.makedirs(folder)
        
        # Verileri Yükle
        self.selected_avatar_path = None
        self.accounts = self.load_accounts()
        self.launcher_settings = self.load_settings()
        
        # Tema ve RAM
        ctk.set_appearance_mode(self.launcher_settings.get("theme", "Dark"))
        self.current_ram = self.launcher_settings.get("ram", 2)
        
        # Grid Düzeni
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # --- SIDEBAR ---
        self.sidebar = ctk.CTkFrame(self, width=200, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        ctk.CTkLabel(self.sidebar, text="ZAA LAUNCHER", font=("Arial", 22, "bold")).pack(pady=30)

        self.create_menu_btn("Oyna", self.show_oyna)
        self.create_menu_btn("İndirici 🔍", self.show_indirici)
        self.create_menu_btn("Mod Yönetimi 🧩", self.show_modlar)
        self.create_menu_btn("Sunucular 🌐", self.show_sunucular)
        self.create_menu_btn("Hesaplar 👤", self.show_hesaplar)
        self.create_menu_btn("Ayarlar ⚙️", self.show_ayarlar)

        self.pages = {}
        for name in ["Oyna", "İndirici", "Modlar", "Sunucular", "Hesaplar", "Ayarlar"]:
            self.pages[name] = ctk.CTkFrame(self, fg_color="transparent")
        
        self.setup_pages()
        self.scan_versions()
        self.show_oyna()

    def select_avatar(self):
        file_path = ctk.filedialog.askopenfilename(filetypes=[("Resim", "*.png *.jpg *.jpeg")])
        if file_path:
            self.selected_avatar_path = file_path
            self.avatar_btn.configure(text="Foto Seçildi ✅", fg_color="#2ecc71")

    def load_settings(self):
        if os.path.exists(self.settings_file):
            try:
                with open(self.settings_file, "r") as f: return json.load(f)
            except: pass
        return {"theme": "Dark", "ram": 2, "java_path": ""}

    def save_settings(self):
        with open(self.settings_file, "w") as f: json.dump(self.launcher_settings, f)

    def change_theme(self, new_theme):
        selected = "Dark" if new_theme == "Karanlık" else "Light"
        ctk.set_appearance_mode(selected)
        self.launcher_settings["theme"] = selected
        self.save_settings()

    def select_java_path(self):
        file_path = ctk.filedialog.askopenfilename(
            title="javaw.exe veya java Seçin",
            filetypes=[("Java Executable", "javaw.exe java.exe java"), ("Tüm Dosyalar", "*.*")]
        )
        if file_path:
            self.launcher_settings["java_path"] = file_path
            self.save_settings()
            self.java_entry.delete(0, "end")
            self.java_entry.insert(0, file_path)

    def scan_versions(self):
        v_path = os.path.join(self.minecraft_directory, "versions")
        base = ["1.21.1", "1.20.1", "1.19.4", "1.16.5", "1.8.9"]
        found = [f for f in os.listdir(v_path) if os.path.isdir(os.path.join(v_path, f))] if os.path.exists(v_path) else []
        final = sorted(list(set(base + found)), reverse=True)
        self.ver_selector.configure(values=final)
        if final: self.ver_selector.set(final[0])

    def setup_pages(self):
        # --- OYNA SAYFASI ---
        o = self.pages["Oyna"]
        ctk.CTkLabel(o, text="Hoş Geldin!", font=("Arial", 32, "bold")).pack(pady=40)
        self.acc_selector = ctk.CTkOptionMenu(o, values=[a["name"] for a in self.accounts] if self.accounts else ["Hesap Yok"])
        self.acc_selector.pack(pady=10)
        
        v_frame = ctk.CTkFrame(o, fg_color="transparent")
        v_frame.pack(pady=10)
        self.ver_selector = ctk.CTkOptionMenu(v_frame, values=["1.21.1"])
        self.ver_selector.pack(side="left", padx=5)
        ctk.CTkButton(v_frame, text="🔄", width=30, command=self.scan_versions).pack(side="left")

        self.launch_btn = ctk.CTkButton(o, text="OYUNU BAŞLAT", height=60, width=300, font=("Arial", 16, "bold"), fg_color="#2ecc71", command=self.start_launch)
        self.launch_btn.pack(pady=30)
        self.p_bar = ctk.CTkProgressBar(o, width=500); self.p_bar.set(0); self.p_bar.pack(pady=10)
        self.status_lbl = ctk.CTkLabel(o, text="Hazır", font=("Arial", 12)); self.status_lbl.pack()

        # --- İNDİRİCİ SAYFASI ---
        d = self.pages["İndirici"]
        ctk.CTkLabel(d, text="Sürüm ve Mod İndirici", font=("Arial", 22, "bold")).pack(pady=10)
        
        v_box = ctk.CTkFrame(d, fg_color="transparent")
        v_box.pack(pady=5)
        ctk.CTkLabel(v_box, text="Sürüm:").pack(side="left", padx=5)
        self.down_ver_entry = ctk.CTkEntry(v_box, width=120)
        self.down_ver_entry.insert(0, "1.20.1")
        self.down_ver_entry.pack(side="left", padx=5)
        ctk.CTkButton(v_box, text="Vanilya İndir", command=self.download_vanilla, fg_color="#3498db", width=110).pack(side="left", padx=5)
        ctk.CTkButton(v_box, text="Fabric Kur", command=self.download_fabric, fg_color="#9b59b6", width=110).pack(side="left", padx=5)
        ctk.CTkButton(v_box, text="CustomSkinLoader 🦊", command=self.download_csl_mod, fg_color="#e67e22", width=150).pack(side="left", padx=5)

        ctk.CTkLabel(d, text="🔍 Modrinth Mod Ara ve Yükle", font=("Arial", 16, "bold")).pack(pady=(15, 5))
        
        search_box = ctk.CTkFrame(d, fg_color="transparent")
        search_box.pack(pady=5)
        self.mod_search_entry = ctk.CTkEntry(search_box, placeholder_text="Mod adı yazın (ör. Sodium, JEI)...", width=350)
        self.mod_search_entry.pack(side="left", padx=5)
        ctk.CTkButton(search_box, text="Mod Ara", command=self.search_mods_thread, fg_color="#1abc9c", width=100).pack(side="left", padx=5)

        self.mod_results_frame = ctk.CTkScrollableFrame(d, width=750, height=280)
        self.mod_results_frame.pack(pady=10, fill="both", expand=True)

        # --- MODLAR SAYFASI ---
        m = self.pages["Modlar"]
        m_top = ctk.CTkFrame(m, fg_color="transparent")
        m_top.pack(pady=15, fill="x", padx=20)
        ctk.CTkLabel(m_top, text="Kurulu Modlar Yöneticisi", font=("Arial", 24, "bold")).pack(side="left")
        ctk.CTkButton(m_top, text="🔄 Yenile", width=100, command=self.refresh_installed_mods, fg_color="#3498db").pack(side="right")

        self.installed_mods_frame = ctk.CTkScrollableFrame(m, width=700, height=450)
        self.installed_mods_frame.pack(pady=10, padx=20, fill="both", expand=True)

        # --- SUNUCULAR SAYFASI ---
        s = self.pages["Sunucular"]
        ctk.CTkLabel(s, text="Popüler Sunucular", font=("Arial", 24, "bold")).pack(pady=15)
        s_list = ctk.CTkScrollableFrame(s, width=700, height=450)
        s_list.pack(pady=10, padx=20, fill="both", expand=True)
        servers = [
            ("Hypixel", "mc.hypixel.net", "1.8 - 1.20"), ("2b2t", "2b2t.org", "1.12.2 / 1.19"),
            ("CraftRise", "play.craftrise.tc", "1.8.9"), ("SonOyuncu", "play.sonoyuncu.network", "1.8.9"),
            ("Complex Gaming", "hub.mc-complex.com", "1.12 - 1.20"), ("Wynncraft", "play.wynncraft.com", "1.9 - 1.20"),
            ("JartexNetwork", "top.jartex.fun", "1.8 - 1.20"), ("PikaNetwork", "top.pika.host", "1.8 - 1.20"),
            ("CubeCraft", "play.cubecraft.net", "1.8 - 1.20"), ("ManaCube", "play.manacube.com", "1.8 - 1.20")
        ]
        for name, ip, ver in servers:
            f = ctk.CTkFrame(s_list); f.pack(fill="x", pady=5, padx=10)
            ctk.CTkLabel(f, text=name, font=("Arial", 14, "bold"), width=150, anchor="w").pack(side="left", padx=10)
            ctk.CTkLabel(f, text=ip, text_color="#3498db", width=200).pack(side="left", padx=10)
            ctk.CTkLabel(f, text=ver, font=("Arial", 12), width=100).pack(side="right", padx=10)

        # --- HESAPLAR SAYFASI ---
        h = self.pages["Hesaplar"]
        ctk.CTkLabel(h, text="Hesap Yönetimi", font=("Arial", 24, "bold")).pack(pady=10)
        
        self.user_entry = ctk.CTkEntry(h, placeholder_text="Kullanıcı Adı...", width=250); self.user_entry.pack(pady=5)
        
        self.acc_type_menu = ctk.CTkOptionMenu(h, values=["Normal / Crack", "Ely.by Hesap"], width=250)
        self.acc_type_menu.pack(pady=5)
        
        self.avatar_btn = ctk.CTkButton(h, text="Profil Fotoğrafı Seç", fg_color="#34495e", command=self.select_avatar)
        self.avatar_btn.pack(pady=5)
        ctk.CTkButton(h, text="Hesap Ekle", command=self.add_account, fg_color="#2ecc71").pack(pady=5)
        self.acc_list_frame = ctk.CTkScrollableFrame(h, width=450, height=250); self.acc_list_frame.pack(pady=10)

        # --- AYARLAR SAYFASI ---
        a = self.pages["Ayarlar"]
        ctk.CTkLabel(a, text="Sistem Ayarları", font=("Arial", 24, "bold")).pack(pady=15)
        
        self.theme_menu = ctk.CTkOptionMenu(a, values=["Karanlık", "Aydınlık"], command=self.change_theme)
        self.theme_menu.set("Karanlık" if self.launcher_settings["theme"] == "Dark" else "Aydınlık")
        self.theme_menu.pack(pady=5)
        
        f_frame = ctk.CTkFrame(a, fg_color="transparent"); f_frame.pack(pady=10)
        ctk.CTkButton(f_frame, text="📂 Modlar", width=120, command=lambda: os.startfile(self.mods_directory)).pack(side="left", padx=5)
        ctk.CTkButton(f_frame, text="📸 Ekran Görüntüleri", width=120, command=lambda: os.startfile(self.screenshots_directory)).pack(side="left", padx=5)
        
        self.ram_slider = ctk.CTkSlider(a, from_=1, to=16, command=self.update_ram); self.ram_slider.pack(pady=5)
        self.ram_slider.set(self.current_ram)
        self.ram_label = ctk.CTkLabel(a, text=f"{self.current_ram} GB"); self.ram_label.pack()

        ctk.CTkLabel(a, text="Özel Java Yolu (Boşsa Sistem Java'sı Kullanılır):", font=("Arial", 12, "bold")).pack(pady=(15, 2))
        j_frame = ctk.CTkFrame(a, fg_color="transparent")
        j_frame.pack(pady=5)
        self.java_entry = ctk.CTkEntry(j_frame, width=300, placeholder_text="Varsayılan (javaw.exe)")
        self.java_entry.pack(side="left", padx=5)
        if self.launcher_settings.get("java_path"):
            self.java_entry.insert(0, self.launcher_settings["java_path"])
        ctk.CTkButton(j_frame, text="Gözat ☕", width=80, command=self.select_java_path).pack(side="left")

        self.refresh_account_list()

    # --- DETAYLI MODRINTH MOD ARAMA VE GÖRSEL MANTIĞI ---
    def search_mods_thread(self):
        query = self.mod_search_entry.get().strip()
        if not query: return
        threading.Thread(target=self._exec_mod_search, args=(query,), daemon=True).start()

    def _exec_mod_search(self, query):
        for w in self.mod_results_frame.winfo_children(): w.destroy()
        loading_lbl = ctk.CTkLabel(self.mod_results_frame, text="Modlar aranıyor...")
        loading_lbl.pack(pady=10)

        try:
            url = f"https://api.modrinth.com/v2/search?query={urllib.parse.quote(query)}&facets=[[%22project_type:mod%22]]&limit=10"
            req = urllib.request.Request(url, headers={'User-Agent': 'ZAALauncher/1.0'})
            
            with urllib.request.urlopen(req) as response:
                data = json.loads(response.read().decode())
                hits = data.get("hits", [])

            self.after(0, loading_lbl.destroy)

            if not hits:
                self.after(0, lambda: ctk.CTkLabel(self.mod_results_frame, text="Hiç mod bulunamadı.").pack(pady=10))
                return

            for mod in hits:
                self.after(0, self._add_mod_to_list, mod)

        except Exception as e:
            self.after(0, loading_lbl.destroy)
            self.after(0, lambda: ctk.CTkLabel(self.mod_results_frame, text=f"Arama Hatası: {e}", text_color="red").pack(pady=10))

    def _add_mod_to_list(self, mod):
        f = ctk.CTkFrame(self.mod_results_frame)
        f.pack(fill="x", pady=6, padx=5)

        title = mod.get("title", "Bilinmeyen Mod")
        desc = mod.get("description", "")[:80] + "..." if len(mod.get("description", "")) > 80 else mod.get("description", "")
        proj_id = mod.get("project_id")
        icon_url = mod.get("icon_url")
        
        # Loader Bilgileri (Fabric, Forge, Quilt vb.)
        loaders = mod.get("display_categories", []) or mod.get("categories", [])
        known_loaders = [l.capitalize() for l in loaders if l.lower() in ["fabric", "forge", "neoforge", "quilt", "liteloader"]]
        loader_str = "/".join(known_loaders) if known_loaders else "Genel Mod"

        # Sürüm Bilgisi
        versions = mod.get("versions", [])
        if versions:
            ver_str = f"{versions[-1]} - {versions[0]}" if len(versions) > 1 else str(versions[0])
        else:
            ver_str = "Tüm Sürümler"

        # Sol Taraf: Mod Logosu / Görseli
        img_label = ctk.CTkLabel(f, text="📦", font=("Arial", 28), width=50, height=50)
        img_label.pack(side="left", padx=10, pady=5)

        if icon_url:
            threading.Thread(target=self._load_mod_icon, args=(icon_url, img_label), daemon=True).start()

        # Orta Taraf: Başlık, Açıklama ve Detaylar
        info_box = ctk.CTkFrame(f, fg_color="transparent")
        info_box.pack(side="left", fill="both", expand=True, padx=5, pady=5)

        # Başlık ve Loader Etiketi
        title_frame = ctk.CTkFrame(info_box, fg_color="transparent")
        title_frame.pack(fill="x")
        ctk.CTkLabel(title_frame, text=title, font=("Arial", 14, "bold"), anchor="w").pack(side="left")
        
        # Yükleyici Etiketi (Fabric/Forge)
        ctk.CTkLabel(title_frame, text=f" [{loader_str}] ", font=("Arial", 10, "bold"), text_color="#1abc9c").pack(side="left", padx=5)

        # Açıklama
        ctk.CTkLabel(info_box, text=desc, font=("Arial", 11), text_color="gray", anchor="w").pack(fill="x")
        
        # Sürüm Detayı
        ctk.CTkLabel(info_box, text=f"🎮 Desteklenen Sürümler: {ver_str}", font=("Arial", 10), text_color="#7f8c8d", anchor="w").pack(fill="x")

        # Sağ Taraf: İndir Butonu
        ctk.CTkButton(f, text="İndir 📥", width=80, fg_color="#2ecc71", command=lambda pid=proj_id, name=title: self.download_mod_thread(pid, name)).pack(side="right", padx=10)

    def _load_mod_icon(self, url, label):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'ZAALauncher/1.0'})
            with urllib.request.urlopen(req) as resp:
                data = resp.read()
            pil_img = Image.open(BytesIO(data)).resize((48, 48))
            ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(48, 48))
            self.after(0, label.configure, {"image": ctk_img, "text": ""})
        except:
            pass

    def download_mod_thread(self, project_id, mod_name):
        self.show_oyna()
        threading.Thread(target=self._exec_mod_download, args=(project_id, mod_name), daemon=True).start()

    def _exec_mod_download(self, project_id, mod_name):
        self.launch_btn.configure(state="disabled")
        self.after(0, self.status_lbl.configure, {"text": f"{mod_name} indiriliyor..."})
        try:
            url = f"https://api.modrinth.com/v2/project/{project_id}/version"
            req = urllib.request.Request(url, headers={'User-Agent': 'ZAALauncher/1.0'})
            
            with urllib.request.urlopen(req) as response:
                versions = json.loads(response.read().decode())

            if not versions:
                raise Exception("Bu mod için uygun indirme dosyası bulunamadı.")

            latest_file = versions[0]["files"][0]
            download_url = latest_file["url"]
            file_name = latest_file["filename"]

            dest = os.path.join(self.mods_directory, file_name)
            
            req_file = urllib.request.Request(download_url, headers={'User-Agent': 'ZAALauncher/1.0'})
            with urllib.request.urlopen(req_file) as response, open(dest, 'wb') as out_file:
                out_file.write(response.read())

            self.after(0, self.status_lbl.configure, {"text": f"{mod_name} mods klasörüne eklendi! ✅"})
            self.after(0, self.p_bar.set, 1.0)
            self.refresh_installed_mods()
        except Exception as e:
            self.after(0, self.show_error_popup, f"Mod İndirme Hatası: {str(e)}")
        self.after(0, self.launch_btn.configure, {"state": "normal"})

    # --- DAHİLİ MOD YÖNETİCİSİ ---
    def refresh_installed_mods(self):
        for w in self.installed_mods_frame.winfo_children(): w.destroy()
        if not os.path.exists(self.mods_directory): return

        files = os.listdir(self.mods_directory)
        mod_files = [f for f in files if f.endswith(".jar") or f.endswith(".disabled")]

        if not mod_files:
            ctk.CTkLabel(self.installed_mods_frame, text="Klasörde yüklü mod bulunamadı.", font=("Arial", 14)).pack(pady=20)
            return

        for filename in sorted(mod_files):
            f = ctk.CTkFrame(self.installed_mods_frame)
            f.pack(fill="x", pady=4, padx=5)

            is_active = filename.endswith(".jar")
            clean_name = filename.replace(".disabled", "")

            lbl = ctk.CTkLabel(f, text=clean_name, font=("Arial", 13, "bold"), anchor="w")
            lbl.pack(side="left", padx=10, fill="x", expand=True)

            ctk.CTkButton(f, text="Sil 🗑️", width=60, fg_color="#e74c3c", command=lambda fn=filename: self.delete_mod(fn)).pack(side="right", padx=5)

            switch_var = ctk.StringVar(value="on" if is_active else "off")
            sw = ctk.CTkSwitch(
                f, text="Aktif" if is_active else "Pasif", 
                variable=switch_var, onvalue="on", offvalue="off",
                command=lambda fn=filename, sv=switch_var: self.toggle_mod(fn, sv)
            )
            sw.pack(side="right", padx=10)

    def toggle_mod(self, filename, switch_var):
        src = os.path.join(self.mods_directory, filename)
        if switch_var.get() == "off":
            if filename.endswith(".jar"):
                dest = src + ".disabled"
                os.rename(src, dest)
        else:
            if filename.endswith(".disabled"):
                dest = src.replace(".disabled", "")
                os.rename(src, dest)
        self.refresh_installed_mods()

    def delete_mod(self, filename):
        file_path = os.path.join(self.mods_directory, filename)
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
                self.refresh_installed_mods()
            except Exception as e:
                self.show_error_popup(f"Mod silinemedi: {e}")

    def download_vanilla(self):
        ver = self.down_ver_entry.get().strip()
        if not ver: return
        self.show_oyna()
        threading.Thread(target=self._exec_download, args=(ver,), daemon=True).start()

    def download_fabric(self):
        ver = self.down_ver_entry.get().strip()
        if not ver: return
        self.show_oyna()
        threading.Thread(target=self._exec_fabric_download, args=(ver,), daemon=True).start()

    def download_csl_mod(self):
        self.show_oyna()
        threading.Thread(target=self._exec_csl_download, daemon=True).start()

    def _exec_csl_download(self):
        self.launch_btn.configure(state="disabled")
        self.after(0, self.status_lbl.configure, {"text": "CustomSkinLoader aranıyor..."})
        try:
            api_url = "https://api.github.com/repos/xfl03/MCCustomSkinLoader/releases/latest"
            headers = {'User-Agent': 'Mozilla/5.0'}
            req = urllib.request.Request(api_url, headers=headers)
            
            with urllib.request.urlopen(req) as resp:
                data = json.loads(resp.read().decode())
                
            download_url = None
            for asset in data.get("assets", []):
                if asset["name"].endswith(".jar"):
                    download_url = asset["browser_download_url"]
                    break
            
            if not download_url:
                raise Exception("İndirilebilir .jar dosyası bulunamadı.")

            self.after(0, self.status_lbl.configure, {"text": "CustomSkinLoader indiriliyor..."})
            dest = os.path.join(self.mods_directory, "CustomSkinLoader.jar")
            
            req_file = urllib.request.Request(download_url, headers=headers)
            with urllib.request.urlopen(req_file) as response, open(dest, 'wb') as out_file:
                out_file.write(response.read())
                
            self.after(0, self.status_lbl.configure, {"text": "CustomSkinLoader mod klasörüne eklendi! ✅"})
            self.after(0, self.p_bar.set, 1.0)
            self.refresh_installed_mods()
        except Exception as e:
            self.after(0, self.show_error_popup, f"Mod İndirme Hatası: {str(e)}")
        self.after(0, self.launch_btn.configure, {"state": "normal"})

    def _exec_download(self, ver):
        self.launch_btn.configure(state="disabled")
        cb = {"setStatus": lambda t: self.after(0, self.status_lbl.configure, {"text": t}),
              "setProgress": lambda p: self.after(0, self.p_bar.set, float(p)/100)}
        try:
            mclib.install.install_minecraft_version(ver, self.minecraft_directory, callback=cb)
            self.after(0, self.status_lbl.configure, {"text": f"{ver} başarıyla indirildi!"})
            self.scan_versions()
        except Exception as e:
            self.after(0, self.show_error_popup, str(e))
        self.after(0, self.launch_btn.configure, {"state": "normal"})

    def _exec_fabric_download(self, ver):
        self.launch_btn.configure(state="disabled")
        cb = {"setStatus": lambda t: self.after(0, self.status_lbl.configure, {"text": t}),
              "setProgress": lambda p: self.after(0, self.p_bar.set, float(p)/100)}
        try:
            self.after(0, self.status_lbl.configure, {"text": f"{ver} Vanilya tabanı hazırlanıyor..."})
            mclib.install.install_minecraft_version(ver, self.minecraft_directory, callback=cb)
            
            self.after(0, self.status_lbl.configure, {"text": "Fabric kuruluyor..."})
            mclib.fabric.install_fabric(ver, self.minecraft_directory, callback=cb)
            
            self.after(0, self.status_lbl.configure, {"text": f"Fabric {ver} hazır!"})
            self.scan_versions()
        except Exception as e:
            self.after(0, self.show_error_popup, str(e))
        self.after(0, self.launch_btn.configure, {"state": "normal"})

    def show_error_popup(self, msg):
        pop = ctk.CTkToplevel(self); pop.title("Hata"); pop.geometry("450x250")
        pop.attributes("-topmost", True)
        ctk.CTkLabel(pop, text="HATA!", text_color="red", font=("Arial", 16, "bold")).pack(pady=10)
        txt = ctk.CTkTextbox(pop, width=400, height=100); txt.insert("0.0", msg); txt.pack(pady=5)
        def copy(): self.clipboard_clear(); self.clipboard_append(msg)
        ctk.CTkButton(pop, text="Kopyala ve Kapat", command=lambda: [copy(), pop.destroy()]).pack(pady=10)

    def create_menu_btn(self, text, command):
        ctk.CTkButton(self.sidebar, text=text, fg_color="transparent", hover_color="#34495e", anchor="w", command=command).pack(fill="x", padx=10, pady=5)

    def show_page(self, name):
        for p in self.pages.values(): p.grid_forget()
        self.pages[name].grid(row=0, column=1, sticky="nsew")

    def show_oyna(self): self.show_page("Oyna")
    def show_indirici(self): self.show_page("İndirici")
    def show_modlar(self): 
        self.refresh_installed_mods()
        self.show_page("Modlar")
    def show_sunucular(self): self.show_page("Sunucular")
    def show_hesaplar(self): self.show_page("Hesaplar")
    def show_ayarlar(self): self.show_page("Ayarlar")

    def update_ram(self, val):
        self.current_ram = int(val); self.ram_label.configure(text=f"{self.current_ram} GB")
        self.launcher_settings["ram"] = self.current_ram; self.save_settings()

    def load_accounts(self):
        if os.path.exists(self.accounts_file):
            try:
                with open(self.accounts_file, "r") as f: return json.load(f)
            except: return []
        return []

    def add_account(self):
        n = self.user_entry.get().strip()
        acc_type = self.acc_type_menu.get()
        if n:
            avatar_path = "default"
            if self.selected_avatar_path:
                save_path = os.path.join(self.avatars_directory, f"{n}.png")
                img = Image.open(self.selected_avatar_path).resize((100, 100))
                img.save(save_path)
                avatar_path = save_path
            
            self.accounts.append({"name": n, "avatar": avatar_path, "type": acc_type})
            with open(self.accounts_file, "w") as f: json.dump(self.accounts, f)
            self.refresh_account_list(); self.user_entry.delete(0, 'end')
            self.selected_avatar_path = None
            self.avatar_btn.configure(text="Profil Fotoğrafı Seç", fg_color="#34495e")

    def remove_account(self, acc_obj):
        self.accounts.remove(acc_obj)
        if acc_obj["avatar"] != "default" and os.path.exists(acc_obj["avatar"]):
            try: os.remove(acc_obj["avatar"])
            except: pass
        with open(self.accounts_file, "w") as f: json.dump(self.accounts, f)
        self.refresh_account_list()

    def refresh_account_list(self):
        for w in self.acc_list_frame.winfo_children(): w.destroy()
        for acc in self.accounts:
            f = ctk.CTkFrame(self.acc_list_frame); f.pack(fill="x", pady=2, padx=5)
            try:
                if acc.get("avatar") != "default" and os.path.exists(acc.get("avatar", "")):
                    pil_img = Image.open(acc["avatar"]).resize((35, 35))
                    ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(35, 35))
                    ctk.CTkLabel(f, image=ctk_img, text="").pack(side="left", padx=5)
                else:
                    icon = "🦊" if acc.get("type") == "Ely.by Hesap" else "👤"
                    ctk.CTkLabel(f, text=icon, font=("Arial", 16)).pack(side="left", padx=5)
            except:
                ctk.CTkLabel(f, text="👤").pack(side="left", padx=5)
            
            acc_label = f"{acc['name']} (Ely.by)" if acc.get("type") == "Ely.by Hesap" else acc['name']
            ctk.CTkLabel(f, text=acc_label).pack(side="left", padx=10)
            ctk.CTkButton(f, text="Sil", width=40, fg_color="#e74c3c", command=lambda a=acc: self.remove_account(a)).pack(side="right", padx=5)
        
        if self.acc_selector:
            names = [a["name"] for a in self.accounts]
            self.acc_selector.configure(values=names if names else ["Hesap Yok"])

    def start_launch(self): threading.Thread(target=self.launch_logic, daemon=True).start()

    def launch_logic(self):
        u_name = self.acc_selector.get(); v = self.ver_selector.get()
        if u_name == "Hesap Yok": return
        self.launch_btn.configure(state="disabled")
        
        selected_acc = next((a for a in self.accounts if a["name"] == u_name), None)
        
        cb = {"setStatus": lambda t: self.after(0, self.status_lbl.configure, {"text": t}),
              "setProgress": lambda p: self.after(0, self.p_bar.set, float(p)/100)}
        
        try:
            mclib.install.install_minecraft_version(v, self.minecraft_directory, callback=cb)
            
            jvm_args = [f"-Xmx{self.current_ram}G", f"-Xms{min(self.current_ram, 2)}G"]
            
            if selected_acc and selected_acc.get("type") == "Ely.by Hesap":
                jvm_args.append("-Dely.by.auth=true")
            
            opts = {
                "username": u_name,
                "uuid": str(uuid.uuid4()),
                "token": "",
                "jvmArguments": jvm_args
            }

            custom_java = self.launcher_settings.get("java_path", "").strip()
            if custom_java and os.path.exists(custom_java):
                opts["executablePath"] = custom_java

            cmd = mclib.command.get_minecraft_command(v, self.minecraft_directory, opts)
            subprocess.Popen(cmd)
        except Exception as e:
            self.after(0, self.show_error_popup, str(e))
            
        self.after(0, self.launch_btn.configure, {"state": "normal"})
        self.after(0, self.status_lbl.configure, {"text": "Hazır"})

if __name__ == "__main__":
    app = ZAALauncher()
    app.mainloop()