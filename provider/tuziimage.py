from typing import Any
import requests
import json

try:
    from dify_plugin import ToolProvider
    from dify_plugin.errors.tool import ToolProviderCredentialValidationError
except ImportError:
    from dify_plugin.toolset.provider import ToolProvider
    from dify_plugin.errors.tool import ToolProviderCredentialValidationError


class TuziImageProvider(ToolProvider):
    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        try:
            # Check if api_key is provided in credentials
            if "api_key" not in credentials or not credentials.get("api_key"):
                raise ToolProviderCredentialValidationError("Tuzi API key is required.")
            
            # Get credentials
            api_key = credentials.get("api_key")
            base_url = credentials.get("base_url", "https://api.tu-zi.com/v1")
            model_name = credentials.get("model_name", "gemini-2.5-flash-image")
            
            # Try to authenticate with Tuzi API using a simple test request
            try:
                # Test API connectivity with a minimal request
                headers = {
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json"
                }
                
                # Simple test message
                data = {
                    "model": model_name,
                    "messages": [
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": "test"}
                            ]
                        }
                    ],
                    "stream": False
                }
                
                url = f"{base_url}/chat/completions"
                response = requests.post(url, headers=headers, json=data, timeout=10)
                
                # Check if the request was successful or if it's an authentication error
                if response.status_code == 401:
                    raise ToolProviderCredentialValidationError("Invalid Tuzi API key: Authentication failed")
                elif response.status_code == 403:
                    raise ToolProviderCredentialValidationError("Invalid Tuzi API key: Access forbidden")
                elif response.status_code >= 500:
                    raise ToolProviderCredentialValidationError("Tuzi API server error: Please try again later")
                elif response.status_code not in [200, 400]:  # 400 might be expected for test request
                    raise ToolProviderCredentialValidationError(f"Tuzi API error: HTTP {response.status_code}")
                
                # If we get here, the API key is likely valid
                
            except requests.exceptions.RequestException as e:
                if "timeout" in str(e).lower():
                    raise ToolProviderCredentialValidationError("Connection timeout: Unable to connect to Tuzi API")
                else:
                    raise ToolProviderCredentialValidationError(f"Failed to connect to Tuzi API: {str(e)}")
                    
        except ToolProviderCredentialValidationError:
            # Re-raise our custom errors as-is
            raise
        except Exception as e:
            raise ToolProviderCredentialValidationError(f"Credential validation error: {str(e)}")