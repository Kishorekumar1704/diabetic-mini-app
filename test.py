from ollama import Client

# Connect to your local Ollama server
client = Client(host='http://localhost:11434')

# Stream response
stream = client.chat(model='llama2', messages=[
  {'role': 'user', 'content': 'Write a short poem about programming.'},
], stream=True)

# Collect text
response_text = ""
for chunk in stream:
    if 'message' in chunk and 'content' in chunk['message']:
        response_text += chunk['message']['content']

# Print final clean response
print("\n--- Response ---\n")
print(response_text.strip())
print("\n---------------")
