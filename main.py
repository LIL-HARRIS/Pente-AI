from pente_ai import PenteGame, choose_move
from pente_ai.gui import PenteApp


def main():
    game = PenteGame()
    app = PenteApp(game, ai_move_fn=choose_move)
    app.run()


if __name__ == "__main__":
    main()