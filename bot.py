import telebot
from telebot.types import BotCommand
from math import prod  # умножение списка
import sqlite3

from dotenv import load_dotenv
import os

load_dotenv()
TOKEN = os.getenv("TOKEN")

bot = telebot.TeleBot(TOKEN)
bot.set_my_commands([
    BotCommand("start", "Запуск бота"),
    BotCommand("add", "Сложение чисел"),
    BotCommand("multiple", "Умножение чисел"),
    BotCommand("divide", "Деление чисел"),
    BotCommand("sub", "Вычитание чисел"),
    BotCommand("add_task", "Добавить задачу"),
    BotCommand("list_task", "Вывести все задачи"),
    BotCommand("del_task", "Удалить задачу по номеру")
])

conn = sqlite3.connect("tasks.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id INTEGER,
    text TEXT
)
""")
conn.commit()


@bot.message_handler(commands=['start'])
def start(message):
    bot.send_message(message.chat.id, "Привет! Я твой первый бот 🚀")


@bot.message_handler(commands=['multiple'])
def multiple(message):
    numbers, error = parse(message.text)
    if error:
        bot.send_message(message.chat.id, error)
        return
    bot.send_message(message.chat.id, prod(numbers))

# a = [2, 3, 4]
# print(prod(a))


@bot.message_handler(commands=['add'])
def add(message):
    numbers, error = parse(message.text)
    if error:
        bot.send_message(message.chat.id, error)
        return
    bot.send_message(message.chat.id, sum(numbers))


@bot.message_handler(commands=['divide'])
def divide(message):
    numbers, error = parse(message.text)
    if error:
        bot.send_message(message.chat.id, error)
        return
    res = numbers[0]
    for num in numbers[1:]:
        res /= num
    bot.send_message(message.chat.id, res)


@bot.message_handler(commands=['sub'])
def sub(message):
    numbers, error = parse(message.text)
    if error:
        bot.send_message(message.chat.id, error)
        return
    res = numbers[0]
    for num in numbers[1:]:
        res -= num
    bot.send_message(message.chat.id, res)


def parse(parts):
    lines = parts.split()
    nums = []
    if len(lines) < 3:
        return None, "Вы ввели недостаточное кол-во чисел."
    for i in lines[1:]:
        try:
            num = int(i)
            nums.append(num)
        except:
            return None, "Вы ввели не число."
    return nums, None


# отсюда начинаю часть To-Do

task_dict = {}


@bot.message_handler(commands=['add_task'])
def add_task(message):
    taskfromchat, error = parse_task(message.text)
    if error:
        bot.send_message(message.chat.id, error)
        return
    add_task_db(message.chat.id, taskfromchat)
    bot.send_message(message.chat.id, "Добавил задачу✅")


@bot.message_handler(commands=['list_task'])
def list_task(message):
    cursor.execute(
        "SELECT id, text FROM tasks WHERE chat_id = ?",
        (message.chat.id, )
    )
#    tasks = [row[0] for row in cursor.fetchall()]
    tasks = cursor.fetchall()
    if not tasks:
        bot.send_message(message.chat.id, "Вы еще не добавили задачи, добавьте задачи с помощью команды add_task")
        return
    text_task = ""
#    for i, task in enumerate(tasks, start=1):
    for i, task in tasks:
        text_task += f"{i}. {task}\n"
    bot.send_message(message.chat.id, text_task)


@bot.message_handler(commands=['del_task'])
def del_task(message):
    task_id, error = parse_one_num(message.text)
    if error:
        bot.send_message(message.chat.id, error)
        return
    del_task_db(task_id, message.chat.id)
    bot.send_message(message.chat.id, "Удалил задачу✅")


@bot.message_handler(commands=['upd_task'])
def upd_task(message):
    task_id, error = parse_one_num(message.text)
    if error:
        bot.send_message(message.chat.id, error)
        return
    msg = bot.send_message(message.chat.id, "Введите новый текст задачи")
    bot.register_next_step_handler(msg,
                                   lambda message: next_task(message, task_id))


def next_task(message, task_id):
    text, error = parse_task(message.text, skip_command=False)
    if error:
        bot.send_message(message.chat.id, error)
        return
    update_task_db(task_id, message.chat.id, text)
    bot.send_message(message.chat.id, "Изменили задачу. Список задач:")
    list_task(message)


def parse_task(text, skip_command=True):
    lines = text.split()
    if skip_command:
        if len(lines) < 2:
            return None, "Вы ввели только команду, напишите задачу"
        lines = lines[1:]

    return " ".join(lines), None


def parse_one_num(line):
    lines = line.split()
    if len(lines) == 1:
        return None, "Вы ввели только команду"
    elif len(lines) == 2:
        try:
            num = int(lines[1])
            return num, None
        except:
            return None, "Вы ввели не число"
    else:
        return None, "Вы ввели несколько значений. Пожалуйста введите только одно число"


def add_task_db(chat_id, text):
    cursor.execute(
        "INSERT INTO tasks (chat_id, text) VALUES (?, ?)",
        (chat_id, text)
    )
    conn.commit()


def del_task_db(task_id, chat_id):
    cursor.execute(
        "DELETE FROM tasks WHERE id = ? AND chat_id = ?",
        (task_id, chat_id)
    )
    conn.commit()


def update_task_db(task_id, chat_id, text):
    cursor.execute(
        "UPDATE tasks SET text = ? WHERE id = ? AND chat_id = ?",
        (text, task_id, chat_id)
    )
    conn.commit()



bot.polling()
