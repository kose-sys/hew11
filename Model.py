import mysql.connector
from mysql.connector import Error
import mysql_mod as mm
import os
import requests

#DB情報(ホスト名,ユーザー名,パスワード,DB名)
db_info = ("localhost","root","root","hew11db")




# steam APIキー
STEAM_API_KEY = "3E1FA38D78D23684ABCF6CCD7FCCA39A"




#--------------------------------------------------------------------
#会員情報を取得する
#--------------------------------------------------------------------
def Get_MemberInfo(username, AutoDBClose=True):
    try:
        #DB接続
        con = mm.connect(db_info[0],db_info[1],db_info[2],db_info[3])
 
        #会員情報をリストで取得
        query =  "SELECT "
        query += " userName "
        query += " ,birthday "
        query += " ,password "
        query += "FROM "
        query += "  users "
        query += "WHERE "
        query += "  username = '" + username + "'"
 
        print(query)
       
        return mm.excec_query(con, query, None, AutoDBClose)
    except Exception as e:
        if con:
            con = None
        return [], e




#--------------------------------------------------------------------
#会員情報を新規登録する
#--------------------------------------------------------------------
def Set_New_Member(data):
    try:
        #DB接続
        con = mm.connect(db_info[0],db_info[1],db_info[2],db_info[3])

        #Insert文の作成
        query ="INSERT INTO users "
        query += "( "
        query += " userName,"
        query += " birthday, "
        query += " password"
        query += " )"
        query += "VALUES "
        query += "    ("
        query += "        %s, "
        query += "        %s, "
        query += "        %s"
        query += ")"
        #query = mm.get_create_sql("M_Member",data)
        print(query)
        
        #SQLの実行(戻り値：Is_Success,message)
        return mm.excec_cud_query(con,query,list(data.values()),True)

    except Exception as e:
        if con:
            con = None
        return [], e

def Login_Check(username, password):
    try:
        con = mm.connect(db_info[0], db_info[1], db_info[2], db_info[3])
        cur = con.cursor(dictionary=True)

        sql = """
        SELECT *
        FROM users
        WHERE userName = %s
        """
        cur.execute(sql, (username,))
        user = cur.fetchone()

        print("DEBUG SQL USER:", user)

        cur.close()
        con.close()

        if not user:
            return False, "ユーザーが存在しません"

        if user["password"] != password:
            return False, "パスワードが違います"

        return True, user

    except Exception as e:
        print("LOGIN ERROR:", e)
        return False, "ログインエラー"
    
def get_posts(userID):
    try:
        con = mm.connect(db_info[0], db_info[1], db_info[2], db_info[3])
        cur = con.cursor(dictionary=True)

        sql = """
            SELECT 
                p.postID,
                p.content,
                p.userID,
                COUNT(l.postID) AS like_count,
                EXISTS(
                    SELECT 1 FROM likes 
                    WHERE likes.postID = p.postID 
                    AND likes.userID = %s
                ) AS is_liked
            FROM posts as p
            LEFT JOIN likes as l ON p.postID = l.postID
            GROUP BY p.postID
            ORDER BY p.postID DESC

        """
        cur.execute(sql, (userID,))
        posts = cur.fetchall()

        cur.close()
        con.close()

        return posts
    except Exception as e:
        print("HOME ERROR:", e)
        return []




def create_post(userID, content, image_path):
    try:
        con = mm.connect(db_info[0], db_info[1], db_info[2], db_info[3])
        cur = con.cursor()

        sql = """
        INSERT INTO posts (userID, content,image_path)
        VALUES (%s, %s, %s)
        """
        cur.execute(sql, (userID, content, image_path))
        con.commit()

        cur.close()
        con.close()

        return True, "投稿成功"
    except Exception as e:
        print("CREATE POST ERROR:", e)
        return False, "投稿エラー"
    
import os

def delete_post(post_id, userID):
    try:
        con = mm.connect(db_info[0], db_info[1], db_info[2], db_info[3])
        cur = con.cursor(dictionary=True)

        # ① 画像パス取得（自分の投稿のみ）
        sql = """
        SELECT image_path
        FROM posts
        WHERE postID = %s AND userID = %s
        """
        cur.execute(sql, (post_id, userID))
        post = cur.fetchone()

        if not post:
            cur.close()
            con.close()
            return False, "投稿が存在しない"

        image_path = post["image_path"]

        # ② 投稿削除
        sql = "DELETE FROM posts WHERE postID = %s AND userID = %s"
        cur.execute(sql, (post_id, userID))
        con.commit()

        cur.close()
        con.close()

        # ③ 画像ファイル削除
        if image_path:
            file_path = os.path.join("static", image_path)

            if os.path.exists(file_path):
                os.remove(file_path)
                print("画像削除:", file_path)
            else:
                print("画像が見つからない:", file_path)

        return True, "削除成功"

    except Exception as e:
        print("DELETE POST ERROR:", e)
        return False, "削除エラー"

