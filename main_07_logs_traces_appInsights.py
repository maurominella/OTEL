from monitoring_appinsights import logger  # must come before "from flask import Flask"

from random import randint

from flask import Flask, request
from opentelemetry import trace

tracer = trace.get_tracer("diceroller.tracer")

app = Flask(__name__)


@app.route("/rolldice")
def roll_dice():
    player = request.args.get("player", default="Anonymous player", type=str)
    result = roll()
    logger.info("%s is rolling the dice: %s", player, result)
    return str(result)


def roll():
    # Child span of the request span created by the Flask instrumentation
    with tracer.start_as_current_span("roll") as rollspan:
        result = randint(1, 6)
        rollspan.set_attribute("roll.value", result)
        return result


if __name__ == "__main__":
    app.run(port=8080)
