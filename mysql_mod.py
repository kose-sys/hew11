import mysql.connector
from mysql.connector import Error

#------------------------------------------------------------------------
# DB接続
# 第１引数：ホスト(IP)
# 第２引数：ユーザー名(ID)
# 第３引数：ユーザーパスワード
# 第４引数：データベース名
# 戻り値　：コネクションオブジェクト
#------------------------------------------------------------------------
def connect(str_host,str_user,str_password,str_database):
    try:
        # MySQLに接続
        connection = mysql.connector.connect(
            host=str_host,         # ホスト名（例: '127.0.0.1'）
            user=str_user,         # ユーザー名
            password=str_password, # パスワード
            database=str_database  # データベース名
        )
        return connection
    except Error as e:
        print(f"❌ DB接続エラー発生: {e}")
        return None

# SQL実行(タプルで返却)
def excec_query(connection, query, valsdata, autoDBclose=True):
    return excec_queryall(connection, query, valsdata, autoDBclose, 0)

# SQL実行(ディクショナリで返却)
def excec_query_dict(connection, query, valsdata, autoDBclose=True):
    return excec_queryall(connection, query, valsdata, autoDBclose, 1)

# SQL実行(ネームドタプルで返却)
def excec_query_named(connection, query, valsdata, autoDBclose=True):
    return excec_queryall(connection, query, valsdata, autoDBclose, 2)

#------------------------------------------------------------------------
# SQLの実行
# 第１引数：DB接続オブジェクト 必須
# 第２引数：SQL　必須
# 第３引数：オートDB切断フラグ(True:実行後DB閉じる/False：閉じない)
# 第４引数：応答指定 (0:行をtupleで返却 1:Dict型で返却,2:namedで返却)
# 戻り値　：データセット,エラーメッセージ
#------------------------------------------------------------------------
def excec_queryall(connection, query, valsdata=None, autoDBclose=True, dictFlag=0):
    cursor = None
    message = ""
    try:
        if not(connection is None):
            
            if connection.is_connected():
                print("✅ 接続成功")

                #戻り値をDict配列にするかを判定する
                if dictFlag==1:
                    cursor = connection.cursor(dictionary=True)
                elif dictFlag==2:
                    cursor = connection.cursor(named_tuple=True)
                else:
                    cursor = connection.cursor()
                
                # SQLを発行（例: テーブルの全データ取得）
                if query != "":
                    # 値リストが存在しない場合は、SELECTと判定し実行
                    if valsdata == None:
                        #SQL実行
                        cursor.execute(query)
                    else:
                        cursor.execute(query,valsdata)

                    # 結果を取得して表示
                    results = cursor.fetchall()
                    #print(results)

                    if autoDBclose:
                        cursor_close(cursor)

                    if results:
                        #print(query)
                        return results, message
                    else:
                        message="⚠️ データが存在しません"
                        print(message)
                        return [], message
                else:
                    message="⚠️ SQLが指定されていません"
                    print(message)
                    return [], message
            else:
                message="⚠️ DBに接続されていません"
                print(message)
                return [], message
        else:
            message="⚠️ DBに接続されていません"
            print(message)
            return [], message
    except Error as e:
        message=f"❌ SQL実行エラー発生: {e}"
        print(message)
        return [], message
    finally:
            if autoDBclose:
                cursor_close(cursor)
                connect_close(connection)