def toggle_like(userID, postID):
    try:
        con = mm.connect(db_info[0], db_info[1], db_info[2], db_info[3])
        cur = con.cursor(dictionary=True)

        # すでにいいねしているか確認
        sql = "SELECT * FROM likes WHERE userID = %s AND postID = %s"
        cur.execute(sql, (userID, postID))
        like = cur.fetchone()

        if like:
            # 解除
            sql = "DELETE FROM likes WHERE userID = %s AND postID = %s"
            cur.execute(sql, (userID, postID))
            con.commit()
            result = "unliked"
        else:
            # 追加
            sql = "INSERT INTO likes (userID, postID) VALUES (%s, %s)"
            cur.execute(sql, (userID, postID))
            con.commit()
            result = "liked"

        cur.close()
        con.close()

        return True, result

    except Exception as e:
        return False, str(e)



# ──────────────────────────────────────────────────────────────

# steam連携
def get_steam_data(steam_id):
    try:
        # プロフィール情報
        profile_url = "https://api.steampowered.com/ISteamUser/GetPlayerSummaries/v2/"
        params = {
            "key": STEAM_API_KEY,
            "steamids": steam_id
        }



        profile_res = requests.get(profile_url, params=params, timeout=5)

        print("STATUS:", profile_res.status_code)
        print("PROFILE RAW:", profile_res.text)

        profile_res = profile_res.json()
        player = profile_res["response"]["players"][0]

        # 所持ゲーム数
        games_url = "https://api.steampowered.com/IPlayerService/GetOwnedGames/v1/"
        params = {
            "key": STEAM_API_KEY,
            "steamid": steam_id,
            "include_appinfo": False
        }

        games_res = requests.get(games_url, params=params, timeout=5)

        game_count = games_res["response"].get("game_count", 0)

        return {
            "name": player["personaname"],
            "avatar": player["avatarfull"],
            "game_count": game_count
        }
    except Exception as e:
        print("STEAM API ERROR:", e)
        return None
    

    # steamID保存
def save_steam_id(user_id, steam_id):
    con = mm.connect(db_info[0], db_info[1], db_info[2], db_info[3])
    cur = con.cursor()

    sql = "UPDATE users SET steam_id = %s WHERE userID = %s"
    cur.execute(sql, (steam_id, user_id))
    con.commit()

    cur.close()
    con.close()





# ユーザー情報取得
def get_user_info(user_id):
    try:
        con = mm.connect(db_info[0], db_info[1], db_info[2], db_info[3])
        cur = con.cursor(dictionary=True)

        sql = "SELECT userID, userName, steam_id FROM users WHERE userID = %s"
        cur.execute(sql, (user_id,))
        user_info = cur.fetchone()
        cur.close()
        con.close()
        return user_info
    except Exception as e:
        print("GET USER INFO ERROR:", e)
        return None, "ユーザー情報取得エラー"


# ユーザーポスト取得
def get_user_posts(user_id):
    try:
        con = mm.connect(db_info[0], db_info[1], db_info[2], db_info[3])
        cur = con.cursor(dictionary=True)

        sql = """
    SELECT p.postID, p.content, p.userID,
           COUNT(l.postID) AS like_count
    FROM posts as p
    LEFT JOIN likes as l ON p.postID = l.postID
    WHERE p.userID = %s
    GROUP BY p.postID
    ORDER BY p.postID DESC
    """

        cur.execute(sql, (user_id,))
        posts = cur.fetchall()

        cur.close()
        con.close()
        return posts
    except Exception as e:
        print("GET USER POSTS ERROR:", e)
        return [], "ユーザーポスト取得エラー"
    

# コメント取得
def get_comments(post_id):
    try:
        con = mm.connect(db_info[0], db_info[1], db_info[2], db_info[3])
        cur = con.cursor(dictionary=True)

        sql = """
    SELECT c.commentID, c.content, c.userID, u.userName
    FROM comments as c
    JOIN users as u ON c.userID = u.userID
    WHERE c.postID = %s
    ORDER BY c.created_at ASC
    """

        cur.execute(sql, (post_id,))
        comments = cur.fetchall()

        cur.close()
        con.close()
        return comments
    except Exception as e:
        print("GET COMMENTS ERROR:", e)
        return [], "コメント取得エラー"

# コメント追加
def add_comment(user_id, post_id, content):
    try:
        con = mm.connect(db_info[0], db_info[1], db_info[2], db_info[3])
        cur = con.cursor()

        sql = """
        INSERT INTO comments (userID, postID, content)
        VALUES (%s, %s, %s)
        """
        cur.execute(sql, (user_id, post_id, content))
        con.commit()

        cur.close()
        con.close()

        return True, "コメント追加成功"
    except Exception as e:
        print("ADD COMMENT ERROR:", e)
        return False, "コメント追加エラー"
    

# コメント削除
def delete_comment(comment_id, user_id):
    try:
        con = mm.connect(db_info[0], db_info[1], db_info[2], db_info[3])
        cur = con.cursor()

        sql = """
        DELETE FROM comments
        WHERE commentID = %s AND userID = %s
        """

        cur.execute(sql, (comment_id, user_id))
        con.commit()

        cur.close()
        con.close()

        return True, "コメント削除成功"

    except Exception as e:
        print("DELETE COMMENT ERROR:", e)
        return False, "コメント削除エラー"
    


