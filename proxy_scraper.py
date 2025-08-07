import requests
import time
import random
import threading
from concurrent.futures import ThreadPoolExecutor
from bs4 import BeautifulSoup
import json
import csv
from urllib.parse import urlparse
import socket
import socks
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from config import Config

class ProxyScraper:
    def __init__(self):
        self.config = Config()
        self.proxies = {
            'http': [],
            'socks5': [],
            'socks4': [],
            'vpn': []
        }
        self.working_proxies = {
            'http': [],
            'socks5': [],
            'socks4': [],
            'vpn': []
        }
        self.proxy_info = {
            'http': {},
            'socks5': {},
            'socks4': {},
            'vpn': {}
        }
        
        self.proxy_sources = self.config.get_sources()
        
    def scrape_proxies(self):
        print("Starting proxy scraping...")
        scraping_config = self.config.get_scraping_config()
        
        for proxy_type, sources in self.proxy_sources.items():
            print(f"Scraping {proxy_type.upper()} proxies...")
            for source in sources:
                try:
                    response = requests.get(source, timeout=scraping_config['timeout'])
                    if response.status_code == 200:
                        self._parse_proxies(response.text, proxy_type)
                    time.sleep(scraping_config['delay_between_requests'])
                except Exception as e:
                    print(f"Error scraping {source}: {e}")
        
        self._scrape_vpn_providers()
        
        total_proxies = sum(len(proxies) for proxies in self.proxies.values())
        print(f"Scraped {total_proxies} total proxies")
        return self.proxies
    
    def _parse_proxies(self, text, proxy_type):
        proxies = text.strip().split('\n')
        for proxy in proxies:
            if ':' in proxy and len(proxy.split(':')) == 2:
                clean_proxy = proxy.strip()
                if clean_proxy not in self.proxies[proxy_type]:
                    self.proxies[proxy_type].append(clean_proxy)
    
    def _scrape_vpn_providers(self):
        print("Scraping VPN providers...")
        scraping_config = self.config.get_scraping_config()
        vpn_providers = self.proxy_sources.get('vpn', [])
        
        for source in vpn_providers:
            try:
                response = requests.get(source, timeout=scraping_config['timeout'])
                if response.status_code == 200:
                    vpn_ips = response.text.strip().split('\n')
                    for ip in vpn_ips:
                        if self._is_valid_ip(ip.strip()):
                            self.proxies['vpn'].append(ip.strip())
                time.sleep(scraping_config['delay_between_requests'])
            except Exception as e:
                print(f"Error scraping VPN {source}: {e}")
    
    def _is_valid_ip(self, ip):
        try:
            parts = ip.split('.')
            return len(parts) == 4 and all(0 <= int(part) <= 255 for part in parts)
        except:
            return False
    
    def get_proxy_info(self, proxy, proxy_type='http'):
        info = {
            'working': False,
            'speed': 0,
            'country': 'Unknown',
            'city': 'Unknown',
            'isp': 'Unknown',
            'anonymity': 'Unknown',
            'ssl': False,
            'response_time': 0,
            'headers': {},
            'origin_ip': 'Unknown'
        }
        
        try:
            proxy_dict = self.get_proxy_dict(proxy, proxy_type)
            validation_config = self.config.get_validation_config()
            
            start_time = time.time()
            
            response = requests.get(
                validation_config['test_url'],
                proxies=proxy_dict,
                timeout=validation_config['timeout']
            )
            
            response_time = time.time() - start_time
            
            if response.status_code == 200:
                info['working'] = True
                info['response_time'] = round(response_time, 3)
                info['speed'] = round(1 / response_time, 2) if response_time > 0 else 0
                
                try:
                    ip_info = response.json()
                    info['origin_ip'] = ip_info.get('origin', 'Unknown')
                except:
                    pass
                
                try:
                    headers_response = requests.get(
                        'http://httpbin.org/headers',
                        proxies=proxy_dict,
                        timeout=validation_config['timeout']
                    )
                    if headers_response.status_code == 200:
                        headers_data = headers_response.json()
                        info['headers'] = headers_data.get('headers', {})
                        
                        if 'Via' in info['headers']:
                            info['anonymity'] = 'Transparent'
                        elif 'X-Forwarded-For' in info['headers']:
                            info['anonymity'] = 'Anonymous'
                        else:
                            info['anonymity'] = 'Elite'
                except:
                    pass
                
                try:
                    ip_parts = proxy.split(':')[0]
                    geo_response = requests.get(f'http://ip-api.com/json/{ip_parts}', timeout=5)
                    if geo_response.status_code == 200:
                        geo_data = geo_response.json()
                        if geo_data.get('status') == 'success':
                            info['country'] = geo_data.get('country', 'Unknown')
                            info['city'] = geo_data.get('city', 'Unknown')
                            info['isp'] = geo_data.get('isp', 'Unknown')
                except:
                    pass
                
                try:
                    ssl_response = requests.get(
                        'https://httpbin.org/ip',
                        proxies=proxy_dict,
                        timeout=validation_config['timeout']
                    )
                    if ssl_response.status_code == 200:
                        info['ssl'] = True
                except:
                    pass
                
        except Exception as e:
            info['error'] = str(e)
        
        return info
    
    def check_http_proxy(self, proxy):
        info = self.get_proxy_info(proxy, 'http')
        if info['working']:
            self.proxy_info['http'][proxy] = info
            return True, proxy
        return False, proxy
    
    def check_socks5_proxy(self, proxy):
        info = self.get_proxy_info(proxy, 'socks5')
        if info['working']:
            self.proxy_info['socks5'][proxy] = info
            return True, proxy
        return False, proxy
    
    def check_socks4_proxy(self, proxy):
        info = self.get_proxy_info(proxy, 'socks4')
        if info['working']:
            self.proxy_info['socks4'][proxy] = info
            return True, proxy
        return False, proxy
    
    def check_vpn_ip(self, ip):
        try:
            response = requests.get(
                f'http://{ip}:80',
                timeout=5
            )
            if response.status_code == 200:
                info = {
                    'working': True,
                    'speed': 0,
                    'country': 'Unknown',
                    'city': 'Unknown',
                    'isp': 'Unknown',
                    'anonymity': 'VPN',
                    'ssl': False,
                    'response_time': 0,
                    'headers': {},
                    'origin_ip': ip
                }
                self.proxy_info['vpn'][ip] = info
                return True, ip
        except:
            pass
        return False, ip
    
    def validate_proxies(self, max_workers=None, progress_callback=None, log_callback=None):
        print("Validating proxies by type...")
        validation_config = self.config.get_validation_config()
        
        if max_workers is None:
            max_workers = validation_config['max_workers']
        
        total_proxies = 0
        for proxy_type in self.proxies.keys():
            if self.proxies[proxy_type]:
                total_proxies += min(len(self.proxies[proxy_type]), validation_config['max_proxies_per_type'])
        
        validated_count = 0
        
        for proxy_type in self.proxies.keys():
            if not self.proxies[proxy_type]:
                continue
                
            print(f"Validating {proxy_type.upper()} proxies...")
            if log_callback:
                log_callback(f"Validating {proxy_type.upper()} proxies...")
            self.working_proxies[proxy_type] = []
            
            if proxy_type == 'http':
                check_func = self.check_http_proxy
            elif proxy_type == 'socks5':
                check_func = self.check_socks5_proxy
            elif proxy_type == 'socks4':
                check_func = self.check_socks4_proxy
            elif proxy_type == 'vpn':
                check_func = self.check_vpn_ip
            else:
                continue
            
            proxies_to_check = self.proxies[proxy_type][:validation_config['max_proxies_per_type']]
            
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                futures = [executor.submit(check_func, proxy) for proxy in proxies_to_check]
                
                for future in futures:
                    is_working, proxy = future.result()
                    validated_count += 1
                    
                    if is_working:
                        self.working_proxies[proxy_type].append(proxy)
                        info = self.proxy_info[proxy_type].get(proxy, {})
                        message = f"Working {proxy_type} proxy: {proxy} - Speed: {info.get('speed', 0)} req/s, Country: {info.get('country', 'Unknown')}"
                        print(message)
                        if log_callback:
                            log_callback(message)
                    
                    if progress_callback:
                        progress = (validated_count / total_proxies) * 100
                        progress_callback(progress, f"Validated {validated_count}/{total_proxies} proxies")
            
            message = f"Found {len(self.working_proxies[proxy_type])} working {proxy_type} proxies"
            print(message)
            if log_callback:
                log_callback(message)
        
        return self.working_proxies
    
    def save_proxies(self, filename=None):
        if filename is None:
            filename = self.config.get('files.proxies_file', 'proxies.json')
        
        with open(filename, 'w') as f:
            json.dump({
                'all_proxies': self.proxies,
                'working_proxies': self.working_proxies,
                'proxy_info': self.proxy_info
            }, f, indent=2)
        print(f"Proxies saved to {filename}")
    
    def load_proxies(self, filename=None):
        if filename is None:
            filename = self.config.get('files.proxies_file', 'proxies.json')
        
        try:
            with open(filename, 'r') as f:
                data = json.load(f)
                self.proxies = data.get('all_proxies', self.proxies)
                self.working_proxies = data.get('working_proxies', self.working_proxies)
                self.proxy_info = data.get('proxy_info', self.proxy_info)
            
            total_working = sum(len(proxies) for proxies in self.working_proxies.values())
            print(f"Loaded {total_working} working proxies")
        except FileNotFoundError:
            print("No saved proxies found")
    
    def get_random_proxy(self, proxy_type=None):
        if proxy_type:
            if self.working_proxies[proxy_type]:
                return random.choice(self.working_proxies[proxy_type])
        else:
            all_working = []
            for proxies in self.working_proxies.values():
                all_working.extend(proxies)
            if all_working:
                return random.choice(all_working)
        return None
    
    def get_proxy_dict(self, proxy, proxy_type='http'):
        if proxy_type == 'socks5':
            return {
                'http': f'socks5://{proxy}',
                'https': f'socks5://{proxy}'
            }
        elif proxy_type == 'socks4':
            return {
                'http': f'socks4://{proxy}',
                'https': f'socks4://{proxy}'
            }
        else:
            return {
                'http': f'http://{proxy}',
                'https': f'http://{proxy}'
            }
    
    def get_stats(self):
        stats = {}
        for proxy_type in self.proxies.keys():
            total = len(self.proxies[proxy_type])
            working = len(self.working_proxies[proxy_type])
            success_rate = (working / total * 100) if total > 0 else 0
            
            avg_speed = 0
            countries = set()
            if working > 0:
                speeds = [info.get('speed', 0) for info in self.proxy_info[proxy_type].values()]
                avg_speed = sum(speeds) / len(speeds) if speeds else 0
                countries = set(info.get('country', 'Unknown') for info in self.proxy_info[proxy_type].values())
            
            stats[proxy_type] = {
                'total': total,
                'working': working,
                'success_rate': round(success_rate, 1),
                'avg_speed': round(avg_speed, 2),
                'countries': len(countries),
                'country_list': list(countries)
            }
        return stats
    
    def get_proxy_details(self, proxy, proxy_type):
        return self.proxy_info[proxy_type].get(proxy, {})

