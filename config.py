import json
import os

class Config:
    def __init__(self, config_file='config.json'):
        self.config_file = config_file
        self.default_config = {
            'scraping': {
                'timeout': 10,
                'max_workers': 50,
                'retry_attempts': 3,
                'delay_between_requests': 0.1
            },
            'validation': {
                'timeout': 10,
                'max_workers': 30,
                'test_url': 'http://httpbin.org/ip',
                'max_proxies_per_type': 1000
            },
            'sources': {
                'http': [
                    'https://free-proxy-list.net/',
                    'https://www.proxy-list.download/api/v1/get?type=http',
                    'https://api.proxyscrape.com/v2/?request=get&protocol=http&timeout=10000&country=all&ssl=all&anonymity=all',
                    'https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt',
                    'https://raw.githubusercontent.com/clarketm/proxy-list/master/proxy-list-raw.txt',
                    'https://raw.githubusercontent.com/hookzof/socks5_list/master/proxy.txt',
                    'https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/http.txt'
                ],
                'socks5': [
                    'https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/socks5.txt',
                    'https://raw.githubusercontent.com/hookzof/socks5_list/master/proxy.txt',
                    'https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/socks5.txt',
                    'https://api.proxyscrape.com/v2/?request=get&protocol=socks5&timeout=10000&country=all&ssl=all&anonymity=all'
                ],
                'socks4': [
                    'https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/socks4.txt',
                    'https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/socks4.txt'
                ],
                'vpn': [
                    'https://raw.githubusercontent.com/vpn-oss/vpn-ip-addresses/master/vpn-ip-addresses.txt',
                    'https://raw.githubusercontent.com/X4BNet/lists_vpn/main/ipv4.txt'
                ]
            },
            'files': {
                'proxies_file': 'proxies.json',
                'csv_export_file': 'proxies.csv',
                'log_file': 'proxy_scraper.log'
            },
            'gui': {
                'window_width': 1000,
                'window_height': 700,
                'theme': 'dark',
                'scaling': 1.0,
                'auto_save': True,
                'auto_validate': False
            }
        }
        self.config = self.load_config()
    
    def load_config(self):
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                    return self.merge_configs(self.default_config, config)
            except:
                return self.default_config
        else:
            self.save_config(self.default_config)
            return self.default_config
    
    def save_config(self, config=None):
        if config is None:
            config = self.config
        
        with open(self.config_file, 'w') as f:
            json.dump(config, f, indent=2)
    
    def merge_configs(self, default, user):
        merged = default.copy()
        for key, value in user.items():
            if key in merged and isinstance(merged[key], dict) and isinstance(value, dict):
                merged[key] = self.merge_configs(merged[key], value)
            else:
                merged[key] = value
        return merged
    
    def get(self, key, default=None):
        keys = key.split('.')
        value = self.config
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value
    
    def set(self, key, value):
        keys = key.split('.')
        config = self.config
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        config[keys[-1]] = value
        self.save_config()
    
    def update_sources(self, proxy_type, sources):
        self.config['sources'][proxy_type] = sources
        self.save_config()
    
    def get_sources(self, proxy_type=None):
        if proxy_type:
            return self.config['sources'].get(proxy_type, [])
        return self.config['sources']
    
    def get_scraping_config(self):
        return self.config['scraping']
    
    def get_validation_config(self):
        return self.config['validation']
    
    def get_gui_config(self):
        return self.config['gui'] 