from dotenv import load_dotenv
import os


load_dotenv()


app = Flask(__name__)

app.config['GOOGLE_CLIENT_ID'] = os.getenv(
    'GOOGLE_CLIENT_ID'
)

app.config['GOOGLE_CLIENT_SECRET'] = os.getenv(
    'GOOGLE_CLIENT_SECRET'
)

app.secret_key = os.getenv(
    'SECRET_KEY'
)

app.config['KAKAO_CLIENT_ID'] = os.getenv(
    'KAKAO_CLIENT_ID'
)

oauth = OAuth(app)


from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    send_file
)

import requests

from flask_login import (
    LoginManager,
    login_user,
    logout_user,
    login_required,
    current_user
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from models import db, User, History

from services.youtube_service import get_transcript
from services.summary_service import summarize_text
from services.utils import extract_video_id
from services.video_info_service import get_thumbnail
from services.video_title_service import get_video_title
from services.pdf_service import create_pdf
from authlib.integrations.flask_client import OAuth



google = oauth.register(

    name='google',

    client_id=app.config['GOOGLE_CLIENT_ID'],

    client_secret=app.config['GOOGLE_CLIENT_SECRET'],

    server_metadata_url=
    'https://accounts.google.com/.well-known/openid-configuration',

    client_kwargs={
        'scope': 'openid email profile'
    }

)

# Flask 설정

app.config['SECRET_KEY'] = 'secretkey'

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///users.db'

# DB 연결

db.init_app(app)

# 로그인 매니저 설정

login_manager = LoginManager()

login_manager.init_app(app)

login_manager.login_view = 'login'

# PDF 저장용 전역 변수

latest_summary = ""

latest_notes = ""

# 유저 로드

@login_manager.user_loader
def load_user(user_id):

    return User.query.get(
        int(user_id)
    )

# 메인 페이지

@app.route('/')
def landing():

    if current_user.is_authenticated:

        return redirect(
            '/dashboard'
        )

    return render_template(
        'landing.html'
    )

@app.route('/dashboard', methods=['GET', 'POST'])
@login_required
def home():

    global latest_summary
    global latest_notes

    summary = ""
    summary_part = ""
    keywords = []
    notes = ""
    thumbnail = ""
    error = ""

    # 최근 기록 조회

    histories = History.query.filter_by(
        user_id=current_user.id
    ).order_by(
        History.id.desc()
    ).limit(5).all()

    if request.method == 'POST':

        try:

            youtube_url = request.form['video_url']

            # 빈칸 체크

            if youtube_url == "":

                error = "유튜브 링크를 입력해주세요."

            else:

                video_id = extract_video_id(
                    youtube_url
                )

                # 링크 검증

                if not video_id:

                    error = "올바른 유튜브 링크가 아닙니다."

                else:

                    # 썸네일 가져오기

                    thumbnail = get_thumbnail(
                        video_id
                    )

                    # 제목 가져오기
                    video_title = get_video_title(
                        youtube_url
                    )

                    # 자막 가져오기

                    transcript = get_transcript(
                        video_id
                    )

                    # GPT 요약

                    summary = summarize_text(
                        transcript
                    )

                    # 결과 분리

                    parts = summary.split(
                        "[핵심 키워드]"
                    )

                    summary_part = parts[0]

                    rest = parts[1].split(
                        "[핵심 정리]"
                    )

                    # 키워드 리스트 생성

                    for keyword in rest[0].split("\n"):

                        cleaned = keyword.replace(
                            "-",
                            ""
                        ).strip()

                        if cleaned != "":

                            keywords.append(
                                cleaned
                            )

                    notes = rest[1]

                    # PDF 저장용 데이터

                    latest_summary = summary_part

                    latest_notes = notes

                    # 최근 기록 저장

                    history = History(

                        user_id=current_user.id,

                        youtube_url=youtube_url,

                        title=video_title,

                        summary=summary

                    )

                    db.session.add(history)

                    db.session.commit()

                    # 최신 기록 다시 조회

                    histories = History.query.filter_by(
                        user_id=current_user.id
                    ).order_by(
                        History.id.desc()
                    ).limit(5).all()

        except Exception as e:

            error = """
            이 영상은 자막이 없어 요약할 수 없습니다.
            자막이 포함된 유튜브 영상을 사용해주세요.
            """

    return render_template(
        'index.html',
        summary=summary_part,
        keywords=keywords,
        notes=notes,
        thumbnail=thumbnail,
        error=error,
        histories=histories
    )

# 회원가입

@app.route('/register', methods=['GET', 'POST'])
def register():

    error = ""

    if request.method == 'POST':

        username = request.form['username']

        password = request.form['password']

        # 빈칸 체크

        if username == "" or password == "":

            error = "모든 항목을 입력해주세요."

        # 비밀번호 길이 체크

        elif len(password) < 4:

            error = "비밀번호는 4자 이상이어야 합니다."

        else:

            existing_user = User.query.filter_by(
                username=username
            ).first()

            # 중복 아이디 체크

            if existing_user:

                error = "이미 존재하는 아이디입니다."

            else:

                hashed_password = generate_password_hash(
                    password
                )

                user = User(
                    username=username,
                    password=hashed_password
                )

                db.session.add(user)

                db.session.commit()

                return redirect('/login')

    return render_template(
        'register.html',
        error=error
    )

# 로그인

@app.route('/login', methods=['GET', 'POST'])
def login():

    error = ""

    if request.method == 'POST':

        username = request.form['username']

        password = request.form['password']

        # 빈칸 체크

        if username == "" or password == "":

            error = "아이디와 비밀번호를 입력해주세요."

        else:

            user = User.query.filter_by(
                username=username
            ).first()

            # 로그인 검증

            if user and check_password_hash(
                user.password,
                password
            ):

                login_user(user)

                return redirect('/dashboard')

            else:

                error = "아이디 또는 비밀번호가 올바르지 않습니다."

    return render_template(
        'login.html',
        error=error
    )

# 구글 로그인
@app.route('/google-login')
def google_login():

    redirect_uri = url_for(
        'google_callback',
        _external=True
    )

    return google.authorize_redirect(
        redirect_uri
    )

# 구글 로그인 콜백
@app.route('/google/callback')
def google_callback():

    token = google.authorize_access_token()

    user_info = token['userinfo']

    email = user_info['email']

    username = user_info['name']

    user = User.query.filter_by(
        username=email
    ).first()

    if not user:

        user = User(

            username=email,

            password='google-login'

        )

        db.session.add(user)

        db.session.commit()

    login_user(user)

    return redirect('/dashboard')


# 카카오 로그인
@app.route('/kakao-login')
def kakao_login():

    kakao_auth_url = (
        "https://kauth.kakao.com/oauth/authorize"
        f"?client_id={app.config['KAKAO_CLIENT_ID']}"
        "&redirect_uri=http://127.0.0.1:5001/kakao/callback"
        "&response_type=code"
    )

    return redirect(
        kakao_auth_url
    )

# 카카오 로그인 콜백
@app.route('/kakao/callback')
def kakao_callback():

    print(app.config['KAKAO_CLIENT_ID'])

    code = request.args.get('code')

    token_url = "https://kauth.kakao.com/oauth/token"

    data = {

        'grant_type': 'authorization_code',

        'client_id':
        app.config['KAKAO_CLIENT_ID'],

        'redirect_uri':
        'http://127.0.0.1:5001/kakao/callback',

        'code': code

    }

    token_response = requests.post(
        token_url,
        data=data
    )

    token_json = token_response.json()

    print(token_json)

    access_token = token_json.get(
        'access_token'
    )

    print(access_token)

    user_url = "https://kapi.kakao.com/v2/user/me"

    headers = {

        'Authorization':
        f'Bearer {access_token}'

    }

    user_response = requests.get(
        user_url,
        headers=headers
    ).json()


    print(user_response)


    kakao_account = user_response.get(
        'kakao_account',
        {}
    )

    profile = kakao_account.get(
        'profile',
        {}
    )

    nickname = profile.get(
        'nickname',
        'kakao_user'
    )

    print(user_response)

    kakao_id = user_response.get(
        'id'
    )

    email = f"{kakao_id}@kakao.com"

    user = User.query.filter_by(
        username=email
    ).first()

    if not user:

        user = User(

            username=email,

            password='kakao-login'

        )

        db.session.add(user)

        db.session.commit()

    login_user(user)

    return redirect('/dashboard')


# 로그아웃

@app.route('/logout')

@login_required
def logout():

    logout_user()

    return redirect('/')

# PDF 다운로드

@app.route('/download')

@login_required
def download_pdf():

    create_pdf(
        latest_summary,
        latest_notes
    )

    return send_file(
        "summary.pdf",
        as_attachment=True
    )

# DB 생성

with app.app_context():

    db.create_all()


@app.route('/history/<int:history_id>')

@login_required
def history_detail(history_id):

    history = History.query.filter_by(
        id=history_id,
        user_id=current_user.id
    ).first()

    if not history:

        return redirect('/dashboard')

    # 최근 기록 추가

    histories = History.query.filter_by(
        user_id=current_user.id
    ).order_by(
        History.id.desc()
    ).limit(5)

    # summary 분리

    parts = history.summary.split(
        "[핵심 키워드]"
    )

    summary_part = parts[0]

    rest = parts[1].split(
        "[핵심 정리]"
    )

    keywords = []

    for keyword in rest[0].split("\n"):

        cleaned = keyword.replace(
            "-",
            ""
        ).strip()

        if cleaned != "":

            keywords.append(
                cleaned
            )

    notes = rest[1]

    return render_template(

        'history_detail.html',

        history=history,

        histories=histories,

        summary=summary_part,

        keywords=keywords,

        notes=notes

    )

@app.route('/delete-history/<int:history_id>')

@login_required
def delete_history(history_id):

    history = History.query.filter_by(
        id=history_id,
        user_id=current_user.id
    ).first()

    if history:

        db.session.delete(history)

        db.session.commit()

    return redirect('/dashboard')


# 실행

if __name__ == '__main__':

    app.run(
        debug=True,
        port=5001
    )