class ProxyManager:
    def __init__(self):
        self.scraper = ProxyScraper()
        self.current_proxy = None
        self.current_proxy_type = None
        self.session = requests.Session()
        self.retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504]
        )
        self.adapter = HTTPAdapter(max_retries=self.retry_strategy)
        self.session.mount("http://", self.adapter)
        self.session.mount("https://", self.adapter)
    
    def setup_session_with_proxy(self, proxy_type=None, proxy=None):
        if proxy is None:
            if proxy_type:
                proxy = self.scraper.get_random_proxy(proxy_type)
            else:
                proxy = self.scraper.get_random_proxy()
        
        if proxy:
            self.current_proxy = proxy
            self.current_proxy_type = proxy_type or 'http'
            proxy_dict = self.scraper.get_proxy_dict(proxy, self.current_proxy_type)
            self.session.proxies.update(proxy_dict)
            print(f"Using {self.current_proxy_type} proxy: {proxy}")
            return True
        return False
    
    def make_request(self, url, method='GET', **kwargs):
        if not self.current_proxy:
            self.setup_session_with_proxy()
        
        try:
            response = self.session.request(method, url, **kwargs)
            return response
        except Exception as e:
            print(f"Request failed with {self.current_proxy_type} proxy {self.current_proxy}: {e}")
            self.setup_session_with_proxy()
            try:
                response = self.session.request(method, url, **kwargs)
                return response
            except Exception as e2:
                print(f"Request failed with new proxy: {e2}")
                return None

