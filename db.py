import sqlite3
import random


def create_table():
    con = sqlite3.connect("maf.db")
    curs = con.cursor()

    sql = ''' CREATE TABLE IF NOT EXISTS mafia(
                id_user INTEGER PRIMARY KEY,
                username TEXT,
                role TEXT,
                mafia_vote INTEGER DEFAULT 0,
                citizen_vote INTEGER DEFAULT 0,
                vote INTEGER DEFAULT 0,
                dead INTEGER DEFAULT 1
                ) '''
    curs.execute(sql)
    con.commit()
    con.close()


def insert_user(player_id, player_name):
    con = sqlite3.connect("maf.db")
    curs = con.cursor()

    # Сразу ставим 0 для всех голосов и 1 для dead (жив)
    sql = '''INSERT INTO mafia (id_user, username, mafia_vote, citizen_vote, vote, dead) 
             VALUES (?, ?, 0, 0, 0, 1)'''
    curs.execute(sql, (player_id, player_name))
    con.commit()
    con.close()


def count_player():
    con = sqlite3.connect("maf.db")
    curs = con.cursor()

    curs.execute('SELECT COUNT(*) FROM mafia')
    result = curs.fetchone()[0]
    con.close()
    return result


def roll(players):
    game_role = ["мирный"] * players
    count_maf = max(1, int(players * 0.3))  # Минимум 1 мафия, даже если игроков мало
    for i in range(count_maf):
        game_role[i] = "мафия"
    random.shuffle(game_role)

    con = sqlite3.connect("maf.db")
    curs = con.cursor()

    curs.execute('SELECT id_user FROM mafia')
    result = curs.fetchall()

    for role, id in zip(game_role, result):
        curs.execute('UPDATE mafia SET role = ? WHERE id_user = ?', (role, id[0]))

    con.commit()
    con.close()


def get_info():
    con = sqlite3.connect("maf.db")
    curs = con.cursor()

    curs.execute('SELECT id_user, username, role, dead FROM mafia')
    result = curs.fetchall()
    con.close()
    return result


def vote(id, username):
    con = sqlite3.connect("maf.db")
    curs = con.cursor()

    curs.execute('SELECT username FROM mafia WHERE id_user = ? AND dead = 1 AND vote = 0', (id,))
    result = curs.fetchone()
    if result:
        curs.execute('UPDATE mafia SET citizen_vote = citizen_vote + 1 WHERE username = ?', (username,))
        curs.execute('UPDATE mafia SET vote = 1 WHERE id_user = ?', (id,))
        con.commit()
        con.close()
        return True
    else:
        con.close()
        return False


def vote_maf(id, username):
    con = sqlite3.connect("maf.db")
    curs = con.cursor()

    # Проверяем, что голосующий жив, еще не голосовал и является мафией
    curs.execute('SELECT username FROM mafia WHERE id_user = ? AND dead = 1 AND vote = 0 AND role = "мафия"', (id,))
    result = curs.fetchone()
    if result:
        curs.execute('UPDATE mafia SET mafia_vote = mafia_vote + 1 WHERE username = ?', (username,))
        curs.execute('UPDATE mafia SET vote = 1 WHERE id_user = ?', (id,))
        con.commit()
        con.close()
        return True
    else:
        con.close()
        return False


def citizen_exit():
    con = sqlite3.connect("maf.db")
    curs = con.cursor()

    curs.execute('SELECT MAX(citizen_vote) FROM mafia WHERE dead = 1')
    id_max_people = curs.fetchone()[0]

    # Если никто вообще не проголосовал (максимум 0)
    if not id_max_people or id_max_people == 0:
        curs.execute('UPDATE mafia SET citizen_vote = 0, vote = 0')
        con.commit()
        con.close()
        return "никого (никто не голосовал)"

    curs.execute('SELECT COUNT(*) FROM mafia WHERE citizen_vote = ? AND dead = 1', (id_max_people,))
    count_people = curs.fetchone()[0]

    if count_people == 1:
        curs.execute('SELECT username FROM mafia WHERE citizen_vote = ? AND dead = 1', (id_max_people,))
        username = curs.fetchone()[0]

        # Ставим dead = 0 (выбыл) и сбрасываем голоса всем перед следующим ходом
        curs.execute('UPDATE mafia SET dead = 0 WHERE username = ?', (username,))
        curs.execute('UPDATE mafia SET citizen_vote = 0, vote = 0')
        con.commit()
        con.close()
        return username
    else:
        curs.execute('UPDATE mafia SET citizen_vote = 0, vote = 0')
        con.commit()
        con.close()
        return "никого (равное количество голосов)"


def citizen_kill():
    con = sqlite3.connect("maf.db")
    curs = con.cursor()

    curs.execute('SELECT MAX(mafia_vote) FROM mafia WHERE dead = 1')
    id_max_people = curs.fetchone()[0]

    if not id_max_people or id_max_people == 0:
        curs.execute('UPDATE mafia SET mafia_vote = 0, vote = 0')
        con.commit()
        con.close()
        return "никого (мафия проспала)"

    curs.execute('SELECT COUNT(*) FROM mafia WHERE mafia_vote = ? AND dead = 1', (id_max_people,))
    count_people = curs.fetchone()[0]

    if count_people == 1:
        curs.execute('SELECT username FROM mafia WHERE mafia_vote = ? AND dead = 1', (id_max_people,))
        username = curs.fetchone()[0]

        # Ставим dead = 0 (убит) и сбрасываем голоса всем перед следующим ходом
        curs.execute('UPDATE mafia SET dead = 0 WHERE username = ?', (username,))
        curs.execute('UPDATE mafia SET mafia_vote = 0, vote = 0')
        con.commit()
        con.close()
        return username
    else:
        curs.execute('UPDATE mafia SET mafia_vote = 0, vote = 0')
        con.commit()
        con.close()
        return "никого (мафия не договорилась)"


def clear():
    con = sqlite3.connect("maf.db")
    curs = con.cursor()
    curs.execute('DELETE FROM mafia')
    con.commit()
    con.close()


def game_over():
    con = sqlite3.connect("maf.db")
    curs = con.cursor()

    curs.execute("SELECT COUNT(*) FROM mafia WHERE dead = 1 AND role = 'мафия'")
    maf_live = curs.fetchone()[0]

    curs.execute("SELECT COUNT(*) FROM mafia WHERE dead = 1 AND role != 'мафия'")
    cit_live = curs.fetchone()[0]
    con.close()

    # Условия конца игры
    if maf_live == 0:
        clear()
        return "Мирные жители победили! Вся мафия поймана."
    elif maf_live >= cit_live:
        clear()
        return "Мафия победила!"
    else:
        return None  # Игра продолжается