import threading, webbrowser
from flask import Flask, render_template, request, url_for, redirect, session
import mysql.connector
from mysql.connector import Error
import Model as md
from functools import wraps
from flask import jsonify
import os
import uuid
from werkzeug.utils import secure_filename



app = Flask(__name__)
app.secret_key = "your_secret_key_here"


def get_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="root",
        database="hew11db"
    )


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "login" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function




# steam APIキー
STEAM_API_KEY = "3E1FA38D78D23684ABCF6CCD7FCCA39A"


@app.route("/")
def index():
    return redirect(url_for("home"))


#会員登録画面

@app.route("/signup", methods=["GET"])
def signup():
    form_data = {
        "username": "",
        "birthday": "",
        "password": ""
    }

    

	#TEMPLATE
    return render_template("signup.html", form_data=form_data)




#会員登録確認画面
@app.route("/signup_check", endpoint="signcheck", methods=['POST'])
def signup_check():
	if request.method == 'POST':
		# POST データを session に格納
		session["username"]   = request.form.get("username")
		session["birthday"]   = request.form.get("birthday")
		session["password"]   = request.form.get("password")


		#入力チェック
		if session["username"]:
			member , mes = md.Get_MemberInfo(session["username"])

		if member :

			form_data = {
    			"username": session.get("username", ""),
  			 	"birthday": session.get("birthday", ""),
    			"password": session.get("password", ""),
    			"message": f"[{session['username']}] は既に登録されています。"
			}
			return render_template("signup.html", form_data=form_data)

		#確認画面へリダイレクト
		return redirect(url_for('confirm'))
	#会員登録確認画面へ戻す
	else:
		return redirect(url_for("signup"))


@app.route("/confirm")
def confirm():
	return render_template("confirm.html")


#会員登録画面
@app.route("/member_regist", endpoint="regist", methods=['post'])
def member_regist():
	#セッション変数から登録データを取得し、DBに登録する
	#ディクショナリ型の配列に入れる際に、テーブル項目名をキーとする
	if request.method == "POST":
		form_data = {
			"f_username": session.get("username", ""),
			"f_birthday": session.get("birthday", ""),
			"f_password": session.get("password", "")
		}
		
		message=""

		#DBへ新規登録する
		isSuccess,message = md.Set_New_Member(form_data)
		
		#成功したら、完了ページを表示する
		if isSuccess:
			session.clear()
			return render_template("regist_complete.html")
		else:
			return redirect(url_for("error",message=message))
	else:
		return redirect(request.referrer)

#エラー処理
@app.route("/error/<message>")
def error(message):
	return render_template("error.html",message=message)


# ──────────────────────────────────────────────────────────────


#ログイン処理
@app.route("/login", methods=["GET", "POST"])
def login():
	if request.method == "POST":
		username = request.form.get("username")
		password = request.form.get("password")

		isSuccess, result = md.Login_Check(username, password)


		
		if isSuccess:
			session["login"] = True
			session["username"] = result["userName"]
			session["userID"] = result["userID"]
			return redirect(url_for("home"))
		
		
		else:
			return render_template(
				"login.html",
				message=result
			)

	return render_template("login.html")


#ログアウト処理
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# ホーム画面
@app.route("/home")
@login_required
def home():
	userID = session.get("userID")

	posts = md.get_timeline_posts(userID)

	# postIDリスト作成
	post_ids = [post["postID"] for post in posts]

	# コメント一括取得
	comments = md.get_comments_by_post_ids(post_ids)

	# postIDごとに振り分け
	comment_map = {}
	for c in comments:
		comment_map.setdefault(c["postID"], []).append(c)

	# 各postにコメントを入れる
	for post in posts:
		post["comments"] = comment_map.get(post["postID"], [])

		print(posts)

	return render_template(
		"home.html",
		posts=posts,
		login_user_id=userID
	)

	
# ──────────────────────────────────────────────────────────────


# 画像保存フォルダ
UPLOAD_FOLDER = "static/uploads"
#app.config は Flask アプリの設定値をまとめて管理するための辞書（dict）
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
#フォルダが無ければ作る
os.makedirs(UPLOAD_FOLDER, exist_ok=True)   
# 許可する拡張子
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}