#------------------------------------------------------------------------
# SQLの実行(更新系)
# 第１引数：DB接続オブジェクト 必須
# 第２引数：SQL　必須
# 第３引数：更新の値(値リスト：項目順の合わせてリスト化)
# 第４引数：オートDB切断フラグ(True:実行後DB閉じる/False：閉じない)
# 戻り値　：成功フラグ(成功：True/失敗：False),エラーメッセージ
#------------------------------------------------------------------------
def excec_cud_query(connection,query,valsdata,autoDBclose=True):
    cursor = None
    Is_Success = True
    message = ""
    try:
        if not(connection is None):
            
            if connection.is_connected():
                print("✅ 接続成功")

                cursor = connection.cursor()
                
                # SQLを発行（例: テーブルの全データ取得）
                if query != "":
                    cursor.execute(query, valsdata)

                    if autoDBclose:
                        cursor_close(cursor)
                else:
                    message="⚠️ SQLが指定されていません"
                    print(message)
                    Is_Success = False
            else:
                message="⚠️ DBに接続されていません"
                print(message)
                Is_Success = False
        else:
            message="⚠️ DBに接続されていません"
            print(message)
            Is_Success = False
        
        return Is_Success, message
    
    except Error as e:
        print(f"❌ SQL実行エラー発生: {e}")
        connection.rollback()
        return False, str(e)
    finally:
            if Is_Success == False:
                connection.rollback()
            else:
                connection.commit()

            if autoDBclose:
                cursor_close(cursor)
                connect_close(connection)

#------------------------------------------------------------------------
# DBコネクション切断
# 第１引数：DB接続オブジェクト 必須
#------------------------------------------------------------------------
def connect_close(connection):
    if connection is not None:
        if connection.is_connected():
            connection.close()
            print("🔒 接続終了")

#------------------------------------------------------------------------
# カーソル破棄
# 第１引数：DB接続オブジェクト 必須
#------------------------------------------------------------------------
def cursor_close(cursor):
    if cursor is not None:
        cursor.close()
        print("🔒 カーソル破棄")


#------------------------------------------------------------------------
# INSERT
# 第1引数：テーブル名
# 第2引数：項目{項目名：値} コレクション型
# 入力例　create("users", {"name": "Taro", "age": 25, "email": "taro@example.com"})
# 使用例  cursor.execute(sql, tuple(data.values()))
#------------------------------------------------------------------------
def get_create_sql(table, data: dict):
    # Insert文の項目名の指定を作成する
    columns = ", ".join(data.keys())
    # Insert文の値の指定を作成する
    placeholders = ", ".join(["%s"] * len(data))
    # SQLを作成する
    sql = f"INSERT INTO {table} ({columns}) VALUES ({placeholders})"

    return sql

#------------------------------------------------------------------------
# SELECT（演算子指定）入力例
# 第1引数：テーブル名
# 第2引数：項目{項目名：値} コレクション型
# 入力例　rows = read("users", {"age": (">", 20), "name": "Taro"})
# 出力例　→ SELECT * FROM users WHERE age > 20 AND name='Taro'
# 使用例  cursor.execute(sql, tuple(values))
#------------------------------------------------------------------------
def get_read_sql(table, selection, conditions: dict = None):
    #selection未指定の場合
    columns = "*"

    #条件値用配列の作成
    values = []

    #SELECT句(項目リスト)作成
    if selection:
        columns = ""
        colnames = []

        #項目リスト作成
        for col in selection:
            columns += f"{col},"
        #print(columns)

        #最後のカンマを消す処理
        if len(columns) > 1:
            columns = columns[0:len(columns)-1]
        #print(type(columns), columns)
        
        # SQLを生成する
        sql = f"SELECT {columns} FROM {table}"

    # 条件が追加されている場合
    if conditions:

        #条件配列の作成
        where_parts = []

        # 条件句を作成する
        for key, val in conditions.items():

            # val が (演算子, 値) のタプルなら演算子を使う
            #valの値がtuple(配列)であるかをチェックし、配列の場合要素数＝2かをチェック
            if isinstance(val, tuple) and len(val) == 2:
                #valがタブプの場合要素をopとvに分解する
                op, v = val

                #項目名(key) 演算子(op) 値(%s)の文字列を作成し、条件配列の要素として追加
                #%sはsql実行時に値を入れるための変数(mysql.connectorの既定の書き方の為)
                where_parts.append(f"{key} {op} %s")

                #vを実行時の値として、条件値配列として追加する
                values.append(v)
            else:
                #valの値がtuple(配列)ではない場合、演算子は'⁼'固定となる
                where_parts.append(f"{key} = %s")
                values.append(val)
        
        # 条件配列からSQLの条件文を作成
        where_clause = " AND ".join(where_parts)
        print("where_clause:"+where_clause)
        # 条件文をSQLに追加する
        sql += f" WHERE {where_clause}"
        return sql, tuple(values)


