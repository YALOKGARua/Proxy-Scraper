import requests
import json
import csv
import time
from proxy_scraper import ProxyScraper, ProxyManager

def export_proxies_to_csv(proxies, filename='proxies.csv'):
    with open(filename, 'w', newline='') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(['Type', 'Proxy'])
        
        for proxy_type, proxy_list in proxies.items():
            for proxy in proxy_list:
                writer.writerow([proxy_type, proxy])
    
    print(f"Proxies exported to {filename}")

def import_proxies_from_csv(filename='proxies.csv'):
    proxies = {
        'http': [],
        'socks5': [],
        'socks4': [],
        'vpn': []
    }
    
    try:
        with open(filename, 'r') as csvfile:
            reader = csv.DictReader(csvfile)
            for row in reader:
                proxy_type = row['Type'].lower()
                proxy = row['Proxy']
                if proxy_type in proxies:
                    proxies[proxy_type].append(proxy)
        
        print(f"Imported proxies from {filename}")
        return proxies
    except FileNotFoundError:
        print(f"File {filename} not found")
        return proxies

def check_proxy_speed(proxy, proxy_type='http', test_url='http://httpbin.org/ip'):
    start_time = time.time()
    
    try:
        scraper = ProxyScraper()
        proxy_dict = scraper.get_proxy_dict(proxy, proxy_type)
        
        response = requests.get(test_url, proxies=proxy_dict, timeout=10)
        
        if response.status_code == 200:
            speed = time.time() - start_time
            return True, speed
    except:
        pass
    
    return False, 0

def get_proxy_info(proxy, proxy_type='http'):
    try:
        scraper = ProxyScraper()
        proxy_dict = scraper.get_proxy_dict(proxy, proxy_type)
        
        response = requests.get('http://httpbin.org/headers', proxies=proxy_dict, timeout=10)
        
        if response.status_code == 200:
            headers = response.json()
            return {
                'working': True,
                'headers': headers.get('headers', {}),
                'origin': response.json().get('origin', 'Unknown')
            }
    except:
        pass
    
    return {'working': False}

def rotate_proxies(proxies, proxy_type=None):
    if proxy_type:
        if proxies[proxy_type]:
            return proxies[proxy_type][0]
    else:
        all_proxies = []
        for proxy_list in proxies.values():
            all_proxies.extend(proxy_list)
        if all_proxies:
            return all_proxies[0]
    return None

def filter_proxies_by_country(proxies, country_code):
    filtered = {
        'http': [],
        'socks5': [],
        'socks4': [],
        'vpn': []
    }
    
    for proxy_type, proxy_list in proxies.items():
        for proxy in proxy_list:
            try:
                scraper = ProxyScraper()
                proxy_dict = scraper.get_proxy_dict(proxy, proxy_type)
                
                response = requests.get('http://ip-api.com/json/' + proxy.split(':')[0], timeout=5)
                if response.status_code == 200:
                    data = response.json()
                    if data.get('countryCode') == country_code.upper():
                        filtered[proxy_type].append(proxy)
            except:
                continue
    
    return filtered

def merge_proxy_lists(list1, list2):
    merged = {
        'http': list(set(list1.get('http', []) + list2.get('http', []))),
        'socks5': list(set(list1.get('socks5', []) + list2.get('socks5', []))),
        'socks4': list(set(list1.get('socks4', []) + list2.get('socks4', []))),
        'vpn': list(set(list1.get('vpn', []) + list2.get('vpn', [])))
    }
    return merged

def clean_proxy_list(proxies):
    cleaned = {
        'http': [],
        'socks5': [],
        'socks4': [],
        'vpn': []
    }
    
    for proxy_type, proxy_list in proxies.items():
        for proxy in proxy_list:
            if ':' in proxy and len(proxy.split(':')) == 2:
                ip, port = proxy.split(':')
                try:
                    port_num = int(port)
                    if 1 <= port_num <= 65535:
                        cleaned[proxy_type].append(proxy)
                except:
                    continue
    
    return cleaned 