def allowed_file(filename):
    #ファイル名から拡張子とファイル名を分離(例⇒image.jpg "image"と"jpg"")して取得し
    #許可されている拡張子化を判断(許可：True 不許可：False)
    #ファイル名を'.'で切り分けて、拡張子を取得し、許可された拡張子かを確認する
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS





# 投稿ページ
@app.route("/create_post", methods=["POST"])
@login_required
def create_post():
	content = request.form.get("content")
	userID = session.get("userID")

	file = request.files.get("image")  
	image_path = None  

	if file and file.filename != "":
		if allowed_file(file.filename):
			ext = file.filename.rsplit(".", 1)[1].lower()
			filename = f"{uuid.uuid4().hex}.{ext}"
			save_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
			file.save(save_path)
			image_path = filename
		else:
			return "許可されていない拡張子です"


	isSuccess, message = md.create_post(userID, content,image_path)

	if isSuccess:
		return redirect(url_for("home"))
	else:
		posts = md.get_posts(userID)
		for post in posts:
			post["comments"] = md.get_comments(post["postID"])

		return render_template(
    	"home.html",
    	posts=posts,
   		login_user_id=userID,
    	error=message
		)

	
# 投稿削除
@app.route("/delete_post/<int:post_id>", methods=["POST"])
@login_required
def delete_post(post_id):
	userID = session.get("userID")

	isSuccess, message = md.delete_post(post_id, userID)
	if isSuccess:
		return redirect(url_for("home"))
	else:
		return render_template("home.html", error=message)









# ──────────────────────────────────────────────────────────────


# いいね機能
@app.route("/toggle_like/<int:post_id>", methods=["POST"])
@login_required
def toggle_like(post_id):
    userID = session.get("userID")

    isSuccess, result = md.toggle_like(userID, post_id)

    # 最新のいいね数を取得
    like_count = md.get_like_count(post_id)

    return jsonify({
        "liked": result == "liked",
        "like_count": like_count
    })
# ユーザープロフィール
@app.route("/mypage/<int:user_id>")
@login_required
def mypage(user_id):
	login_user_id = session.get("userID")

	user_info = md.get_user_info(user_id)
	posts = md.get_user_posts(user_id)
	is_following = md.is_following(login_user_id, user_id)
	following_cnt, followers_cnt = md.get_follow_counts(user_id)

	# 🔽 SteamIDをDBから取得（例）
	steam_id = user_info.get("steam_id")

	steam = None
	if steam_id:
		steam = md.get_steam_data(steam_id)

		print("STEAM_ID:", steam_id)
		print("STEAM_DATA:", steam)

	return render_template(
		"mypage.html",
		user_info=user_info,
		posts=posts,
		login_user_id=login_user_id,
		is_following=is_following,
		following_cnt=following_cnt,
		followers_cnt=followers_cnt,
		steam=steam
	)

# steam連携ルート
@app.route("/steam_connect", methods=["POST"])
@login_required
def steam_connect():
    steam_id = request.form.get("steam_id")
    user_id = session.get("userID")

    md.save_steam_id(user_id, steam_id)

    return redirect(url_for("mypage", user_id=user_id))




# コメント追加
@app.route("/add_comment/<int:post_id>", methods=["POST"])
@login_required
def add_comment(post_id):
    userID = session.get("userID")
    content = request.form.get("content")

    md.add_comment(userID, post_id, content)
    return redirect(url_for("home"))

# コメント削除
@app.route("/delete_comment/<int:comment_id>", methods=["POST"])
@login_required
def delete_comment(comment_id):
    userID = session.get("userID")
    md.delete_comment(comment_id, userID)
    return redirect(url_for("home"))


# ──────────────────────────────────────────────────────────────


# フォロー処理
@app.route("/follow/<int:user_id>", methods=["POST"])
@login_required
def follow(user_id):
	my_id = session.get("userID")

	if my_id != user_id:
		md.follow_user(my_id, user_id)

		print("FOLLOW ROUTE CALLED")

	return redirect(request.referrer)

# アンフォロー処理
@app.route("/unfollow/<int:user_id>", methods=["POST"])
@login_required
def unfollow(user_id):
    my_id = session.get("userID")

    md.unfollow_user(my_id, user_id)

    return redirect(request.referrer)











if __name__ == "__main__":
    app.run(port=5000,debug=True)


