from flask import Flask, jsonify, render_template, request

from src.engine import GameEngine


def create_app() -> Flask:
    application = Flask(__name__)
    application.config["GAME_ENGINE"] = GameEngine()

    @application.route("/")
    def index():
        return render_template("index.html")

    @application.route("/api/state")
    def api_state():
        engine = application.config["GAME_ENGINE"]
        return jsonify(engine.get_status("Battle Arena Ready!", "Factory Method"))

    @application.route("/api/attack", methods=["POST"])
    def api_attack():
        return jsonify(application.config["GAME_ENGINE"].player_attack())

    @application.route("/api/rage_attack", methods=["POST"])
    def api_rage_attack():
        return jsonify(application.config["GAME_ENGINE"].rage_attack())

    @application.route("/api/weapon", methods=["POST"])
    def api_weapon():
        data = request.get_json(silent=True) or {}
        return jsonify(application.config["GAME_ENGINE"].switch_weapon(data.get("weapon", "sword")))

    @application.route("/api/decorate", methods=["POST"])
    def api_decorate():
        data = request.get_json(silent=True) or {}
        return jsonify(application.config["GAME_ENGINE"].apply_decorator(
            data.get("buff", ""), remove=data.get("remove", False)
        ))

    @application.route("/api/enemy_attack", methods=["POST"])
    def api_enemy_attack():
        return jsonify(application.config["GAME_ENGINE"].enemy_attack())

    @application.route("/api/switch_character", methods=["POST"])
    def api_switch_character():
        data = request.get_json(silent=True) or {}
        try:
            return jsonify(application.config["GAME_ENGINE"].switch_character(data.get("role", "")))
        except ValueError as error:
            return jsonify({"error": str(error)}), 400

    @application.route("/api/reset", methods=["POST"])
    def api_reset():
        return jsonify(application.config["GAME_ENGINE"].reset())

    @application.route("/api/undo", methods=["POST"])
    def api_undo():
        return jsonify(application.config["GAME_ENGINE"].undo())

    @application.route("/api/redo", methods=["POST"])
    def api_redo():
        return jsonify(application.config["GAME_ENGINE"].redo())

    return application


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
