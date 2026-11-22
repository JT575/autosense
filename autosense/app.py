"""Front end (a small Flask web app).

Two screens, as in the wireframes:
    screen 1  the form with the four inputs          (form.html)
    screen 2  the shortlist, or a message instead    (results.html)

It does no recommending of its own. It sends the four answers to the
Recommendation API and shows whatever comes back.
"""

import logging
import os
from urllib.parse import urlencode

from flask import Flask, render_template, request

from autosense.api import build_service

FIELDS = ("km_per_year", "size", "fuel", "yearly_limit")


def create_app(service=None):
    app = Flask(__name__)
    # The "Change my answers" link carries the answers in the web address. The
    # server's request log prints web addresses, so switch it off: the user's
    # distance and yearly limit must not end up in any log.
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    if service is None:
        # AUTOSENSE_FORCE_FAILURE=1 makes the recommender fail on purpose, to
        # demonstrate the fallback.
        forced = os.environ.get("AUTOSENSE_FORCE_FAILURE") == "1"
        service = build_service(force_recommender_failure=forced)

    @app.route("/", methods=["GET", "POST"])
    def index():
        source = request.form if request.method == "POST" else request.args
        values = {field: source.get(field, "") for field in FIELDS}

        if request.method == "GET":
            return render_template("form.html", values=values, errors={}, sizes=service.sizes)

        response = service.recommend(values)
        if response["status"] == "invalid":
            return render_template(
                "form.html", values=values, errors=response["errors"], sizes=service.sizes
            )
        return render_template(
            "results.html", values=values, response=response, back=urlencode(values)
        )

    return app
