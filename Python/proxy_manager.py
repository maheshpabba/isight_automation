"""
Centralized proxy management for Intersight classes.
"""

import os
import json
import logging
import requests
from datetime import datetime


class ProxyManager:
    """Proxy management that reads configuration from config.json."""

    def __init__(self):
        self._config_file = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "config.json"
        )
    
    def _get_verify_ssl(self):
        """Read validate_certs from config.json."""
        try:
            with open(self._config_file, 'r') as f:
                return json.load(f).get('validate_certs', True)
        except Exception:
            return True

    def test_connectivity(self, endpoint="https://intersight.com", timeout=5):
        """Test direct connectivity to endpoint without proxy using SDK-like conditions."""
        try:
            # Test both root URL and API endpoint for more accurate detection
            logging.info(f"Testing direct connectivity to {endpoint}...")
            
            # Test API endpoint directly (more representative of actual usage)
            api_test_url = f"{endpoint.rstrip('/')}/api/v1/organization/Organizations"
            logging.info(f"Testing direct connectivity to API endpoint: {api_test_url}")
            
            # Use the same timeout as the SDK would use for API calls
            api_response = requests.get(
                api_test_url,
                timeout=timeout,  # Use same timeout as API calls
                allow_redirects=True,
                verify=self._get_verify_ssl(),
                headers={
                    'Accept': 'application/json',
                    'User-Agent': 'intersight-python/1.0'  # Similar to SDK user agent
                }
            )
            
            # For API endpoint, we expect 401 (unauthorized) or 403 (forbidden) as valid responses
            # since we're not providing authentication, but this proves connectivity works
            if api_response.status_code in [200, 401, 403]:
                logging.info(f"Direct connectivity to API endpoint successful - status: {api_response.status_code}")
                return True
            else:
                logging.info(f"Direct connectivity to API endpoint failed - status: {api_response.status_code}")
                return False
                
        except Exception as e:
            logging.info(f"Direct connectivity to {endpoint} failed: {e}")
            return False
    
    def test_proxy_connectivity(self, proxy_url, endpoint="https://intersight.com", timeout=5):
        """Test connectivity to endpoint through proxy using SDK-like conditions."""
        try:
            logging.info(f"Testing proxy connectivity to {endpoint} via {proxy_url}...")
            proxies = {
                'http': proxy_url,
                'https': proxy_url
            }
            
            # Test API endpoint directly (more representative of actual usage)
            api_test_url = f"{endpoint.rstrip('/')}/api/v1/organization/Organizations"
            logging.info(f"Testing proxy connectivity to API endpoint: {api_test_url}")
            
            api_response = requests.get(
                api_test_url,
                timeout=timeout,  # Use same timeout as API calls
                proxies=proxies,
                allow_redirects=True,
                verify=self._get_verify_ssl(),
                headers={
                    'Accept': 'application/json',
                    'User-Agent': 'intersight-python/1.0'  # Similar to SDK user agent
                }
            )
            
            # For API endpoint, we expect 401 (unauthorized) or 403 (forbidden) as valid responses
            if api_response.status_code in [200, 401, 403]:
                logging.info(f"Proxy connectivity to API endpoint via {proxy_url} successful - status: {api_response.status_code}")
                return True
            else:
                logging.info(f"Proxy connectivity to API endpoint via {proxy_url} failed - status: {api_response.status_code}")
                return False
                
        except Exception as e:
            logging.info(f"Proxy connectivity to {endpoint} via {proxy_url} failed: {e}")
            return False
    
    def _ensure_proxy_environment_variables(self):
        """Ensure proxy environment variables are set from config.json if missing."""
        try:
            has_env_proxy = (
                os.environ.get('HTTP_PROXY') or os.environ.get('http_proxy') or
                os.environ.get('HTTPS_PROXY') or os.environ.get('https_proxy')
            )

            if has_env_proxy:
                logging.debug("Proxy environment variables already present")
                return

            if not os.path.exists(self._config_file):
                return

            with open(self._config_file, 'r') as f:
                config = json.load(f)

            proxy_settings = config.get('proxy', {})
            if not proxy_settings:
                logging.debug("No proxy settings found in config.json")
                return
            
            # Simple validation to exclude obvious placeholders
            placeholder_patterns = [
                'example.com', 'example.org', 'abc.com', 'test.com',
                'your-proxy', 'proxy-server', 'localhost', '127.0.0.1',
                'placeholder', 'changeme', 'proxy.example'
            ]
            
            def is_valid_proxy(proxy_url):
                if not proxy_url or not proxy_url.startswith(('http://', 'https://')):
                    return False
                proxy_lower = proxy_url.lower()
                return not any(pattern in proxy_lower for pattern in placeholder_patterns)
            
            # Recreate environment variables from asbuilt.json
            vars_created = []
            
            http_proxy = proxy_settings.get('http_proxy', '').strip()
            if http_proxy and is_valid_proxy(http_proxy):
                os.environ['HTTP_PROXY'] = http_proxy
                os.environ['http_proxy'] = http_proxy
                vars_created.append('HTTP_PROXY')
                logging.info(f"Set HTTP_PROXY from config.json: {http_proxy}")
            
            https_proxy = proxy_settings.get('https_proxy', '').strip()
            if https_proxy and is_valid_proxy(https_proxy):
                os.environ['HTTPS_PROXY'] = https_proxy
                os.environ['https_proxy'] = https_proxy
                vars_created.append('HTTPS_PROXY')
                logging.info(f"Set HTTPS_PROXY from config.json: {https_proxy}")
            
            no_proxy = proxy_settings.get('no_proxy', '').strip()
            if no_proxy:
                os.environ['NO_PROXY'] = no_proxy
                os.environ['no_proxy'] = no_proxy
                vars_created.append('NO_PROXY')
                logging.info(f"Set NO_PROXY from config.json: {no_proxy}")
            
            if vars_created:
                logging.info(f"Set proxy environment variables from config.json: {', '.join(vars_created)}")
            else:
                logging.debug("No valid proxy settings found in config.json")

        except Exception as e:
            logging.warning(f"Error setting proxy environment variables from config.json: {e}")

    def _get_windows_system_proxy(self):
        """Get Windows system proxy settings (Windows-specific)."""
        try:
            import platform
            if platform.system().lower() != 'windows':
                return None
            
            import subprocess
            
            # Get Windows proxy settings using netsh
            result = subprocess.run(
                ['netsh', 'winhttp', 'show', 'proxy'],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode == 0:
                output = result.stdout
                
                # Parse proxy server from output
                for line in output.split('\n'):
                    line = line.strip()
                    if line.startswith('Proxy Server(s)'):
                        # Extract proxy URL
                        proxy_part = line.split(':', 1)[1].strip()
                        if proxy_part and proxy_part != '(none)':
                            # Clean up the proxy URL
                            proxy_url = proxy_part.strip()
                            if not proxy_url.startswith(('http://', 'https://')):
                                proxy_url = f"http://{proxy_url}"
                            logging.info(f"Found Windows system proxy: {proxy_url}")
                            return proxy_url
            
            return None
            
        except Exception as e:
            logging.debug(f"Error getting Windows system proxy: {e}")
            return None

    def get_available_proxy_settings(self):
        """Get available proxy settings from environment variables, Windows system settings, and asbuilt.json."""
        # First, ensure proxy environment variables are set from asbuilt.json if missing
        self._ensure_proxy_environment_variables()
        
        proxy_urls = []
        
        try:
            # Check environment variables first (highest priority)
            https_proxy = os.environ.get('HTTPS_PROXY') or os.environ.get('https_proxy')
            http_proxy = os.environ.get('HTTP_PROXY') or os.environ.get('http_proxy')
            
            if https_proxy and https_proxy.startswith(('http://', 'https://')):
                proxy_urls.append(('environment HTTPS_PROXY', https_proxy))
            
            if http_proxy and http_proxy.startswith(('http://', 'https://')) and http_proxy != https_proxy:
                proxy_urls.append(('environment HTTP_PROXY', http_proxy))
            
            # Check Windows system proxy settings (Windows-specific)
            windows_proxy = self._get_windows_system_proxy()
            if windows_proxy and windows_proxy not in [url for _, url in proxy_urls]:
                proxy_urls.append(('Windows system proxy', windows_proxy))
            
            # Check config.json as fallback
            if os.path.exists(self._config_file):
                with open(self._config_file, 'r') as f:
                    config = json.load(f)

                proxy_settings = config.get('proxy', {})
                if proxy_settings:
                    cfg_https_proxy = proxy_settings.get('https_proxy', '').strip()
                    cfg_http_proxy = proxy_settings.get('http_proxy', '').strip()

                    placeholder_patterns = [
                        'example.com', 'example.org', 'abc.com', 'test.com',
                        'your-proxy', 'proxy-server', 'localhost', '127.0.0.1',
                        'placeholder', 'changeme', 'proxy.example'
                    ]

                    def is_valid_proxy(proxy_url):
                        if not proxy_url or not proxy_url.startswith(('http://', 'https://')):
                            return False
                        return not any(p in proxy_url.lower() for p in placeholder_patterns)

                    existing_urls = [url for _, url in proxy_urls]

                    if cfg_https_proxy and is_valid_proxy(cfg_https_proxy) and cfg_https_proxy not in existing_urls:
                        proxy_urls.append(('config.json HTTPS_PROXY', cfg_https_proxy))

                    if cfg_http_proxy and is_valid_proxy(cfg_http_proxy) and cfg_http_proxy not in existing_urls:
                        proxy_urls.append(('config.json HTTP_PROXY', cfg_http_proxy))
            
        except Exception as e:
            logging.warning(f"Error reading proxy configuration: {e}")
        
        return proxy_urls
    
    def get_proxy_config(self, endpoint="https://intersight.com"):
        """
        Get proxy configuration using intelligent fallback:
        1. On Windows with system proxy, try system proxy first
        2. Otherwise try direct connection first
        3. If direct fails, try available proxy settings
        4. Return the working configuration
        """
        try:
            import platform
            
            # Check if we're on Windows and have system proxy
            is_windows = platform.system().lower() == 'windows'
            windows_proxy = self._get_windows_system_proxy() if is_windows else None
            
            if is_windows and windows_proxy:
                # On Windows with system proxy, try proxy first since direct connections often fail
                logging.info("Step 1: Windows system proxy detected, testing proxy connectivity first...")
                if self.test_proxy_connectivity(windows_proxy, endpoint, timeout=5):
                    logging.info(f"Windows system proxy connection successful - using proxy: {windows_proxy}")
                    return windows_proxy
                else:
                    logging.info("Windows system proxy failed, trying direct connection...")
            else:
                # Step 1: Test direct connectivity first (preferred on non-Windows)
                logging.info("Step 1: Testing direct connectivity (no proxy)...")
                if self.test_connectivity(endpoint, timeout=5):
                    logging.info("Direct connection successful - using no proxy")
                    return None
            
            # Step 2: If we got here, either direct failed or Windows proxy failed
            # Try all available proxy settings
            logging.info("Step 2: Testing all available proxy configurations...")
            available_proxies = self.get_available_proxy_settings()
            
            if not available_proxies:
                # Try direct connection as last resort
                logging.info("Step 3: No proxy settings found, trying direct connection...")
                if self.test_connectivity(endpoint, timeout=10):
                    logging.info("Direct connection successful - using no proxy")
                    return None
                else:
                    logging.warning("Direct connection failed and no proxy settings available")
                    return None
            
            # Step 3: Test each available proxy
            logging.info(f"Step 3: Testing {len(available_proxies)} available proxy configurations...")
            for source, proxy_url in available_proxies:
                logging.info(f"Testing proxy from {source}: {proxy_url}")
                if self.test_proxy_connectivity(proxy_url, endpoint, timeout=8):
                    logging.info(f"Proxy connection successful - using proxy from {source}: {proxy_url}")
                    return proxy_url
            
            # Step 4: All proxy tests failed, try direct as absolute last resort
            logging.info("Step 4: All proxy tests failed, trying direct connection as last resort...")
            if self.test_connectivity(endpoint, timeout=10):
                logging.warning("Direct connection succeeded after proxy failures - using direct connection")
                return None
            
            # Everything failed
            logging.error("All connection methods failed (direct and all available proxies)")
            return None
            
        except Exception as e:
            logging.warning(f"Error during smart proxy detection: {e}")
            logging.info("Falling back to direct connection")
            return None
    
    # Backward compatibility methods for gather_details.py
    def _load_proxy_state(self):
        """Load proxy state - simplified for backward compatibility"""
        # Since we now use environment variables, we don't need state files
        # Return empty dict to indicate no stored preference
        return {}
    
    def save_proxy_preference(self, use_proxy, proxy_settings):
        """Save proxy preference - simplified for backward compatibility"""
        # In the new architecture, proxy settings are handled via environment variables
        # This method is kept for compatibility but doesn't need to do anything
        logging.info(f"Proxy preference call detected: use_proxy={use_proxy}")
        logging.info("Note: Proxy configuration now managed via environment variables set through /secrets endpoint")
        pass

    def get_credentials(self):
        """Get Intersight credentials from config.json."""
        if not os.path.exists(self._config_file):
            raise FileNotFoundError(
                f"config.json not found at {self._config_file}. "
                "Please fill in your Intersight API credentials."
            )

        with open(self._config_file, "r") as f:
            config = json.load(f)

        api_key = config.get("api_key_id", "").strip()
        secret_key_file = config.get("api_private_key", "").strip()

        if not api_key or api_key == "YOUR_API_KEY_ID_HERE":
            raise ValueError("api_key_id not set in config.json")
        if not secret_key_file:
            raise ValueError("api_private_key not set in config.json")
        # Resolve path relative to config.json location if not absolute
        if not os.path.isabs(secret_key_file):
            secret_key_file = os.path.join(os.path.dirname(self._config_file), secret_key_file)

        if not os.path.exists(secret_key_file):
            raise FileNotFoundError(f"Secret key file not found at {secret_key_file}")

        return api_key, secret_key_file


def get_intersight_client(endpoint="https://intersight.com"):
    """
    Get Intersight API client with intelligent proxy detection.
    Reads credentials and proxy settings from Python/config.json.
    """
    from .authentication import get_api_client
    import os

    proxy_manager = ProxyManager()
    
    # Get credentials
    api_key, secret_key_file = proxy_manager.get_credentials()
    
    # Get proxy configuration using smart detection
    logging.info("=== Starting intelligent proxy detection ===")
    proxy_url = proxy_manager.get_proxy_config(endpoint)
    
    if proxy_url:
        logging.info(f"Creating Intersight client with proxy: {proxy_url}")
        # Set proxy as environment variables for maximum compatibility
        os.environ['HTTP_PROXY'] = proxy_url
        os.environ['HTTPS_PROXY'] = proxy_url
        os.environ['http_proxy'] = proxy_url
        os.environ['https_proxy'] = proxy_url
        logging.info("Set proxy in environment variables for SDK compatibility")
    else:
        logging.info("Creating Intersight client with direct connection")
        # Ensure no proxy environment variables interfere
        for var in ['HTTP_PROXY', 'HTTPS_PROXY', 'http_proxy', 'https_proxy']:
            if var in os.environ:
                del os.environ[var]
    
    validate_certs = proxy_manager._get_verify_ssl()
    return get_api_client(
        api_key_id=api_key,
        api_secret_file=secret_key_file,
        proxy=proxy_url,
        endpoint=endpoint,
        timeout=30,
        verify_ssl=validate_certs
    )
