from openai import OpenAI
from dotenv import load_dotenv
import os

load_dotenv()

client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY")
)

def summarize_text(text):

    response = client.chat.completions.create(
        model="gpt-4.1-mini",

        messages=[
            {
                "role": "system",
                "content": "당신은 강의 내용을 깔끔한 공부 노트로 정리하는 AI입니다."
            },

            {
                "role": "user",
                "content": f"""
                다음 유튜브 내용을 요약해주세요.

                형식에 반드시 맞춰서 작성해주세요.

                [3줄 요약]
                - 내용

                [핵심 키워드]
                - 키워드1
                - 키워드2

                [핵심 정리]
                - 내용

                내용:
                {text}
                """
            }
        ]
    )

    return response.choices[0].message.content