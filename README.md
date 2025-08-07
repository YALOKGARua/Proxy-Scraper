# Proxy Scraper

HTTP, SOCKS5, SOCKS4, VPN proxy scraper with GUI interface.

## Files

- `main.py` - GUI interface
- `proxy_scraper.py` - Core scraper functionality  
- `config.py` - Configuration management
- `utils.py` - Utility functions
- `requirements.txt` - Dependencies

## Usage

```bash
pip install -r requirements.txt
python main.py
```

## Features

- Scrapes HTTP, SOCKS5, SOCKS4, VPN proxies
- Validates proxies with concurrent testing
- GUI interface with tabs for scraping, validation, testing, statistics
- Configurable settings via config.json
- Export/import functionality 