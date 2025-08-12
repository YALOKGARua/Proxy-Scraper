import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import threading
from proxy_scraper import ProxyScraper, ProxyManager
from config import Config
import json
import requests
import time
try:
    import sv_ttk
    _HAS_SVTTK = True
except Exception:
    _HAS_SVTTK = False

class ProxyScraperGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Proxy Scraper")
        self.config = Config()
        width = int(self.config.get('gui.window_width', 1000))
        height = int(self.config.get('gui.window_height', 700))
        self.root.geometry(f"{width}x{height}")
        self._init_theme()
        
        self.scraper = ProxyScraper()
        self.manager = ProxyManager()
        self.manager.scraper = self.scraper
        
        self.status_var = tk.StringVar(value="Ready")
        self.header_stats_var = tk.StringVar(value="")
        self.setup_ui()
        
    def setup_ui(self):
        container = ttk.Frame(self.root)
        container.pack(fill='both', expand=True)

        header = ttk.Frame(container)
        header.pack(fill='x', padx=16, pady=(16, 8))
        title = ttk.Label(header, text="Proxy Scraper", font=('Segoe UI', 18, 'bold'))
        subtitle = ttk.Label(header, textvariable=self.header_stats_var, font=('Segoe UI', 10))
        title.pack(anchor='w')
        subtitle.pack(anchor='w')

        toolbar = ttk.Frame(container)
        toolbar.pack(fill='x', padx=16, pady=(0, 8))
        ttk.Button(toolbar, text="Scrape", command=self.scrape_proxies).pack(side='left', padx=(0, 6))
        ttk.Button(toolbar, text="Validate", command=self.validate_proxies).pack(side='left', padx=6)
        ttk.Button(toolbar, text="Load", command=self.load_proxies).pack(side='left', padx=6)
        ttk.Button(toolbar, text="Save", command=self.save_proxies).pack(side='left', padx=6)
        ttk.Button(toolbar, text="Export CSV", command=self.export_csv).pack(side='left', padx=6)
        ttk.Button(toolbar, text="Import CSV", command=self.import_csv).pack(side='left', padx=6)

        notebook = ttk.Notebook(container)
        notebook.pack(fill='both', expand=True, padx=16, pady=8)
        
        self.setup_scraping_tab(notebook)
        self.setup_validation_tab(notebook)
        self.setup_testing_tab(notebook)
        self.setup_stats_tab(notebook)
        self.setup_settings_tab(notebook)

        statusbar = ttk.Frame(container)
        statusbar.pack(fill='x')
        ttk.Separator(statusbar, orient='horizontal').pack(fill='x')
        ttk.Label(statusbar, textvariable=self.status_var, anchor='w').pack(fill='x', padx=16, pady=6)

        self._apply_text_theme()
        self.refresh_header_stats()
        
    def setup_scraping_tab(self, notebook):
        scraping_frame = ttk.Frame(notebook)
        notebook.add(scraping_frame, text="Scraping")
        
        ttk.Label(scraping_frame, text="Proxy Scraping", font=('Segoe UI', 14, 'bold')).pack(pady=10)
        
        sources_frame = ttk.LabelFrame(scraping_frame, text="Proxy Sources")
        sources_frame.pack(fill='x', padx=10, pady=5)
        
        self.source_vars = {}
        proxy_types = ['http', 'socks5', 'socks4', 'vpn']
        
        for proxy_type in proxy_types:
            var = tk.BooleanVar(value=True)
            self.source_vars[proxy_type] = var
            ttk.Checkbutton(sources_frame, text=f"{proxy_type.upper()}", variable=var).pack(side='left', padx=5)
        
        button_frame = ttk.Frame(scraping_frame)
        button_frame.pack(pady=10)
        
        ttk.Button(button_frame, text="Scrape Proxies", command=self.scrape_proxies).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Load Saved", command=self.load_proxies).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Save Proxies", command=self.save_proxies).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Export CSV", command=self.export_csv).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Import CSV", command=self.import_csv).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Clear Log", command=lambda: self.scraping_log.delete(1.0, tk.END)).pack(side='left', padx=5)
        
        self.scraping_progress = ttk.Progressbar(scraping_frame, mode='determinate')
        self.scraping_progress.pack(fill='x', padx=10, pady=5)
        
        self.scraping_status = ttk.Label(scraping_frame, text="Ready")
        self.scraping_status.pack(pady=5)
        
        self.scraping_log = scrolledtext.ScrolledText(scraping_frame, height=15, font=('Consolas', 10))
        self.scraping_log.pack(fill='both', expand=True, padx=10, pady=10)
        
        if not hasattr(self, 'text_widgets'):
            self.text_widgets = []
        self.text_widgets.append(self.scraping_log)
        
    def setup_validation_tab(self, notebook):
        validation_frame = ttk.Frame(notebook)
        notebook.add(validation_frame, text="Validation")
        
        ttk.Label(validation_frame, text="Proxy Validation", font=('Segoe UI', 14, 'bold')).pack(pady=10)
        
        validation_options_frame = ttk.LabelFrame(validation_frame, text="Validation Options")
        validation_options_frame.pack(fill='x', padx=10, pady=5)
        
        ttk.Label(validation_options_frame, text="Max Workers:").pack(side='left', padx=5)
        self.max_workers_var = tk.StringVar(value="30")
        ttk.Entry(validation_options_frame, textvariable=self.max_workers_var, width=10).pack(side='left', padx=5)
        
        ttk.Label(validation_options_frame, text="Max Proxies per Type:").pack(side='left', padx=5)
        self.max_proxies_var = tk.StringVar(value="1000")
        ttk.Entry(validation_options_frame, textvariable=self.max_proxies_var, width=10).pack(side='left', padx=5)
        
        button_frame = ttk.Frame(validation_frame)
        button_frame.pack(pady=10)
        
        ttk.Button(button_frame, text="Validate All", command=self.validate_proxies).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Clear Results", command=self.clear_validation).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Show Details", command=self.show_proxy_details).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Export Details", command=self.export_proxy_details).pack(side='left', padx=5)
        
        self.validation_progress = ttk.Progressbar(validation_frame, mode='determinate')
        self.validation_progress.pack(fill='x', padx=10, pady=5)
        
        self.validation_status = ttk.Label(validation_frame, text="Ready")
        self.validation_status.pack(pady=5)
        
        self.validation_log = scrolledtext.ScrolledText(validation_frame, height=15, font=('Consolas', 10))
        self.validation_log.pack(fill='both', expand=True, padx=10, pady=10)
        self.text_widgets.append(self.validation_log)
        
    def setup_testing_tab(self, notebook):
        testing_frame = ttk.Frame(notebook)
        notebook.add(testing_frame, text="Testing")
        
        ttk.Label(testing_frame, text="Proxy Testing", font=('Segoe UI', 14, 'bold')).pack(pady=10)
        
        test_frame = ttk.Frame(testing_frame)
        test_frame.pack(pady=10)
        
        ttk.Label(test_frame, text="URL:").pack(side='left')
        self.url_entry = ttk.Entry(test_frame, width=40)
        self.url_entry.pack(side='left', padx=5)
        self.url_entry.insert(0, "http://httpbin.org/ip")
        
        ttk.Button(test_frame, text="Test HTTP", command=lambda: self.test_proxy('http')).pack(side='left', padx=5)
        ttk.Button(test_frame, text="Test SOCKS5", command=lambda: self.test_proxy('socks5')).pack(side='left', padx=5)
        ttk.Button(test_frame, text="Test SOCKS4", command=lambda: self.test_proxy('socks4')).pack(side='left', padx=5)
        
        self.testing_log = scrolledtext.ScrolledText(testing_frame, height=20, font=('Consolas', 10))
        self.testing_log.pack(fill='both', expand=True, padx=10, pady=10)
        self.text_widgets.append(self.testing_log)
        
    def setup_stats_tab(self, notebook):
        stats_frame = ttk.Frame(notebook)
        notebook.add(stats_frame, text="Statistics")
        
        ttk.Label(stats_frame, text="Proxy Statistics", font=('Segoe UI', 14, 'bold')).pack(pady=10)
        
        ttk.Button(stats_frame, text="Refresh Stats", command=self.show_stats).pack(pady=10)
        
        self.stats_text = scrolledtext.ScrolledText(stats_frame, height=20, font=('Consolas', 10))
        self.stats_text.pack(fill='both', expand=True, padx=10, pady=10)
        self.text_widgets.append(self.stats_text)
        
    def setup_settings_tab(self, notebook):
        settings_frame = ttk.Frame(notebook)
        notebook.add(settings_frame, text="Settings")
        
        ttk.Label(settings_frame, text="Configuration", font=('Segoe UI', 14, 'bold')).pack(pady=10)
        
        settings_notebook = ttk.Notebook(settings_frame)
        settings_notebook.pack(fill='both', expand=True, padx=10, pady=10)
        
        self.setup_scraping_settings(settings_notebook)
        self.setup_validation_settings(settings_notebook)
        self.setup_sources_settings(settings_notebook)
        self.setup_appearance_settings(settings_notebook)
        
    def setup_scraping_settings(self, notebook):
        scraping_settings = ttk.Frame(notebook)
        notebook.add(scraping_settings, text="Scraping")
        
        ttk.Label(scraping_settings, text="Scraping Configuration", font=('Segoe UI', 12, 'bold')).pack(pady=10)
        
        settings_frame = ttk.Frame(scraping_settings)
        settings_frame.pack(pady=10)
        
        ttk.Label(settings_frame, text="Timeout:").grid(row=0, column=0, padx=5, pady=5, sticky='w')
        self.scraping_timeout_var = tk.StringVar(value=str(self.scraper.config.get('scraping.timeout', 10)))
        ttk.Entry(settings_frame, textvariable=self.scraping_timeout_var, width=10).grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(settings_frame, text="Delay between requests:").grid(row=1, column=0, padx=5, pady=5, sticky='w')
        self.scraping_delay_var = tk.StringVar(value=str(self.scraper.config.get('scraping.delay_between_requests', 0.1)))
        ttk.Entry(settings_frame, textvariable=self.scraping_delay_var, width=10).grid(row=1, column=1, padx=5, pady=5)
        
        ttk.Button(settings_frame, text="Save Scraping Settings", command=self.save_scraping_settings).grid(row=2, column=0, columnspan=2, pady=10)
        
    def setup_validation_settings(self, notebook):
        validation_settings = ttk.Frame(notebook)
        notebook.add(validation_settings, text="Validation")
        
        ttk.Label(validation_settings, text="Validation Configuration", font=('Segoe UI', 12, 'bold')).pack(pady=10)
        
        settings_frame = ttk.Frame(validation_settings)
        settings_frame.pack(pady=10)
        
        ttk.Label(settings_frame, text="Timeout:").grid(row=0, column=0, padx=5, pady=5, sticky='w')
        self.validation_timeout_var = tk.StringVar(value=str(self.scraper.config.get('validation.timeout', 10)))
        ttk.Entry(settings_frame, textvariable=self.validation_timeout_var, width=10).grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(settings_frame, text="Test URL:").grid(row=1, column=0, padx=5, pady=5, sticky='w')
        self.test_url_var = tk.StringVar(value=self.scraper.config.get('validation.test_url', 'http://httpbin.org/ip'))
        ttk.Entry(settings_frame, textvariable=self.test_url_var, width=40).grid(row=1, column=1, padx=5, pady=5)
        
        ttk.Button(settings_frame, text="Save Validation Settings", command=self.save_validation_settings).grid(row=2, column=0, columnspan=2, pady=10)
        
    def setup_sources_settings(self, notebook):
        sources_settings = ttk.Frame(notebook)
        notebook.add(sources_settings, text="Sources")
        
        ttk.Label(sources_settings, text="Proxy Sources", font=('Segoe UI', 12, 'bold')).pack(pady=10)
        
        self.sources_text = scrolledtext.ScrolledText(sources_settings, height=20)
        self.sources_text.pack(fill='both', expand=True, padx=10, pady=10)
        
        self.load_sources_to_text()
        
        ttk.Button(sources_settings, text="Save Sources", command=self.save_sources).pack(pady=10)
        
    def load_sources_to_text(self):
        sources = self.scraper.config.get_sources()
        self.sources_text.delete(1.0, tk.END)
        self.sources_text.insert(tk.END, json.dumps(sources, indent=2))
        
    def save_sources(self):
        try:
            sources_text = self.sources_text.get(1.0, tk.END)
            sources = json.loads(sources_text)
            self.scraper.config.update_sources('http', sources.get('http', []))
            self.scraper.config.update_sources('socks5', sources.get('socks5', []))
            self.scraper.config.update_sources('socks4', sources.get('socks4', []))
            self.scraper.config.update_sources('vpn', sources.get('vpn', []))
            self.scraper.proxy_sources = sources
            messagebox.showinfo("Success", "Sources saved successfully!")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save sources: {e}")
        
    def save_scraping_settings(self):
        try:
            timeout = int(self.scraping_timeout_var.get())
            delay = float(self.scraping_delay_var.get())
            
            self.scraper.config.set('scraping.timeout', timeout)
            self.scraper.config.set('scraping.delay_between_requests', delay)
            
            messagebox.showinfo("Success", "Scraping settings saved!")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save settings: {e}")
            
    def save_validation_settings(self):
        try:
            timeout = int(self.validation_timeout_var.get())
            test_url = self.test_url_var.get()
            
            self.scraper.config.set('validation.timeout', timeout)
            self.scraper.config.set('validation.test_url', test_url)
            
            messagebox.showinfo("Success", "Validation settings saved!")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save settings: {e}")

    def setup_appearance_settings(self, notebook):
        appearance = ttk.Frame(notebook)
        notebook.add(appearance, text="Appearance")

        controls = ttk.Frame(appearance)
        controls.pack(pady=10)

        ttk.Label(controls, text="Theme:").grid(row=0, column=0, padx=5, pady=5, sticky='w')
        self.theme_var = tk.StringVar(value=str(self.config.get('gui.theme', 'dark')))
        theme_combo = ttk.Combobox(controls, textvariable=self.theme_var, values=["dark", "light"], state='readonly', width=10)
        theme_combo.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(controls, text="Scaling:").grid(row=1, column=0, padx=5, pady=5, sticky='w')
        self.scaling_var = tk.StringVar(value=str(self.config.get('gui.scaling', 1.0)))
        scaling_combo = ttk.Combobox(controls, textvariable=self.scaling_var, values=["0.8", "1.0", "1.2", "1.4"], state='readonly', width=10)
        scaling_combo.grid(row=1, column=1, padx=5, pady=5)

        ttk.Button(controls, text="Apply", command=self.apply_appearance).grid(row=2, column=0, columnspan=2, pady=10)

    def apply_appearance(self):
        theme = self.theme_var.get()
        scaling = float(self.scaling_var.get())
        self.config.set('gui.theme', theme)
        self.config.set('gui.scaling', scaling)
        self._apply_theme(theme, scaling)
        self._apply_text_theme()
        
    def log_message(self, widget, message):
        widget.insert(tk.END, message + "\n")
        widget.see(tk.END)
        self.root.update()
        self.status_var.set(message)
        
    def update_progress(self, progress_bar, status_label, value, text):
        progress_bar['value'] = value
        status_label.config(text=text)
        self.root.update()
        self.status_var.set(text)
        
    def scrape_proxies(self):
        def scrape_thread():
            self.log_message(self.scraping_log, "Starting proxy scraping...")
            
            selected_types = [proxy_type for proxy_type, var in self.source_vars.items() if var.get()]
            
            if not selected_types:
                self.log_message(self.scraping_log, "No proxy types selected!")
                return
            
            total_sources = sum(len(self.scraper.proxy_sources.get(proxy_type, [])) for proxy_type in selected_types)
            current_source = 0
            
            try:
                for proxy_type in selected_types:
                    if proxy_type not in self.scraper.proxy_sources:
                        continue
                        
                    sources = self.scraper.proxy_sources[proxy_type]
                    self.log_message(self.scraping_log, f"Scraping {proxy_type.upper()} proxies...")
                    
                    for source in sources:
                        try:
                            self.update_progress(self.scraping_progress, self.scraping_status, 
                                              (current_source / total_sources) * 100, 
                                              f"Scraping {proxy_type} from {source}")
                            
                            response = requests.get(source, timeout=self.scraper.config.get('scraping.timeout', 10))
                            if response.status_code == 200:
                                self.scraper._parse_proxies(response.text, proxy_type)
                                self.log_message(self.scraping_log, f"  ✓ {source}: {len(self.scraper.proxies[proxy_type])} proxies")
                            else:
                                self.log_message(self.scraping_log, f"  ✗ {source}: HTTP {response.status_code}")
                                
                            time.sleep(self.scraper.config.get('scraping.delay_between_requests', 0.1))
                            current_source += 1
                            
                        except Exception as e:
                            self.log_message(self.scraping_log, f"  ✗ {source}: {e}")
                            current_source += 1
                
                if 'vpn' in selected_types:
                    self.log_message(self.scraping_log, "Scraping VPN providers...")
                    self.scraper._scrape_vpn_providers()
                
                total_proxies = sum(len(proxies) for proxies in self.scraper.proxies.values())
                self.log_message(self.scraping_log, f"Scraping completed! Total: {total_proxies} proxies")
                
                for proxy_type, proxies in self.scraper.proxies.items():
                    if proxies:
                        self.log_message(self.scraping_log, f"{proxy_type.upper()}: {len(proxies)} proxies")
                        if len(proxies) > 0:
                            self.log_message(self.scraping_log, f"  Sample proxies: {', '.join(proxies[:3])}")
                        
                self.update_progress(self.scraping_progress, self.scraping_status, 100, "Scraping completed!")
                self.refresh_header_stats()
                        
            except Exception as e:
                self.log_message(self.scraping_log, f"Error during scraping: {e}")
                self.update_progress(self.scraping_progress, self.scraping_status, 0, "Error occurred")
        
        threading.Thread(target=scrape_thread, daemon=True).start()
        
    def load_proxies(self):
        try:
            self.scraper.load_proxies()
            self.log_message(self.scraping_log, "Proxies loaded successfully!")
            self.show_stats()
            self.refresh_header_stats()
        except Exception as e:
            self.log_message(self.scraping_log, f"Error loading proxies: {e}")
            
    def save_proxies(self):
        try:
            self.scraper.save_proxies()
            self.log_message(self.scraping_log, "Proxies saved successfully!")
        except Exception as e:
            self.log_message(self.scraping_log, f"Error saving proxies: {e}")
            
    def export_csv(self):
        filename = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv")])
        if filename:
            try:
                from utils import export_proxies_to_csv
                export_proxies_to_csv(self.scraper.proxies, filename)
                self.log_message(self.scraping_log, f"Proxies exported to {filename}")
            except Exception as e:
                self.log_message(self.scraping_log, f"Error exporting: {e}")
                
    def import_csv(self):
        filename = filedialog.askopenfilename(filetypes=[("CSV files", "*.csv")])
        if filename:
            try:
                from utils import import_proxies_from_csv
                imported_proxies = import_proxies_from_csv(filename)
                self.scraper.proxies = imported_proxies
                self.log_message(self.scraping_log, f"Proxies imported from {filename}")
            except Exception as e:
                self.log_message(self.scraping_log, f"Error importing: {e}")
            
    def validate_proxies(self):
        def validate_thread():
            self.log_message(self.validation_log, "Starting proxy validation...")
            
            try:
                max_workers = int(self.max_workers_var.get())
                max_proxies = int(self.max_proxies_var.get())
                
                self.scraper.config.set('validation.max_workers', max_workers)
                self.scraper.config.set('validation.max_proxies_per_type', max_proxies)
                
                def progress_callback(progress, status):
                    self.update_progress(self.validation_progress, self.validation_status, progress, status)
                
                def log_callback(message):
                    self.log_message(self.validation_log, message)
                
                working_proxies = self.scraper.validate_proxies(max_workers=max_workers, progress_callback=progress_callback, log_callback=log_callback)
                
                total_working = sum(len(proxies) for proxies in working_proxies.values())
                self.log_message(self.validation_log, f"Validation completed! Found {total_working} working proxies")
                
                for proxy_type, proxies in working_proxies.items():
                    if proxies:
                        self.log_message(self.validation_log, f"{proxy_type.upper()}: {len(proxies)} working proxies")
                        for proxy in proxies[:5]:
                            info = self.scraper.get_proxy_details(proxy, proxy_type)
                            self.log_message(self.validation_log, f"  - {proxy} | Speed: {info.get('speed', 0)} req/s | Country: {info.get('country', 'Unknown')} | Anonymity: {info.get('anonymity', 'Unknown')} | SSL: {'Yes' if info.get('ssl', False) else 'No'}")
                        if len(proxies) > 5:
                            self.log_message(self.validation_log, f"  ... and {len(proxies)-5} more")
                            
                self.update_progress(self.validation_progress, self.validation_status, 100, "Validation completed!")
                
                self.log_message(self.validation_log, "\n=== Validation Summary ===")
                self.show_stats()
                self.refresh_header_stats()
                            
            except Exception as e:
                self.log_message(self.validation_log, f"Error during validation: {e}")
                self.update_progress(self.validation_progress, self.validation_status, 0, "Error occurred")
        
        threading.Thread(target=validate_thread, daemon=True).start()
        
    def clear_validation(self):
        self.validation_log.delete(1.0, tk.END)
        
    def test_proxy(self, proxy_type):
        def test_thread():
            self.log_message(self.testing_log, f"Testing {proxy_type.upper()} proxy...")
            
            try:
                if self.manager.setup_session_with_proxy(proxy_type):
                    url = self.url_entry.get()
                    response = self.manager.make_request(url)
                    
                    if response:
                        self.log_message(self.testing_log, f"✓ {proxy_type.upper()} proxy working!")
                        self.log_message(self.testing_log, f"Status: {response.status_code}")
                        self.log_message(self.testing_log, f"Response: {response.text[:200]}...")
                    else:
                        self.log_message(self.testing_log, f"✗ {proxy_type.upper()} proxy failed")
                else:
                    self.log_message(self.testing_log, f"No {proxy_type.upper()} proxies available")
                    
            except Exception as e:
                self.log_message(self.testing_log, f"Error testing {proxy_type} proxy: {e}")
        
        threading.Thread(target=test_thread, daemon=True).start()
        
    def show_stats(self):
        try:
            stats = self.scraper.get_stats()
            
            self.stats_text.delete(1.0, tk.END)
            self.stats_text.insert(tk.END, "=== Proxy Statistics ===\n\n")
            
            for proxy_type, data in stats.items():
                if data['total'] > 0:
                    self.stats_text.insert(tk.END, f"{proxy_type.upper()}:\n")
                    self.stats_text.insert(tk.END, f"  Total: {data['total']}\n")
                    self.stats_text.insert(tk.END, f"  Working: {data['working']}\n")
                    self.stats_text.insert(tk.END, f"  Success Rate: {data['success_rate']}%\n")
                    self.stats_text.insert(tk.END, f"  Avg Speed: {data['avg_speed']} req/s\n")
                    self.stats_text.insert(tk.END, f"  Countries: {data['countries']}\n")
                    if data['country_list']:
                        self.stats_text.insert(tk.END, f"  Country List: {', '.join(data['country_list'][:10])}\n")
                    
                    if data['working'] > 0:
                        self.stats_text.insert(tk.END, f"  Sample working proxies:\n")
                        for proxy in self.scraper.working_proxies[proxy_type][:3]:
                            info = self.scraper.get_proxy_details(proxy, proxy_type)
                            self.stats_text.insert(tk.END, f"    {proxy} | Speed: {info.get('speed', 0)} req/s | Country: {info.get('country', 'Unknown')}\n")
                    
                    self.stats_text.insert(tk.END, "\n")
                    
        except Exception as e:
            self.stats_text.delete(1.0, tk.END)
            self.stats_text.insert(tk.END, f"Error loading statistics: {e}")
            
    def refresh_header_stats(self):
        total = sum(len(v) for v in self.scraper.proxies.values())
        working = sum(len(v) for v in self.scraper.working_proxies.values())
        self.header_stats_var.set(f"Total: {total}  •  Working: {working}")

    def _init_theme(self):
        theme = str(self.config.get('gui.theme', 'dark'))
        if theme not in ('dark', 'light'):
            theme = 'dark'
        scaling = float(self.config.get('gui.scaling', 1.0))
        self._apply_theme(theme, scaling)
        self._apply_text_theme()

    def _apply_theme(self, theme, scaling):
        if _HAS_SVTTK:
            try:
                if theme not in ("dark", "light"):
                    theme = "dark"
                sv_ttk.set_theme(theme)
                try:
                    sv_ttk.set_scaling(scaling)
                except Exception:
                    pass
            except Exception:
                style = ttk.Style()
                style.theme_use('clam')
        else:
            style = ttk.Style()
            style.theme_use('clam')

    def _apply_text_theme(self):
        theme = str(self.config.get('gui.theme', 'dark'))
        if theme not in ('dark', 'light'):
            theme = 'dark'
        is_dark = theme == 'dark'
        bg = '#1e1e1e' if is_dark else '#ffffff'
        fg = '#e5e5e5' if is_dark else '#1a1a1a'
        ib = fg
        sb = '#264f78' if is_dark else '#cce8ff'
        for w in getattr(self, 'text_widgets', []):
            try:
                w.configure(bg=bg, fg=fg, insertbackground=ib, selectbackground=sb)
            except Exception:
                pass

    def show_proxy_details(self):
        try:
            details_window = tk.Toplevel(self.root)
            details_window.title("Proxy Details")
            details_window.geometry("800x600")
            
            notebook = ttk.Notebook(details_window)
            notebook.pack(fill='both', expand=True, padx=10, pady=10)
            
            for proxy_type in ['http', 'socks5', 'socks4', 'vpn']:
                if self.scraper.working_proxies[proxy_type]:
                    frame = ttk.Frame(notebook)
                    notebook.add(frame, text=proxy_type.upper())
                    
                    tree = ttk.Treeview(frame, columns=('proxy', 'speed', 'country', 'city', 'anonymity', 'ssl', 'response_time'), show='headings')
                    
                    tree.heading('proxy', text='Proxy')
                    tree.heading('speed', text='Speed (req/s)')
                    tree.heading('country', text='Country')
                    tree.heading('city', text='City')
                    tree.heading('anonymity', text='Anonymity')
                    tree.heading('ssl', text='SSL')
                    tree.heading('response_time', text='Response (ms)')
                    
                    tree.column('proxy', width=150)
                    tree.column('speed', width=80)
                    tree.column('country', width=100)
                    tree.column('city', width=100)
                    tree.column('anonymity', width=80)
                    tree.column('ssl', width=50)
                    tree.column('response_time', width=100)
                    
                    scrollbar = ttk.Scrollbar(frame, orient='vertical', command=tree.yview)
                    tree.configure(yscrollcommand=scrollbar.set)
                    
                    tree.pack(side='left', fill='both', expand=True)
                    scrollbar.pack(side='right', fill='y')
                    
                    for proxy in self.scraper.working_proxies[proxy_type]:
                        info = self.scraper.get_proxy_details(proxy, proxy_type)
                        tree.insert('', 'end', values=(
                            proxy,
                            info.get('speed', 0),
                            info.get('country', 'Unknown'),
                            info.get('city', 'Unknown'),
                            info.get('anonymity', 'Unknown'),
                            'Yes' if info.get('ssl', False) else 'No',
                            int(info.get('response_time', 0) * 1000)
                        ))
                        
        except Exception as e:
            messagebox.showerror("Error", f"Failed to show proxy details: {e}")
            
    def export_proxy_details(self):
        filename = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv")])
        if filename:
            try:
                import csv
                with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
                    writer = csv.writer(csvfile)
                    writer.writerow(['Type', 'Proxy', 'Speed (req/s)', 'Country', 'City', 'ISP', 'Anonymity', 'SSL', 'Response Time (ms)', 'Origin IP'])
                    
                    for proxy_type in ['http', 'socks5', 'socks4', 'vpn']:
                        for proxy in self.scraper.working_proxies[proxy_type]:
                            info = self.scraper.get_proxy_details(proxy, proxy_type)
                            writer.writerow([
                                proxy_type.upper(),
                                proxy,
                                info.get('speed', 0),
                                info.get('country', 'Unknown'),
                                info.get('city', 'Unknown'),
                                info.get('isp', 'Unknown'),
                                info.get('anonymity', 'Unknown'),
                                'Yes' if info.get('ssl', False) else 'No',
                                int(info.get('response_time', 0) * 1000),
                                info.get('origin_ip', 'Unknown')
                            ])
                
                self.log_message(self.validation_log, f"Proxy details exported to {filename}")
                messagebox.showinfo("Success", f"Proxy details exported to {filename}")
            except Exception as e:
                self.log_message(self.validation_log, f"Error exporting details: {e}")
                messagebox.showerror("Error", f"Failed to export details: {e}")

def main():
    root = tk.Tk()
    app = ProxyScraperGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main() 