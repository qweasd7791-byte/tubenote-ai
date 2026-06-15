from youtube_transcript_api import YouTubeTranscriptApi

def get_transcript(video_id):

    api = YouTubeTranscriptApi()

    transcript = api.fetch(
        video_id,
        languages=['ko', 'en']
    )

    text = ""

    for item in transcript:

        text += item.text + " "

    return text