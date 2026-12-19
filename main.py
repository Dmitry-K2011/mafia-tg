
from telebot import TeleBot, types
import db
import time

db.create_table()
bot = TeleBot("")



day = True
game_start = False


@bot.message_handler(commands=['start'])
def start_game(mes):
    bot.send_message(mes.chat.id, "Добро пожаловать в игру Мафия")
    try:
        db.insert_user(mes.from_user.id, mes.from_user.first_name)
        bot.send_message(mes.chat.id, f"{mes.from_user.first_name}, добавлен в игру")
    except Exception:
        bot.send_message(mes.chat.id, "ты уже есть в игре")


@bot.message_handler(commands=["game"])
def game(mes):
    global day, game_start
    if game_start:
        bot.send_message(mes.chat.id, "Игра уже идет!")
        return

    if db.count_player() >= 5:
        game_start = True
        day = True
        bot.send_message(mes.chat.id, "игра началась, сейчас вы получите свои роли")
        db.roll(db.count_player())

        for i in db.get_info():
            bot.send_message(i[0], "Ваша роль " + i[2])
            if i[2] == "мафия":
                for j in db.get_info():
                    if j[2] == "мафия" and i[0] != j[0]:
                        bot.send_message(i[0], "Ваш компаньон: " + j[1])

        first_turn = True  # Чтобы в самый первый день не подводить итоги ночи

        while game_start:
            players = db.get_info()

            if day:
                killed = None if first_turn else db.citizen_kill()
                first_turn = False

                if killed:
                    for i in players:
                        bot.send_message(i[0], f"Мафия убила {killed}")

                # Проверяем победу сразу после ночного убийства
                winner = db.game_over()
                if winner:
                    for i in players:
                        bot.send_message(i[0], f"Игра окончена! {winner}", reply_markup=types.ReplyKeyboardRemove())
                    game_start = False
                    break

                # Обновляем список живых после убийства и делаем кнопки
                players = db.get_info()
                kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
                for i in players:
                    if i[3] == 1:
                        kb.add(types.KeyboardButton(f"/vote {i[1]}"))

                for i in players:
                    if i[3] == 1:
                        bot.send_message(i[0], "Сейчас день, выберите за кого будите глосовать", reply_markup=kb)
                    else:
                        bot.send_message(i[0], "Вы выбыли из игры, ожидайте конца", reply_markup=types.ReplyKeyboardRemove())

            else:
                exiled = db.citizen_exit()

                for i in players:
                    bot.send_message(i[0], f"Выгнали {exiled}")

                # Проверяем победу сразу после дневного голосования
                winner = db.game_over()
                if winner:
                    for i in players:
                        bot.send_message(i[0], f"Игра окончена! {winner}", reply_markup=types.ReplyKeyboardRemove())
                    game_start = False
                    break

                # Обновляем список живых после голосования и делаем кнопки
                players = db.get_info()
                kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
                for i in players:
                    if i[3] == 1:
                        kb.add(types.KeyboardButton(f"/kill {i[1]}"))

                rkb = types.ReplyKeyboardRemove()
                for i in players:
                    if i[3] == 1:
                        if i[2] == "мафия":
                            bot.send_message(i[0], "Сейчас ночь, выберите за кого будите глосовать", reply_markup=kb)
                        else:
                            bot.send_message(i[0], "Сейчас ночь, вы не можете голосовать", reply_markup=rkb)
                    else:
                        bot.send_message(i[0], "Вы выбыли из игры, ожидайте конца", reply_markup=rkb)

            # Ждем 30 секунд на голосование и меняем время суток
            time.sleep(30)
            day = not day
    else:
        bot.send_message(mes.chat.id, "Не хватает игроков")


@bot.message_handler(commands=["vote"])
def vote(message):
    name = message.text[6:].strip()
    vote_yes_no = db.vote(message.from_user.id, name)
    if vote_yes_no:
        bot.send_message(message.chat.id, f"Ты проголосвал {name}")
    else:
        bot.send_message(message.chat.id, "Ты уже проголосвал")


@bot.message_handler(commands=["kill"])
def vote_mafiy(message):
    name = message.text[6:].strip()
    vote_yes_no = db.vote_maf(message.from_user.id, name)
    if vote_yes_no:
        bot.send_message(message.chat.id, f"Ты проголосвал {name}")
    else:
        bot.send_message(message.chat.id, "Ты уже проголосвал")


bot.polling(True)