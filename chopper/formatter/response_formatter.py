import json

class ResponseFormatter:
    def __init__(self):
        self.command_list = []

    def format(self, llm_response):
        self.command_list = []  # Clear previous commands
        
        try:
            # Handle different response formats
            if isinstance(llm_response, dict) and 'choices' in llm_response:
                content = llm_response['choices'][0]['message']['content'].strip()
            elif isinstance(llm_response, str):
                content = llm_response.strip()
            else:
                return f"Invalid response format: {llm_response}"
            
            response = json.loads(content)
            
            if response['TYPE']=='AMBIGUOUS':
                return 'Your question does not align with my area of expertise'
            elif response['TYPE']=='CODE':
                result = ""
                iteration=1
                for command_dict in response['CODE']:
                    for desc,command in command_dict.items():
                        result = result+ str(iteration) +' ➡️  ' + desc + '\n' + '\033[92m'+command + '\033[0m' + '\n'
                        iteration+=1
                        self.command_list.append(command)
                return result
            
            elif response['TYPE']=='CONCEPT':
                return response['INFO']
                
        except (KeyError, json.JSONDecodeError, IndexError) as e:
            return f"Error parsing response: {e}. Raw response: {llm_response}"
    
    # used in main.py to get all the commands in a list
    def get_commands(self):
        return self.command_list
           