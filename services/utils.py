from urllib.parse import urlparse
from urllib.parse import parse_qs

def extract_video_id(url):

    try:

        parsed_url = urlparse(url)

        # 일반 유튜브 링크

        if "youtube.com" in parsed_url.netloc:

            query = parse_qs(
                parsed_url.query
            )

            return query.get("v", [None])[0]

        # youtu.be 짧은 링크

        elif "youtu.be" in parsed_url.netloc:

            return parsed_url.path[1:]

        else:

            return None

    except:

        return None