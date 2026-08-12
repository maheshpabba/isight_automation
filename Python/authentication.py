import intersight
import re
import sys
import logging
import urllib3
from urllib3.util.timeout import Timeout


def get_api_client(api_key_id, api_secret_file = None, private_key_string = None, proxy = None, endpoint="https://intersight.com", timeout=10, verify_ssl=True):
    if api_secret_file is None and private_key_string is None:
        print("Either api_secret_file or private_key_string is required to create api client")
        sys.exit(1)
    if api_secret_file is not None and private_key_string is not None:
        print("Please provide only one among api_secret_file or private_key_string")
        sys.exit(1)

    if api_secret_file is not None: 
        with open(api_secret_file, 'r') as f:
            api_key = f.read()
    else:
        api_key = private_key_string

    if re.search('BEGIN RSA PRIVATE KEY', api_key):
        # API Key v2 format
        signing_algorithm = intersight.signing.ALGORITHM_RSASSA_PKCS1v15
        
    elif re.search('BEGIN EC PRIVATE KEY', api_key):
        # API Key v3 format
        signing_algorithm = intersight.signing.ALGORITHM_ECDSA_MODE_DETERMINISTIC_RFC6979
    
    configuration = intersight.Configuration(
        host=endpoint,
        signing_info=intersight.signing.HttpSigningConfiguration(
            key_id=api_key_id,
            private_key_string = api_key,
            signing_scheme=intersight.signing.SCHEME_HS2019,
            signing_algorithm=signing_algorithm,
            hash_algorithm=intersight.signing.HASH_SHA256,
            signed_headers=[
                intersight.signing.HEADER_REQUEST_TARGET,
                intersight.signing.HEADER_HOST,
                intersight.signing.HEADER_DATE,
                intersight.signing.HEADER_DIGEST,
            ]
        )
    )
    configuration.verify_ssl = verify_ssl

    # Set connection timeouts - this is crucial for proxy fallback
    if hasattr(configuration, 'connection_pool_maxsize'):
        configuration.connection_pool_maxsize = 10
    
    # Set comprehensive timeout configuration
    if timeout:
        # Set timeout at configuration level
        configuration.timeout = timeout
        
        # Set socket timeout for connection attempts
        configuration.socket_timeout = timeout
        
        # Configure urllib3 timeout
        if hasattr(configuration, 'urllib3_timeout'):
            configuration.urllib3_timeout = Timeout(connect=timeout, read=timeout)
        
        # Set socket options for faster connection handling
        if hasattr(configuration, 'socket_options'):
            import socket
            configuration.socket_options = [
                (socket.SOL_SOCKET, socket.SO_REUSEADDR, 1),
                (socket.SOL_TCP, socket.TCP_NODELAY, 1),
                (socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1),
            ]
        
        # Disable urllib3 warnings for timeouts
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    
    # setting proxy
    if proxy is not None and proxy != "":
        configuration.proxy = proxy
        logging.info(f"Using proxy: {proxy}")
    
    return intersight.ApiClient(configuration)

class iAuthentication:
    def __init__(self, api_key: str, api_secret: str = None, private_key_string: str = None, proxy: str = None, endpoint: str = "https://intersight.com", timeout: int = 10, verify_ssl: bool = True):
        self.client = get_api_client(api_key, api_secret, private_key_string=private_key_string, proxy=proxy, endpoint=endpoint, timeout=timeout, verify_ssl=verify_ssl)

    