#------------------------------------------------------------------------
# UPDATE（演算子指定）
# 第1引数：テーブル名
# 第2引数：項目{項目名：値} コレクション型
# 第3引数：条件{項目名：{条件,値}}
# 入力例　update("users", {"email": "new_taro@example.com"}, {"age": (">=", 25)})
# 使用例  cursor.execute(sql, tuple(values))
#------------------------------------------------------------------------
def get_update_sql(table, data: dict, conditions: dict):
    # SET句の生成用配列
    set_parts = []

    # 項目名を取得し、SET句を生成する
    for key in data.keys():
        set_parts.append(f"{key}=%s")
    set_clause = ", ".join(set_parts)

    # WHERE句生成用配列
    where_parts = []
    # 値をタプル型からlist型にキャスト
    values = list(data.values())

    for key, val in conditions.items():

        #valの値がtuple(配列)であるかをチェックし、配列の場合要素数＝2かをチェック
        if isinstance(val, tuple) and len(val) == 2:

            #valがタブプの場合要素をopとvに分解する
            op, v = val

            #項目名(key) 演算子(op) 値(%s)の文字列を作成し、条件配列の要素として追加
            #%sはsql実行時に値を入れるための変数(mysql.connectorの既定の書き方の為)
            where_parts.append(f"{key} {op} %s")

            #vを実行時の値として、条件値配列として追加する
            values.append(v)
        else:
            #valの値がtuple(配列)ではない場合、演算子は'⁼'固定となる
            where_parts.append(f"{key}=%s")
            values.append(val)

    # 条件配列からSQLの条件文を作成
    where_clause = " AND ".join(where_parts)

    # SQL文を作成し値と共に返却する
    sql = f"UPDATE {table} SET {set_clause} WHERE {where_clause}"
    return sql, tuple(values)

#------------------------------------------------------------------------
# DELETE（演算子指定）入力例
# 第1引数：テーブル名
# 第2引数：項目{項目名：値} コレクション型
# 第3引数：条件{項目名：{条件,値}}
# 入力例　delete("users", {"age": ("<", 30)})
# 使用例  cursor.execute(sql, tuple(values))
#------------------------------------------------------------------------
def get_delete(table, conditions: dict):
    #条件作成用配列
    where_parts = []
    #条件値用配列
    values = []

    #コレクション型の配列から項目名：key、条件値：valを取得する
    for key, val in conditions.items():

        #valの値がtuple(配列)であるかをチェックし、配列の場合要素数＝2かをチェック
        if isinstance(val, tuple) and len(val) == 2:
            #valがタブプの場合要素をopとvに分解する
            op, v = val

            #項目名(key) 演算子(op) 値(%s)の文字列を作成し、条件配列の要素として追加
            #%sはsql実行時に値を入れるための変数(mysql.connectorの既定の書き方の為)
            where_parts.append(f"{key} {op} %s")
            
            #vを実行時の値として、条件値配列として追加する
            values.append(v)
        else:
            #valの値がtuple(配列)ではない場合、演算子は'⁼'固定となる
            where_parts.append(f"{key}=%s")
            values.append(val)
    # 条件配列からSQLの条件文を作成
    where_clause = " AND ".join(where_parts)

    # SQL文を作成し値と共に返却する
    sql = f"DELETE FROM {table} WHERE {where_clause}"
    return sql, tuple(values)
    




