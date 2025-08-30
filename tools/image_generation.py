from collections.abc import Generator
import base64
import re
import requests
import time
import json
from typing import Any
from datetime import datetime

try:
    from dify_plugin import Tool
    from dify_plugin.entities.tool import ToolInvokeMessage
except ImportError:
    from dify_plugin.toolset import Tool
    from dify_plugin.entities.tool import ToolInvokeMessage


class ImageGenerationTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        """
        Generate images using Tuzi Gemini API
        """
        # Get parameters
        prompt = tool_parameters.get("prompt", "")
        input_images = tool_parameters.get("input_images", [])
        max_retries = int(tool_parameters.get("max_retries", 3))
        timeout = int(tool_parameters.get("timeout", 120))
        
        # Validate parameters
        if not prompt:
            yield self.create_text_message("Text prompt is required for image generation.")
            return
        
        try:
            # Get credentials
            api_key = self.runtime.credentials.get("api_key")
            base_url = self.runtime.credentials.get("base_url", "https://api.tu-zi.com/v1")
            model_name = self.runtime.credentials.get("model_name", "gemini-2.5-flash-image")
            
            if not api_key:
                yield self.create_text_message("Tuzi API key is required.")
                return
            
            yield self.create_text_message("Starting image generation...")
            
            # Prepare message content
            content_list = [{"type": "text", "text": prompt}]
            
            # Process input images if provided
            if input_images:
                yield self.create_text_message(f"Processing {len(input_images)} input images...")
                for i, image_file in enumerate(input_images):
                    try:
                        # Read and encode image
                        image_data = base64.b64encode(image_file.read()).decode("utf-8")
                        content_list.append({
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/png;base64,{image_data}"
                            }
                        })
                        yield self.create_text_message(f"Image {i+1} processed successfully.")
                    except Exception as e:
                        yield self.create_text_message(f"Error processing image {i+1}: {str(e)}")
                        continue
            
            # Build API request
            messages = [
                {
                    "role": "user",
                    "content": content_list
                }
            ]
            
            # Call API with retry mechanism
            for message in self._call_api_with_retry(
                api_key=api_key,
                base_url=base_url,
                model_name=model_name,
                messages=messages,
                max_retries=max_retries,
                timeout=timeout
            ):
                if isinstance(message, dict):
                    # This is the final result
                    yield from self._process_response(message)
                else:
                    # This is a status message
                    yield message
            
        except Exception as e:
            yield self.create_text_message(f"Error during image generation: {str(e)}")
            return
    
    def _call_api_with_retry(self, api_key: str, base_url: str, model_name: str, 
                           messages: list, max_retries: int, timeout: int) -> Generator[ToolInvokeMessage, None, None]:
        """Call API with retry mechanism"""
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": model_name,
            "messages": messages,
            "stream": True  # Use streaming for complete data
        }
        
        url = f"{base_url}/chat/completions"
        
        for attempt in range(max_retries):
            try:
                yield self.create_text_message(f"Attempt {attempt + 1}/{max_retries}: Calling Tuzi API...")
                
                response = requests.post(
                    url, 
                    headers=headers, 
                    json=data, 
                    timeout=timeout, 
                    stream=True
                )
                response.raise_for_status()
                
                # Process streaming response
                full_content = ""
                all_chunks = []
                
                for line in response.iter_lines():
                    if line:
                        line_str = line.decode('utf-8')
                        if line_str.startswith('data: '):
                            data_str = line_str[6:]
                            if data_str != '[DONE]':
                                try:
                                    chunk = json.loads(data_str)
                                    all_chunks.append(chunk)
                                    if 'choices' in chunk and len(chunk['choices']) > 0:
                                        delta = chunk['choices'][0].get('delta', {})
                                        if 'content' in delta:
                                            full_content += delta['content']
                                except json.JSONDecodeError:
                                    continue
                
                yield self.create_text_message("API call successful! Processing response...")
                
                # Return processed response
                yield {
                    "choices": [{
                        "message": {
                            "role": "assistant",
                            "content": full_content
                        }
                    }],
                    "stream_chunks": all_chunks
                }
                return
                
            except requests.exceptions.Timeout:
                if attempt < max_retries - 1:
                    yield self.create_text_message(f"Request timeout. Retrying in 2 seconds...")
                    time.sleep(2)
                    continue
                else:
                    yield self.create_text_message("Request timed out after all retries.")
                    return
                    
            except requests.exceptions.HTTPError as e:
                if e.response.status_code == 429:  # Rate limit
                    if attempt < max_retries - 1:
                        yield self.create_text_message(f"Rate limit exceeded. Retrying in 5 seconds...")
                        time.sleep(5)
                        continue
                    else:
                        yield self.create_text_message("Rate limit exceeded after all retries.")
                        return
                else:
                    yield self.create_text_message(f"HTTP error: {e}")
                    return
                    
            except Exception as e:
                if self._is_quota_exceeded_error(str(e)):
                    if attempt < max_retries - 1:
                        yield self.create_text_message(f"Quota exceeded. Retrying in 3 seconds...")
                        time.sleep(3)
                        continue
                    else:
                        yield self.create_text_message("Quota exceeded after all retries.")
                        return
                else:
                    yield self.create_text_message(f"API call failed: {str(e)}")
                    return
        
        yield self.create_text_message("All retry attempts failed.")
        return
    
    def _is_quota_exceeded_error(self, error_message: str) -> bool:
        """Check if error is related to quota limits"""
        quota_keywords = [
            "exceeded your current quota",
            "quota exceeded",
            "billing details",
            "plan and billing"
        ]
        error_str = error_message.lower()
        return any(keyword in error_str for keyword in quota_keywords)
    
    def _process_response(self, response_data: dict) -> Generator[ToolInvokeMessage, None, None]:
        """Process API response and extract images and text"""
        try:
            content = response_data['choices'][0]['message'].get('content', '')
            
            if not content:
                yield self.create_text_message("No content received from API.")
                return
            
            yield self.create_text_message("Processing response content...")
            
            # Extract base64 images
            base64_pattern = r'data:image/[^;]+;base64,([A-Za-z0-9+/=]+)'
            base64_matches = list(re.finditer(base64_pattern, content))
            
            # Extract URL images
            url_pattern = r'https?://[^\s<>"]+\.(png|jpg|jpeg|gif)'
            url_matches = list(re.finditer(url_pattern, content, re.IGNORECASE))
            
            # Process found images
            image_count = 0
            processed_content = content
            
            # Process base64 images
            for match in base64_matches:
                full_match = match.group(0)
                base64_data = match.group(1)
                
                try:
                    # Validate base64 data
                    image_data = base64.b64decode(base64_data)
                    image_count += 1
                    
                    # Create image message
                    yield self.create_blob_message(
                        blob=image_data,
                        meta={
                            "mime_type": "image/png",
                            "filename": f"generated_image_{image_count}.png"
                        }
                    )
                    
                    # Replace in text content
                    processed_content = processed_content.replace(
                        full_match, 
                        f"[Generated Image {image_count}]"
                    )
                    
                except Exception as e:
                    yield self.create_text_message(f"Error processing base64 image: {str(e)}")
                    continue
            
            # Process URL images
            for match in url_matches:
                url = match.group(0)
                
                try:
                    response = requests.get(url, timeout=30)
                    response.raise_for_status()
                    
                    image_count += 1
                    
                    # Create image message
                    yield self.create_blob_message(
                        blob=response.content,
                        meta={
                            "mime_type": response.headers.get("content-type", "image/png"),
                            "filename": f"downloaded_image_{image_count}.png"
                        }
                    )
                    
                    # Replace in text content
                    processed_content = processed_content.replace(
                        url, 
                        f"[Downloaded Image {image_count}]"
                    )
                    
                except Exception as e:
                    yield self.create_text_message(f"Error downloading image from URL: {str(e)}")
                    continue
            
            # Return text content
            if processed_content.strip():
                yield self.create_text_message(processed_content.strip())
            
            # Summary
            if image_count > 0:
                yield self.create_text_message(f"✅ Successfully processed {image_count} image(s)!")
            else:
                yield self.create_text_message("✅ Image generation completed!")
                
            # Return structured data
            yield self.create_json_message({
                "prompt": processed_content,
                "images_generated": image_count,
                "timestamp": datetime.now().isoformat(),
                "status": "success"
            })
            
        except Exception as e:
            yield self.create_text_message(f"Error processing response: {str(e)}")
            return