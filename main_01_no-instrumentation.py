from random import randint
from flask import Flask, request

app = Flask(__name__)

@app.route("/rolldice")
def roll_dice():
    player = request.args.get('player', default=None, type=str)
    result = str(roll())
    if player:
        print("%s is rolling the dice: %s", player, result) # print does not replace %s with values automatically
    else:
        print("Anonymous player is rolling the dice: %s", result) # print does not replace %s with values automatically
    return result

def roll():
    return randint(1, 6)


if __name__ == "__main__":
    app.run(port=8080)