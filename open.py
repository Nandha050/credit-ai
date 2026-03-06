# import openai

# client = openai.OpenAI(api_key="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")

# try:
#     response = client.chat.completions.create(
#         model="gpt-4o-mini", messages=[{"role": "user", "content": "Test"}]
#     )
#     print("API Key is valid!")
# except Exception as e:
#     print(f"API Key Error: {e}")


from google import genai

client = genai.Client(api_key="AIzaSyAo0PzUrW00eacDeb0-ES11NfA6Bd71tvg")

response = client.models.generate_content(
    model="gemini-2.0-flash-001", contents="Explain how AI works in a few words"
)
print(response.text)




# import requests
# import json

# response = requests.post(
#   url="https://openrouter.ai/api/v1/chat/completions",
#   headers={
#     "Authorization": "Bearer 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",
#     "Content-Type": "application/json" # Added this to be safe
#   },
#   data=json.dumps({
#     "model": "google/gemini-2.0-flash-001", # Ensure the model name is exact
#     "messages": [
#       {
#         "role": "user",
#         "content": "What is the meaning of life?"
#       }
#     ]
#   })
# )

# # This is the part you were missing:
# if response.status_code == 200:
#     result = response.json()
#     print(result['choices'][0]['message']['content'])
# else:
#     print(f"Error {response.status_code}: {response.text}")


# from serpapi import GoogleSearch

# params = {
#   "q": "Coffee",
#   "location": "Austin, Texas, United States",
#   "hl": "en",
#   "gl": "us",
#   "google_domain": "google.com",
#   "api_key": "403c12cf772b4af09ffece9861a9585763387c4fd343d2f1659cf9255110f083"
# }

# search = GoogleSearch(params)
# results = search.get_dict()