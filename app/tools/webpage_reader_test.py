from webpage_reader import read_webpage

result = read_webpage(
    "https://fastapi.tiangolo.com/"
)

print("Success:", result["success"])

if result["success"]:
    print("Title:", result["title"])
    print("URL:", result["url"])
    print("Word Count:", result["word_count"])

    print("\nContent:")
    print(result["content"][:2000])

else:
    print("Error:", result["error"])