import requests
import json
import os
from pathlib import Path
from cryptography.fernet import Fernet

def load_key(KEY_FILE):
    return open(KEY_FILE, 'rb').read()

class LLMClient:
    def __init__(self):
        CONFIG_FILE = Path.home() / '.chopper_ai' / 'config.json'
        KEY_FILE = Path.home() / '.chopper_ai' / 'key.key'
        key = load_key(KEY_FILE)
        fernet = Fernet(key)
        with open(CONFIG_FILE, 'r') as f:
            config = json.load(f)
        LLM_API_KEY = fernet.decrypt(config['LLM_API_KEY'].encode()).decode()
        self.headers = {
            "Authorization": f"Bearer {LLM_API_KEY}",
            "Content-Type": "application/json"
        }

    def query(self, user_input):
        payload = {
            "model": "deepseek/deepseek-r1:free",
            "messages": [
                {
                    "role": "user",
                    "content": user_input
                }
            ]
        }
        CONFIG_FILE = Path.home() / '.chopper_ai' / 'config.json'
        KEY_FILE = Path.home() / '.chopper_ai' / 'key.key'
        key = load_key(KEY_FILE)
        fernet = Fernet(key)
        with open(CONFIG_FILE, 'r') as f:
            config = json.load(f)
        LLM_API_URL = fernet.decrypt(config['LLM_API_URL'].encode()).decode()
        if not LLM_API_URL:
            raise ValueError("LLM_API_URL is not set! Please check your environment variables or configuration.")

        try:
            response = requests.post(LLM_API_URL, headers=self.headers, json=payload, timeout=30)
            
            if response.status_code == 429:
                print("\n⚠️ API rate limited. Using local commands...")
                return self._get_local_response(user_input)
            
            if response.status_code != 200:
                error_msg = f"API Error: {response.status_code}"
                return {"choices": [{"message": {"content": error_msg}}]}
            
            resp_json = response.json()
            
            # Ensure proper format
            if isinstance(resp_json, dict) and 'choices' in resp_json:
                return resp_json
            
            # Convert other formats to expected structure
            content = ""
            if isinstance(resp_json, dict):
                if 'content' in resp_json:
                    content = resp_json['content']
                elif 'text' in resp_json:
                    content = resp_json['text']
                else:
                    content = json.dumps(resp_json)
            else:
                content = str(resp_json)
            
            return {"choices": [{"message": {"content": content}}]}
            
        except Exception as e:
            print(f"\n⚠️ API request failed: {e}")
            return self._get_local_response(user_input)
    
    def _get_local_response(self, user_input):
        # Extract only the user's actual query (after the prompt)
        lines = user_input.split('\n')
        actual_query = lines[-1].lower().strip() if lines else user_input.lower()
        
        print(f"Debug - Actual query: '{actual_query}'")
        
        # Check for list commands first (more specific)
        if ('list' in actual_query and 'files' in actual_query) or ('show' in actual_query and 'files' in actual_query) or actual_query.strip() == 'ls':
            response = {
                "TYPE": "CODE",
                "CODE": [
                    {"List files": "ls"},
                    {"List with details": "ls -la"}
                ]
            }
        # Check for create directory (must have both create AND directory)
        elif ('create' in actual_query and 'directory' in actual_query) or ('make' in actual_query and 'directory' in actual_query) or 'mkdir' in actual_query:
            response = {
                "TYPE": "CODE",
                "CODE": [
                    {"Create directory": "mkdir new_directory"},
                    {"Create with parents": "mkdir -p path/to/directory"}
                ]
            }
        elif 'install' in actual_query:
            response = {
                "TYPE": "CODE",
                "CODE": [
                    {"Install package": "sudo apt install package_name"},
                    {"Update packages": "sudo apt update"}
                ]
            }
        else:
            response = {
                "TYPE": "CONCEPT",
                "INFO": f"No match found for: '{actual_query}'. Try: 'list files', 'create directory', 'install package'"
            }
        
        return {"choices": [{"message": {"content": json.dumps(response)}}]}
