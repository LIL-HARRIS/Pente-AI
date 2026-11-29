import tkinter as tk
import customtkinter as ctk
from .enums import Stone
from .game import PenteGame

BOARD_SIZE = 19
spacing = 650/18


# ---- Theme colors (edit these to restyle everything) ----
BG_DARK   = "#1E1E2E"   # window / frames
BG_PANEL  = "#302F42"   # label + button panels
BG_HOVER  = "#44435C"   # button hover
ACCENT    = "#F5C26B"   # title color
BOARD_BG  = "#DEB887"   # board wood color
GRID_COL  = "#5C4033"   # grid lines

class PenteApp:

    def __init__(self, game, ai_move_fn=None):
        self.game = game
        self.ai_move_fn = ai_move_fn

        self.window = tk.Tk()
        self.window.title("Pente AI")
        self.window.geometry("1000x750")
        self.window.configure(bg=BG_DARK)
        self.window.resizable(False, False)

        board_frame = tk.Frame(self.window, bg=BG_DARK)
        control_frame = tk.Frame(self.window, bg=BG_DARK,
                                highlightthickness=2,          # border width
                                highlightbackground=ACCENT,    # border color
                                highlightcolor=ACCENT)

        title = tk.Label(
            control_frame,
            text="PENTE AI",
            font=("Arial", 24, "bold"),
            bg=BG_DARK,
            fg=ACCENT
        )

        self.turn_label = ctk.CTkLabel(
            control_frame, text="White's Turn",
            font=("Arial", 14, "bold"),
            fg_color="#EDEDED", text_color=BG_DARK,
            corner_radius=18, height=56
        )

        self.white_captured_label = ctk.CTkLabel(
            control_frame, text="White Captured: 0",
            font=("Arial", 14, "bold"),
            fg_color=BG_PANEL, text_color="white",
            corner_radius=18, height=56
        )

        self.black_captured_label = ctk.CTkLabel(
            control_frame, text="Black Captured: 0",
            font=("Arial", 14, "bold"),
            fg_color=BG_PANEL, text_color="white",
            corner_radius=18, height=56
        )


        self.board = tk.Canvas(
            board_frame,
            width=650,
            height=650,
            bg=BOARD_BG,
            highlightthickness=2,
            highlightbackground="#8B5A2B"
        )


        board_frame.pack(side="left")
        control_frame.pack(side="right")
        title.pack(pady=25)
        self.turn_label.pack(pady=20, padx=15, fill="x")
        self.black_captured_label.pack(pady=10, padx=15, fill="x")
        self.white_captured_label.pack(pady=10, padx=15, fill="x")

        board_frame.configure(width=700, height=700)
        control_frame.configure(width=250, height=700)
        board_frame.pack_propagate(False)
        control_frame.pack_propagate(False)

        self.draw_grid()

        self.board.pack(padx=25, pady=25)

        self.reset_btn = ctk.CTkButton(
            control_frame, text="Reset the board", command=self.reset_board,
            font=("Arial", 12, "bold"),
            fg_color=BG_PANEL, hover_color=BG_HOVER, text_color="white",
            corner_radius=14, height=44
        )

        self.reset_btn.pack(pady=20, padx=15, fill="x")

        self.board.bind("<Button-1>",self.handle_board_click)

    def draw_grid(self):
        for i in range(19):
            self.board.create_line(0, i*spacing, 650, i*spacing, fill=GRID_COL, width=1)
            self.board.create_line(i*spacing, 0, i*spacing, 650, fill=GRID_COL, width=1)

    def run(self):
        self.window.mainloop()

    
    def handle_board_click(self, event):
        row, column = self.get_board_position(event)

        # Send the move to game logic here
        # Receive the result

        # If the move is valid:
        # draw_stone(row, column, player)
        pass


    def get_board_position(self, event):
        column = round(event.x / spacing)
        row =  round(event.y / spacing)
        return row,column

    def draw_stone(self ,row, column, player):
        x = column * spacing
        y = row * spacing
        if (player == "white"):
            self.board.create_oval(
            x-12,
            y-12,
            x+12,
            y+12,
            fill="white",
            outline="#333333",
            width = 2,
            tags="stone")
        else:
            self.board.create_oval(
            x-12,
            y-12,
            x+12,
            y+12,
            fill="black",
            outline="#333333",
            width = 2,
            tags="stone")


    def update_turn_indicator(self ,player):
        if player == "white":
            self.turn_label.configure(text="White's Turn", fg_color="#EDEDED", text_color=BG_DARK)
        elif player == "black":
            self.turn_label.configure(text="Black's Turn", fg_color="black", text_color="white")

    def update_captured_stones(self, player, count):
        if player == "white":
            self.white_captured_label.configure(text=f"White Captured: {count}")
        elif player == "black":
                self.black_captured_label.configure(text=f"Black Captured: {count}")

    def reset_board(self):
        self.board.delete("stone")

        self.update_turn_indicator("white")
        self.update_captured_stones("white", 0)
        self.update_captured_stones("black", 0)

