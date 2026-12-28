from random import randint
from flask import Flask, request
import logging

LOG_TO_FILE = False  # True: write logs to app.log; False: write them to the console

app = Flask(__name__)
logging.basicConfig(level=logging.INFO, filename="app.log" if LOG_TO_FILE else None,
                    format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)


@app.route("/rolldice")
def roll_dice():
    player = request.args.get('player', default=None, type=str)
    result = str(roll())
    if player:
        # print("%s is rolling the dice: %s", player, result)
        logger.info("%s is rolling the dice: %s", player, result)
    else:
        # print("Anonymous player is rolling the dice: %s", result)
        logger.info("Anonymous player is rolling the dice: %s", result)
    return result


def roll():
    return randint(1, 6)


if __name__ == "__main__":
    app.run(port=8080)