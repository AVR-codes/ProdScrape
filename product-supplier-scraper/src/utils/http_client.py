"""
HTTP client utility with rate limiting, retries, and proper error handling.
"""
import time
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log
)
from typing import Optional, Dict, Any, Union
from .config import config
from .logger import get_logger


class HTTPClient:
    """
    HTTP client with rate limiting, retries, and proper error handling.

    Note: This client does not automatically check robots.txt. 
    Please ensure compliance with robots.txt before scraping any website.
    Consider using robotparser module for robots.txt compliance.
    """

    def __init__(self):
        """Initialize HTTP client with configuration."""
        self.logger = get_logger(__name__)
        self.session = requests.Session()
        self.last_request_time = 0
        self._setup_session()

    def _setup_session(self) -> None:
        """Configure the requests session with headers and adapters."""
        # Set default headers
        user_agent = config.get_setting('user_agent',
                                        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')

        self.session.headers.update({
            'User-Agent': user_agent,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })

        # Configure retry strategy for the session
        retry_strategy = Retry(
            total=config.get_setting('max_retries', 3),
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            respect_retry_after_header=True
        )

        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)

        # SSL verification setting
        self.session.verify = config.get_setting('verify_ssl', True)

        # Redirect settings
        if not config.get_setting('follow_redirects', True):
            self.session.max_redirects = 0

    def _apply_rate_limit(self) -> None:
        """Apply rate limiting between requests."""
        rate_limit = config.get_setting('default_rate_limit', 2)

        if self.last_request_time > 0:
            time_since_last = time.time() - self.last_request_time
            if time_since_last < rate_limit:
                sleep_time = rate_limit - time_since_last
                self.logger.debug(
                    f"Rate limiting: sleeping for {sleep_time:.2f} seconds")
                time.sleep(sleep_time)

        self.last_request_time = time.time()

    @retry(
        retry=retry_if_exception_type((
            requests.exceptions.ConnectionError,
            requests.exceptions.Timeout,
            requests.exceptions.RequestException
        )),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        before_sleep=before_sleep_log(get_logger(__name__), 'WARNING'),
        reraise=True
    )
    def _make_request(self, method: str, url: str, **kwargs) -> Optional[requests.Response]:
        """
        Make HTTP request with retry logic.

        Args:
            method: HTTP method (GET, POST, etc.)
            url: Request URL
            **kwargs: Additional request parameters

        Returns:
            requests.Response: Response object or None on failure
        """
        try:
            # Apply rate limiting
            self._apply_rate_limit()

            # Set timeout if not provided
            if 'timeout' not in kwargs:
                kwargs['timeout'] = config.get_setting('request_timeout', 30)

            # Log the request
            self.logger.info(f"Making {method} request to: {url}")
            if kwargs.get('params'):
                self.logger.debug(f"Request params: {kwargs['params']}")

            # Make the request
            response = self.session.request(method, url, **kwargs)

            # Log response
            self.logger.info(f"Response: {response.status_code} for {url}")
            self.logger.debug(f"Response headers: {dict(response.headers)}")

            # Raise for HTTP errors (4xx, 5xx)
            response.raise_for_status()

            return response

        except requests.exceptions.Timeout as e:
            self.logger.error(f"Timeout error for {url}: {e}")
            return None

        except requests.exceptions.ConnectionError as e:
            self.logger.error(f"Connection error for {url}: {e}")
            return None

        except requests.exceptions.HTTPError as e:
            self.logger.error(f"HTTP error for {url}: {e}")
            return None

        except requests.exceptions.RequestException as e:
            self.logger.error(f"Request error for {url}: {e}")
            return None

        except Exception as e:
            self.logger.error(f"Unexpected error for {url}: {e}")
            return None

    def get(self, url: str, params: Optional[Dict[str, Any]] = None,
            headers: Optional[Dict[str, str]] = None, **kwargs) -> Optional[requests.Response]:
        """
        Make a GET request.

        Args:
            url: Request URL
            params: URL parameters
            headers: Additional headers
            **kwargs: Additional request parameters

        Returns:
            requests.Response: Response object or None on failure
        """
        request_kwargs = kwargs.copy()
        if params:
            request_kwargs['params'] = params
        if headers:
            request_kwargs['headers'] = headers

        return self._make_request('GET', url, **request_kwargs)

    def post(self, url: str, data: Optional[Union[Dict[str, Any], str]] = None,
             json: Optional[Dict[str, Any]] = None,
             headers: Optional[Dict[str, str]] = None, **kwargs) -> Optional[requests.Response]:
        """
        Make a POST request.

        Args:
            url: Request URL
            data: Form data or raw data
            json: JSON data
            headers: Additional headers
            **kwargs: Additional request parameters

        Returns:
            requests.Response: Response object or None on failure
        """
        request_kwargs = kwargs.copy()
        if data:
            request_kwargs['data'] = data
        if json:
            request_kwargs['json'] = json
        if headers:
            request_kwargs['headers'] = headers

        return self._make_request('POST', url, **request_kwargs)

    def set_custom_headers(self, headers: Dict[str, str]) -> None:
        """
        Set custom headers for all requests.

        Args:
            headers: Dictionary of headers to set
        """
        self.session.headers.update(headers)
        self.logger.info(f"Updated session headers: {headers}")

    def set_rate_limit(self, seconds: float) -> None:
        """
        Set custom rate limit for this client instance.

        Args:
            seconds: Seconds to wait between requests
        """
        # This would require storing rate limit per instance
        # For now, log that custom rate limits should use config
        self.logger.info(f"Rate limit setting noted: {seconds}s. "
                         "Consider updating default_rate_limit in config for persistence.")

    def close(self) -> None:
        """Close the HTTP session."""
        self.session.close()
        self.logger.info("HTTP session closed")

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()


# Global HTTP client instance for convenience
http_client = HTTPClient()


def get(url: str, params: Optional[Dict[str, Any]] = None, **kwargs) -> Optional[requests.Response]:
    """
    Convenience function for GET requests using the global client.

    Args:
        url: Request URL
        params: URL parameters
        **kwargs: Additional request parameters

    Returns:
        requests.Response: Response object or None on failure
    """
    return http_client.get(url, params, **kwargs)


def post(url: str, data: Optional[Union[Dict[str, Any], str]] = None, **kwargs) -> Optional[requests.Response]:
    """
    Convenience function for POST requests using the global client.

    Args:
        url: Request URL
        data: Form data or raw data
        **kwargs: Additional request parameters

    Returns:
        requests.Response: Response object or None on failure
    """
    return http_client.post(url, data, **kwargs)