# フォローする
def follow_user(follower_id, following_id):
    try:
        con = mm.connect(db_info[0], db_info[1], db_info[2], db_info[3])
        cur = con.cursor()

        sql = """
        INSERT INTO follows (follower_id, following_id)
        VALUES (%s, %s)
        """

        cur.execute(sql, (follower_id, following_id))
        con.commit()

        cur.close()
        con.close()

        return True

    except Exception as e:
        print("FOLLOW ERROR:", e)
        return False
    
# アンフォロー

def unfollow_user(follower_id, following_id):
    try:
        con = mm.connect(db_info[0], db_info[1], db_info[2], db_info[3])
        cur = con.cursor()

        sql = """
        DELETE FROM follows
        WHERE follower_id = %s AND following_id = %s
        """

        cur.execute(sql, (follower_id, following_id))
        con.commit()

        cur.close()
        con.close()

        return True

    except Exception as e:
        print("UNFOLLOW ERROR:", e)
        return False


    #  フォローしているか確認
def is_following(follower_id, following_id):
    try:
        con = mm.connect(db_info[0], db_info[1], db_info[2], db_info[3])
        cur = con.cursor(dictionary=True)

        sql = """
    SELECT * FROM follows
    WHERE follower_id = %s AND following_id = %s
    """
        cur.execute(sql, (follower_id, following_id))
        result = cur.fetchone()

        cur.close()
        con.close()
        return result is not None

    except Exception as e:
        print("IS FOLLOWING ERROR:", e)
        return False

# フォロー数・フォロワー数取得
def get_follow_counts(user_id):
    try:
        con = mm.connect(db_info[0], db_info[1], db_info[2], db_info[3])
        cur = con.cursor(dictionary=True)

        sql_1 = """
        SELECT COUNT(*) AS cnt FROM follows WHERE follower_id = %s
    """
        cur.execute(sql_1, (user_id,))
        following = cur.fetchone()["cnt"]

        sql_2 = """
        SELECT COUNT(*) AS cnt FROM follows WHERE following_id = %s   
    """
        cur.execute(sql_2, (user_id,))
        followers = cur.fetchone()["cnt"]

        cur.close()
        con.close()
        return following, followers

    except Exception as e:
        print("GET FOLLOW COUNTS ERROR:", e)
        return {"following_count": 0, "follower_count": 0}
    

def get_timeline_posts(user_id):
    try:
        con = mm.connect(db_info[0], db_info[1], db_info[2], db_info[3])
        cur = con.cursor(dictionary=True)

        sql = """SELECT 
    p.postID,
    p.content,
    p.userID,
    p.created_at,
    u.userName,

    COUNT(l.postID) AS like_count,

    EXISTS(
        SELECT 1
        FROM likes
        WHERE likes.postID = p.postID
        AND likes.userID = %s
    ) AS is_liked

FROM posts p

JOIN users u
  ON p.userID = u.userID

LEFT JOIN likes l
  ON p.postID = l.postID

WHERE
    p.userID = %s
    OR p.userID IN (
        SELECT following_id
        FROM follows
        WHERE follower_id = %s
    )

GROUP BY
    p.postID,
    p.content,
    p.userID,
    p.created_at,
    u.userName

ORDER BY p.created_at DESC
LIMIT 20
        """

        cur.execute(sql, (user_id, user_id, user_id))
        posts = cur.fetchall()

        cur.close()
        con.close()
        return posts

    except Exception as e:
        print("GET TIMELINE POSTS ERROR:", e)
        return []


def get_comments_by_post_ids(post_ids):

    if not post_ids:
        return []   # ← これ超重要
    try:
        con = mm.connect(db_info[0], db_info[1], db_info[2], db_info[3])
        
        cur = con.cursor(dictionary=True)

        format_strings = ','.join(['%s'] * len(post_ids))

        sql = f"""
            SELECT
                c.commentID,
                c.postID,
                c.content,
                c.userID,
                u.userName
            FROM comments c
            JOIN users u ON c.userID = u.userID
            WHERE c.postID IN ({format_strings})
            ORDER BY c.created_at
        """

        print("post_ids raw:", post_ids)
        print("post_ids type:", [type(x) for x in post_ids])

        cur.execute(sql, tuple(post_ids))
        result = cur.fetchall()

        cur.close()
        con.close()

        return result
    except Exception as e:
        print("GET COMMENTS BY POST IDS ERROR:", e)
        return []






def get_like_count(postID):
    try:
        con = mm.connect(db_info[0], db_info[1], db_info[2], db_info[3])
        cur = con.cursor()

        sql = "SELECT COUNT(*) FROM likes WHERE postID = %s"
        cur.execute(sql, (postID,))
        count = cur.fetchone()[0]

        cur.close()
        con.close()

        return count

    except:
        return 0


