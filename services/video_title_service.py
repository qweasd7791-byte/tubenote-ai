import requests

def get_video_title(url):

    api_url = (
        f"https://www.youtube.com/oembed?url={url}&format=json"
    )

    response = requests.get(api_url)

    data = response.json()

    return data['title']