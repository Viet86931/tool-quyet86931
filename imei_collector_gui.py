import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import subprocess
import threading
import time
import json
import os
import platform
from datetime import datetime

class IMEICollectorGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("iPhone Info Collector Tool")
        self.root.geometry("1000x700")
        self.root.resizable(True, True)
        
        # Phát hiện hệ điều hành
        self.is_windows = platform.system() == "Windows"
        self.is_mac = platform.system() == "Darwin"
        
        # Cấu hình màu sắc
        self.bg_color = "#0F172A"
        self.fg_color = "#F8FAFC"
        self.accent_color = "#38BDF8"
        self.success_color = "#4ADE80"
        self.warning_color = "#F59E0B"
        self.error_color = "#F87171"
        
        self.root.configure(bg=self.bg_color)
        
        # Biến theo dõi
        self.is_monitoring = False
        self.monitor_thread = None
        self.ideviceinfo_path = None
        self.idevice_id_path = None
        
        # File lưu trữ
        self.cache_file = "device_cache.json"
        
        # Bộ nhớ đệm
        self.device_cache = self.load_cache()
        
        # Các trường thông tin
        self.available_fields = {
            'IMEI': 'InternationalMobileEquipmentIdentity',
            'IMEI 2': 'InternationalMobileEquipmentIdentity2',
            'Serial Number': 'SerialNumber',
            'Model': 'ProductType',
            'Storage': 'TotalDiskCapacity',
        }
        
        self.field_vars = {}
        self.find_tools()
        self.setup_ui()
    
     
    def find_tools(self):
        """Tìm đường dẫn libimobiledevice tools"""
        script_dir = os.path.dirname(os.path.abspath(__file__))
        tools_dir = os.path.join(script_dir, "tools")
        
        if self.is_windows:
            tool_names = ('ideviceinfo.exe', 'idevice_id.exe')
        else:
            tool_names = ('ideviceinfo', 'idevice_id')
        
        # Tìm trong thư mục tools
        if os.path.exists(tools_dir):
            for root, dirs, files in os.walk(tools_dir):
                if tool_names[0] in files and tool_names[1] in files:
                    self.ideviceinfo_path = os.path.join(root, tool_names[0])
                    self.idevice_id_path = os.path.join(root, tool_names[1])
                    return True
        
        # Trên Mac, thử tìm trong system (nếu đã cài bằng brew)
        if self.is_mac:
            try:
                result = subprocess.run(['which', 'ideviceinfo'], capture_output=True, text=True)
                if result.returncode == 0:
                    self.ideviceinfo_path = result.stdout.strip()
                    result = subprocess.run(['which', 'idevice_id'], capture_output=True, text=True)
                    if result.returncode == 0:
                        self.idevice_id_path = result.stdout.strip()
                        return True
            except:
                pass
        
        return False
    
    def setup_ui(self):
        # Header
        header_frame = tk.Frame(self.root, bg=self.bg_color, pady=15)
        header_frame.pack(fill="x")
        
        title_label = tk.Label(
            header_frame,
            text="📱 iPhone Info Collector",
            font=("Arial", 18, "bold") if self.is_mac else ("Inter", 18, "bold"),
            bg=self.bg_color,
            fg=self.fg_color
        )
        title_label.pack()
        
        subtitle_label = tk.Label(
            header_frame,
            text="Tự động thu thập thông tin khi cắm iPhone",
            font=("Arial", 9) if self.is_mac else ("Inter", 9),
            bg=self.bg_color,
            fg="#94A3B8"
        )
        subtitle_label.pack()
        
        # Main container
        main_container = tk.Frame(self.root, bg=self.bg_color)
        main_container.pack(fill="both", expand=True, padx=15, pady=(0, 10))
        
        # Left panel - Settings
        left_panel = tk.Frame(main_container, bg="#1E293B", width=280)
        left_panel.pack(side="left", fill="y", padx=(0, 10))
        left_panel.pack_propagate(False)
        
        # Status
        status_frame = tk.Frame(left_panel, bg="#1E293B", padx=15, pady=15)
        status_frame.pack(fill="x")
        
        tk.Label(
            status_frame,
            text="⚡ Trạng thái",
            font=("Arial", 10, "bold") if self.is_mac else ("Inter", 10, "bold"),
            bg="#1E293B",
            fg="#94A3B8"
        ).pack(anchor="w")
        
        self.status_label = tk.Label(
            status_frame,
            text="Chưa kết nối",
            font=("Arial", 10) if self.is_mac else ("Inter", 10),
            bg="#1E293B",
            fg=self.warning_color,
            wraplength=250,
            justify="left"
        )
        self.status_label.pack(anchor="w", pady=(5, 0))
        
        # Tools status
        tools_status = "✅ Tools OK" if self.ideviceinfo_path else "❌ Thiếu tools"
        tools_color = self.success_color if self.ideviceinfo_path else self.error_color
        
        tk.Label(
            status_frame,
            text=tools_status,
            font=("Arial", 8) if self.is_mac else ("Inter", 8),
            bg="#1E293B",
            fg=tools_color
        ).pack(anchor="w", pady=(5, 0))
        
        # Separator
        tk.Frame(left_panel, bg="#334155", height=1).pack(fill="x", pady=10)
        
        # Field selection
        selection_frame = tk.Frame(left_panel, bg="#1E293B", padx=15, pady=5)
        selection_frame.pack(fill="x")
        
        tk.Label(
            selection_frame,
            text="📋 Chọn thông tin cần lấy",
            font=("Arial", 10, "bold") if self.is_mac else ("Inter", 10, "bold"),
            bg="#1E293B",
            fg=self.fg_color
        ).pack(anchor="w", pady=(0, 10))
        
        # Tạo checkboxes
        for field_name in self.available_fields.keys():
            var = tk.BooleanVar(value=True if field_name in ['IMEI', 'Serial Number', 'Model'] else False)
            self.field_vars[field_name] = var
            
            cb = tk.Checkbutton(
                selection_frame,
                text=field_name,
                variable=var,
                bg="#1E293B",
                fg=self.fg_color,
                selectcolor="#334155",
                activebackground="#1E293B",
                activeforeground=self.accent_color,
                font=("Arial", 9) if self.is_mac else ("Inter", 9),
                cursor="hand2",
                command=self.update_output_display
            )
            cb.pack(anchor="w", pady=3)
        
        # Quick select buttons
        quick_frame = tk.Frame(left_panel, bg="#1E293B", padx=15, pady=10)
        quick_frame.pack(fill="x")
        
        tk.Button(
            quick_frame,
            text="✓ Chọn tất cả",
            command=self.select_all_fields,
            bg="#334155",
            fg=self.fg_color,
            font=("Arial", 8) if self.is_mac else ("Inter", 8),
            relief="flat",
            cursor="hand2",
            padx=8,
            pady=4
        ).pack(side="left", padx=(0, 5))
        
        tk.Button(
            quick_frame,
            text="✗ Bỏ chọn",
            command=self.deselect_all_fields,
            bg="#334155",
            fg=self.fg_color,
            font=("Arial", 8) if self.is_mac else ("Inter", 8),
            relief="flat",
            cursor="hand2",
            padx=8,
            pady=4
        ).pack(side="left")
        
        # Separator
        tk.Frame(left_panel, bg="#334155", height=1).pack(fill="x", pady=10)
        
        # Control buttons
        control_frame = tk.Frame(left_panel, bg="#1E293B", padx=15, pady=10)
        control_frame.pack(fill="x")
        
        self.start_button = tk.Button(
            control_frame,
            text="▶ Bắt đầu",
            command=self.start_monitoring,
            bg=self.success_color,
            fg="#000000",
            font=("Arial", 10, "bold") if self.is_mac else ("Inter", 10, "bold"),
            relief="flat",
            cursor="hand2",
            pady=8
        )
        self.start_button.pack(fill="x", pady=(0, 5))
        
        self.stop_button = tk.Button(
            control_frame,
            text="⏸ Dừng",
            command=self.stop_monitoring,
            bg=self.error_color,
            fg="#000000",
            font=("Arial", 10, "bold") if self.is_mac else ("Inter", 10, "bold"),
            relief="flat",
            cursor="hand2",
            state="disabled",
            pady=8
        )
        self.stop_button.pack(fill="x", pady=(0, 5))
        
        if not self.is_mac or not self.ideviceinfo_path:
            tk.Button(
                control_frame,
                text="📂 Chọn tools",
                command=self.select_tools_folder,
                bg="#334155",
                fg=self.fg_color,
                font=("Arial", 8) if self.is_mac else ("Inter", 8),
                relief="flat",
                cursor="hand2",
                pady=6
            ).pack(fill="x")
        
        # Right panel - Output
        right_panel = tk.Frame(main_container, bg=self.bg_color)
        right_panel.pack(side="left", fill="both", expand=True)
        
        # Output header
        output_header = tk.Frame(right_panel, bg=self.bg_color)
        output_header.pack(fill="x", pady=(0, 5))
        
        self.output_title = tk.Label(
            output_header,
            text="📄 Dữ liệu đã thu thập",
            font=("Arial", 11, "bold") if self.is_mac else ("Inter", 11, "bold"),
            bg=self.bg_color,
            fg=self.fg_color
        )
        self.output_title.pack(side="left")
        
        self.count_label = tk.Label(
            output_header,
            text="(0 thiết bị)",
            font=("Arial", 9) if self.is_mac else ("Inter", 9),
            bg=self.bg_color,
            fg="#94A3B8"
        )
        self.count_label.pack(side="left", padx=10)
        
        # Text editor
        text_frame = tk.Frame(right_panel, bg="#1E293B", relief="flat")
        text_frame.pack(fill="both", expand=True)
        
        self.output_text = scrolledtext.ScrolledText(
            text_frame,
            font=("Menlo", 10) if self.is_mac else ("Consolas", 10),
            bg="#1E293B",
            fg=self.fg_color,
            insertbackground=self.accent_color,
            selectbackground=self.accent_color,
            selectforeground="#000000",
            relief="flat",
            padx=15,
            pady=15,
            wrap="none"
        )
        self.output_text.pack(fill="both", expand=True)
        
        # Bottom buttons
        bottom_frame = tk.Frame(right_panel, bg=self.bg_color, pady=10)
        bottom_frame.pack(fill="x")
        
        tk.Button(
            bottom_frame,
            text="📋 Copy tất cả",
            command=self.copy_to_clipboard,
            bg="#334155",
            fg=self.fg_color,
            font=("Arial", 9, "bold") if self.is_mac else ("Inter", 9, "bold"),
            padx=15,
            pady=6,
            relief="flat",
            cursor="hand2"
        ).pack(side="left")
        
        tk.Button(
            bottom_frame,
            text="🗑️ Xóa hết",
            command=self.clear_all_data,
            bg="#334155",
            fg=self.fg_color,
            font=("Arial", 9, "bold") if self.is_mac else ("Inter", 9, "bold"),
            padx=15,
            pady=6,
            relief="flat",
            cursor="hand2"
        ).pack(side="right")
        
        self.update_output_display()
        if self.is_mac and not self.ideviceinfo_path:
            self.root.after(1000, self.check_and_install_libimobiledevice)
            
    def select_all_fields(self):
        for var in self.field_vars.values():
            var.set(True)
        self.update_output_display()
    
    def deselect_all_fields(self):
        for var in self.field_vars.values():
            var.set(False)
        self.update_output_display()
    
    def load_cache(self):
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return {}
        return {}
    
    def save_cache(self):
        with open(self.cache_file, 'w', encoding='utf-8') as f:
            json.dump(self.device_cache, f, indent=2, ensure_ascii=False)
    
    def get_selected_field_names(self):
        return [name for name, var in self.field_vars.items() if var.get()]
    
    def format_model_name(self, product_type):
        model_map = {
            'iPhone14,2': 'iPhone 13 Pro',
            'iPhone14,3': 'iPhone 13 Pro Max',
            'iPhone14,4': 'iPhone 13 mini',
            'iPhone14,5': 'iPhone 13',
            'iPhone14,6': 'iPhone SE 3',
            'iPhone14,7': 'iPhone 14',
            'iPhone14,8': 'iPhone 14 Plus',
            'iPhone15,2': 'iPhone 14 Pro',
            'iPhone15,3': 'iPhone 14 Pro Max',
            'iPhone15,4': 'iPhone 15',
            'iPhone15,5': 'iPhone 15 Plus',
            'iPhone16,1': 'iPhone 15 Pro',
            'iPhone16,2': 'iPhone 15 Pro Max',
            'iPhone17,1': 'iPhone 16 Pro',
            'iPhone17,2': 'iPhone 16 Pro Max',
            'iPhone17,3': 'iPhone 16',
            'iPhone17,4': 'iPhone 16 Plus',
        }
        return model_map.get(product_type, product_type)
    
    def format_storage(self, capacity_str):
        try:
            capacity_bytes = int(capacity_str)
            capacity_gb = capacity_bytes / (1024**3)
            
            if capacity_gb < 70:
                return "64GB"
            elif capacity_gb < 140:
                return "128GB"
            elif capacity_gb < 280:
                return "256GB"
            elif capacity_gb < 550:
                return "512GB"
            else:
                return "1TB"
        except:
            return "N/A"
    
    def draw_table(self, selected_fields, devices_data):
        if not devices_data:
            return "Chưa có dữ liệu.\nNhấn 'Bắt đầu' và cắm iPhone vào...\n"
        
        col_widths = []
        for field in selected_fields:
            max_width = len(field)
            for device in devices_data:
                value = str(device.get(field, "N/A"))
                max_width = max(max_width, len(value))
            col_widths.append(max_width + 2)
        
        def make_line(left, middle, right, fill="─"):
            parts = [fill * w for w in col_widths]
            return left + middle.join(parts) + right + "\n"
        
        result = ""
        result += make_line("┌", "┬", "┐")
        
        header_parts = []
        for i, field in enumerate(selected_fields):
            header_parts.append(field.center(col_widths[i]))
        result += "│" + "│".join(header_parts) + "│\n"
        
        result += make_line("├", "┼", "┤", "═")
        
        for idx, device in enumerate(devices_data):
            row_parts = []
            for i, field in enumerate(selected_fields):
                value = str(device.get(field, "N/A"))
                row_parts.append(value.ljust(col_widths[i]))
            result += "│" + "│".join(row_parts) + "│\n"
            
            if idx < len(devices_data) - 1:
                result += make_line("├", "┼", "┤")
        
        result += make_line("└", "┴", "┘")
        
        return result
    
    def update_output_display(self):
        self.output_text.delete(1.0, tk.END)
        
        if not self.device_cache:
            self.output_text.insert(tk.END, "Chưa có dữ liệu.\nNhấn 'Bắt đầu' và cắm iPhone vào...\n")
            self.count_label.config(text="(0 thiết bị)")
            self.output_title.config(text="📄 Dữ liệu đã thu thập")
            return
        
        selected_fields = self.get_selected_field_names()
        
        if not selected_fields:
            self.output_text.insert(tk.END, "Vui lòng chọn ít nhất một trường thông tin.\n")
            self.output_title.config(text="📄 Dữ liệu đã thu thập")
            return
        
        devices_data = list(self.device_cache.values())
        
        if len(selected_fields) == 1:
            self.output_title.config(text=f"📄 {selected_fields[0]}")
            field_name = selected_fields[0]
            
            for idx, device in enumerate(devices_data, 1):
                value = device.get(field_name, "N/A")
                self.output_text.insert(tk.END, f"{value}\n")
        else:
            self.output_title.config(text="📄 Dữ liệu dạng bảng")
            table = self.draw_table(selected_fields, devices_data)
            self.output_text.insert(tk.END, table)
        
        self.count_label.config(text=f"({len(self.device_cache)} thiết bị)")
    
    def check_device_connected(self):
        if not self.idevice_id_path:
            return False
            
        try:
            kwargs = {'capture_output': True, 'text': True, 'timeout': 2}
            if self.is_windows:
                kwargs['creationflags'] = subprocess.CREATE_NO_WINDOW
            
            result = subprocess.run([self.idevice_id_path, '-l'], **kwargs)
            return bool(result.stdout.strip())
        except:
            return False
    
    def get_device_info(self, field_key):
        if not self.ideviceinfo_path:
            return None
            
        try:
            kwargs = {'capture_output': True, 'text': True, 'timeout': 5}
            if self.is_windows:
                kwargs['creationflags'] = subprocess.CREATE_NO_WINDOW
            
            result = subprocess.run([self.ideviceinfo_path, '-k', field_key], **kwargs)
            
            if result.returncode == 0:
                value = result.stdout.strip()
                return value if value else None
            return None
        except Exception as e:
            return None
    
    def get_selected_fields_info(self):
        info = {}
        
        for field_name, var in self.field_vars.items():
            if var.get():
                field_key = self.available_fields[field_name]
                value = self.get_device_info(field_key)
                
                if value:
                    if field_name == 'Model':
                        value = self.format_model_name(value)
                    elif field_name == 'Storage':
                        value = self.format_storage(value)
                    
                    info[field_name] = value
                else:
                    info[field_name] = "N/A"
        
        return info
    
    def monitor_device(self):
        last_device_state = False
        
        while self.is_monitoring:
            try:
                device_connected = self.check_device_connected()
                
                if device_connected and not last_device_state:
                    self.update_status("🔍 Đang đọc thông tin...", self.accent_color)
                    time.sleep(2)
                    
                    udid = self.get_device_info('UniqueDeviceID')
                    
                    if udid:
                        if udid in self.device_cache:
                            self.update_status(f"⚠️ Thiết bị đã tồn tại (bỏ qua)", self.warning_color)
                        else:
                            device_info = self.get_selected_fields_info()
                            
                            if device_info:
                                device_info['timestamp'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                                self.device_cache[udid] = device_info
                                
                                self.save_cache()
                                self.root.after(0, self.update_output_display)
                                
                                display_info = device_info.get('Model', device_info.get('Serial Number', 'Unknown'))
                                self.update_status(f"✅ Đã thêm: {display_info}", self.success_color)
                            else:
                                self.update_status("❌ Không đọc được dữ liệu", self.error_color)
                    else:
                        self.update_status("❌ Không đọc được UDID", self.error_color)
                
                elif device_connected:
                    self.update_status("📱 iPhone đã kết nối", self.success_color)
                else:
                    self.update_status("⏳ Chờ iPhone...", self.warning_color)
                
                last_device_state = device_connected
                time.sleep(1)
                
            except Exception as e:
                print(f"Lỗi: {str(e)}")
                time.sleep(2)
    
    def update_status(self, message, color):
        self.root.after(0, lambda: self.status_label.config(text=message, fg=color))
    
    def start_monitoring(self):
        if not self.ideviceinfo_path:
            messagebox.showerror(
                "Lỗi",
                "Chưa tìm thấy libimobiledevice tools!\n\n" +
                ("Cài đặt: brew install libimobiledevice" if self.is_mac else "Vui lòng nhấn 'Chọn tools'")
            )
            return
        
        if not any(var.get() for var in self.field_vars.values()):
            messagebox.showwarning(
                "Cảnh báo",
                "Vui lòng chọn ít nhất một trường thông tin cần lấy!"
            )
            return
        
        if not self.is_monitoring:
            self.is_monitoring = True
            self.start_button.config(state="disabled", bg="#64748B")
            self.stop_button.config(state="normal", bg=self.error_color)
            
            self.monitor_thread = threading.Thread(target=self.monitor_device, daemon=True)
            self.monitor_thread.start()
            
            self.update_status("🟢 Đang theo dõi...", self.success_color)
    
    def stop_monitoring(self):
        self.is_monitoring = False
        self.start_button.config(state="normal", bg=self.success_color)
        self.stop_button.config(state="disabled", bg="#64748B")
        self.update_status("🔴 Đã dừng", self.error_color)
    
    def clear_all_data(self):
        if not self.device_cache:
            messagebox.showinfo("Thông báo", "Không có dữ liệu để xóa!")
            return
        
        if messagebox.askyesno(
            "Xác nhận", 
            f"Bạn có chắc muốn xóa dữ liệu của {len(self.device_cache)} thiết bị?"
        ):
            self.device_cache = {}
            self.save_cache()
            self.update_output_display()
            self.update_status("🗑️ Đã xóa hết dữ liệu", self.warning_color)
    
    def copy_to_clipboard(self):
        content = self.output_text.get(1.0, tk.END).strip()
        if content and content != "Chưa có dữ liệu.\nNhấn 'Bắt đầu' và cắm iPhone vào...":
            self.root.clipboard_clear()
            self.root.clipboard_append(content)
            self.update_status("📋 Đã copy!", self.accent_color)
            self.root.after(2000, lambda: self.update_status("⏳ Chờ iPhone...", self.warning_color) if not self.is_monitoring else None)
        else:
            messagebox.showwarning("Cảnh báo", "Không có dữ liệu để copy!")
    
    def select_tools_folder(self):
        folder = filedialog.askdirectory(title="Chọn thư mục chứa ideviceinfo")
        
        if folder:
            if self.is_windows:
                ideviceinfo = os.path.join(folder, 'ideviceinfo.exe')
                idevice_id = os.path.join(folder, 'idevice_id.exe')
            else:
                ideviceinfo = os.path.join(folder, 'ideviceinfo')
                idevice_id = os.path.join(folder, 'idevice_id')
            
            if os.path.exists(ideviceinfo) and os.path.exists(idevice_id):
                self.ideviceinfo_path = ideviceinfo
                self.idevice_id_path = idevice_id
                self.update_status("✅ Đã tìm thấy tools", self.success_color)
                messagebox.showinfo("Thành công", "Đã tìm thấy tools!")
            else:
                messagebox.showerror(
                    "Lỗi",
                    f"Không tìm thấy ideviceinfo trong thư mục này!"
                )
    def check_and_install_libimobiledevice(self):
    """Kiểm tra và tự động cài libimobiledevice trên Mac"""
    # Kiểm tra đã cài chưa
    try:
        result = subprocess.run(['which', 'ideviceinfo'], 
                              capture_output=True, text=True, timeout=2)
        if result.returncode == 0:
            self.ideviceinfo_path = result.stdout.strip()  # ← THÊM DÒNG NÀY
            result = subprocess.run(['which', 'idevice_id'], 
                                  capture_output=True, text=True, timeout=2)
            if result.returncode == 0:
                self.idevice_id_path = result.stdout.strip()  # ← THÊM DÒNG NÀY
                self.update_status("✅ libimobiledevice: OK", self.success_color)
                return True
    except:
        pass
    
        
        # Chưa cài → hiển thị hộp thoại
        response = messagebox.askyesno(
            "Cần cài đặt công cụ",
            "App cần libimobiledevice để đọc thông tin iPhone.\n\n"
            "Bạn có muốn tự động cài đặt không?\n\n"
            "(Cần nhập mật khẩu Mac)"
        )
        
        if response:
            # Tự động cài
            self.auto_install_libimobiledevice()
        else:
            # Hướng dẫn cài thủ công
            messagebox.showinfo(
                "Hướng dẫn cài thủ công",
                "Mở Terminal và chạy lệnh:\n\n"
                "brew install libimobiledevice\n\n"
                "Sau đó khởi động lại app."
            )
            self.root.quit()
    
    def auto_install_libimobiledevice(self):
        """Tự động cài libimobiledevice"""
        install_window = tk.Toplevel(self.root)
        install_window.title("Đang cài đặt...")
        install_window.geometry("400x200")
        install_window.configure(bg=self.bg_color)
        
        status_label = tk.Label(
            install_window,
            text="Đang cài đặt libimobiledevice...\nVui lòng đợi 2-5 phút...",
            bg=self.bg_color,
            fg=self.fg_color,
            font=("Arial", 12)
        )
        status_label.pack(pady=50)
        
        def install_thread():
            try:
                # Kiểm tra Homebrew
                result = subprocess.run(['which', 'brew'], 
                                      capture_output=True, text=True)
                if result.returncode != 0:
                    # Cài Homebrew trước
                    status_label.config(text="Đang cài Homebrew...\n(Lần đầu có thể mất 10 phút)")
                    
                    # Mở Terminal để cài Homebrew (cần tương tác)
                    script = '''
                    tell application "Terminal"
                        activate
                        do script "/bin/bash -c \\"$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)\\""
                    end tell
                    '''
                    subprocess.run(['osascript', '-e', script])
                    
                    messagebox.showinfo(
                        "Cài Homebrew",
                        "Terminal đã mở để cài Homebrew.\n\n"
                        "Làm theo hướng dẫn trong Terminal,\n"
                        "sau đó khởi động lại app."
                    )
                    install_window.destroy()
                    self.root.quit()
                    return
                
                # Cài libimobiledevice
                status_label.config(text="Đang cài libimobiledevice...\nVui lòng đợi...")
                
                process = subprocess.Popen(
                    ['brew', 'install', 'libimobiledevice'],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True
                )
                
                stdout, stderr = process.communicate()
                
                if process.returncode == 0:
                    install_window.destroy()
                    self.find_tools()

                    messagebox.showinfo(
                        "Thành công",
                        "Đã cài đặt libimobiledevice!\n\nApp sẵn sàng sử dụng."
                    )
                    self.update_status("✅ libimobiledevice: OK", self.success_color)
                else:
                    install_window.destroy()
                    messagebox.showerror(
                        "Lỗi",
                        f"Không thể cài đặt tự động.\n\n"
                        f"Vui lòng chạy thủ công:\n"
                        f"brew install libimobiledevice\n\n"
                        f"Lỗi: {stderr}"
                    )
                    self.root.quit()
            
            except Exception as e:
                install_window.destroy()
                messagebox.showerror(
                    "Lỗi",
                    f"Không thể cài đặt tự động.\n\n"
                    f"Vui lòng chạy thủ công:\n"
                    f"brew install libimobiledevice\n\n"
                    f"Lỗi: {str(e)}"
                )
                self.root.quit()
        
        # Chạy trong thread riêng
        thread = threading.Thread(target=install_thread, daemon=True)
        thread.start()   
def main():
    root = tk.Tk()
    app = IMEICollectorGUI(root)
    
    try:
        root.iconbitmap('icon.ico')
    except:
        pass
    
    root.mainloop()

if __name__ == "__main__":
    main()