def main():
    scraper = ProxyScraper()
    
    print("1. Scrape all proxy types")
    print("2. Load saved proxies")
    print("3. Validate all proxies")
    print("4. Show statistics")
    print("5. Test different proxy types")
    
    choice = input("Choose option (1-5): ")
    
    if choice == '1':
        scraper.scrape_proxies()
        scraper.validate_proxies()
        scraper.save_proxies()
    
    elif choice == '2':
        scraper.load_proxies()
    
    elif choice == '3':
        scraper.load_proxies()
        scraper.validate_proxies()
        scraper.save_proxies()
    
    elif choice == '4':
        scraper.load_proxies()
        stats = scraper.get_stats()
        print("Proxy Statistics:")
        for proxy_type, data in stats.items():
            print(f"{proxy_type.upper()}: {data['working']}/{data['total']} ({data['success_rate']}%) - Avg Speed: {data['avg_speed']} req/s - Countries: {data['countries']}")
    
    elif choice == '5':
        scraper.load_proxies()
        manager = ProxyManager()
        manager.scraper = scraper
        
        proxy_types = ['http', 'socks5', 'socks4']
        for proxy_type in proxy_types:
            if manager.scraper.working_proxies[proxy_type]:
                print(f"Testing {proxy_type} proxy...")
                if manager.setup_session_with_proxy(proxy_type):
                    response = manager.make_request('http://httpbin.org/ip')
                    if response:
                        print(f"✓ {proxy_type} proxy working: {response.json()}")
                    else:
                        print(f"✗ {proxy_type} proxy failed")
                else:
                    print(f"No {proxy_type} proxies available")

if __name__ == "__main__":
    main() 