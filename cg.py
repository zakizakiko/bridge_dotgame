import pyxel

W, H = 240, 180

# ====== スプライトシート設定 ======
IMG_BANK   = 2             # 画像バンク（0/1/2のどれにあるか）
CARD_W     = 11            # 各カードの幅
CARD_H     = 16            # 各カードの高さ
GRID_COLS  = 13            # 列数（ランク数）
GRID_ROWS  = 4             # 行数（スート数）
START_U    = 0             # シート上の開始X
START_V    = 0             # シート上の開始Y
PADDING_X  = 0             # 水平余白
PADDING_Y  = 1             # 垂直余白
COLOR_KEY  = 0             # 透過色インデックス（通常は0 = 黒）

# ランク並び（シートの左→右の順）
RANKS = ["A","K","Q","J","T","9","8","7","6","5","4","3","2"]
# スート並び（シートの上→下の順）
SUITS = ["S","H","D","C"]   # 例: S=♠, H=♥, D=♦, C=♣

def atlas_uv(suit:str, rank:str):
    col = RANKS.index(rank)
    row = SUITS.index(suit)
    u = START_U + col * (CARD_W + PADDING_X)
    v = START_V + row * (CARD_H + PADDING_Y)
    return u, v

def mouse_in_rect(x, y, w, h):
    return x <= pyxel.mouse_x <= x + w and y <= pyxel.mouse_y <= y + h

class CardView:
    def __init__(self, suit, rank, x, y):
        self.suit, self.rank = suit, rank
        self.x, self.y = x, y
        self.removed = False
        self.anim_to = None

    def contains_mouse(self):
        return mouse_in_rect(self.x, self.y, CARD_W, CARD_H)

    def update(self):
        if self.anim_to:
            tx, ty = self.anim_to
            if abs(self.x - tx) + abs(self.y - ty) < 1:
                self.x, self.y = tx, ty
                self.anim_to = None
                self.removed = True
            else:
                self.x += (tx - self.x) * 0.3
                self.y += (ty - self.y) * 0.3

    def draw(self):
        u, v = atlas_uv(self.suit, self.rank)
        pyxel.blt(int(self.x), int(self.y), IMG_BANK, u, v, CARD_W, CARD_H, COLOR_KEY)
        if self.contains_mouse() and not self.removed:
            pyxel.rectb(int(self.x)-1, int(self.y)-1, CARD_W+2, CARD_H+2, 10)

class App:
    def __init__(self):
        pyxel.init(W, H, title="Bridge - Play Demo")
        pyxel.mouse(True)
        pyxel.load("/Users/nana/game/bridge/charactor/test.pyxres")

        # 手札（簡略、実際は4人分必要）
        self.cards = []
        start_x, y, gap = 12, H - CARD_H - 8, 4
        hand = [("S","A"),("S","K"),("H","Q"),("D","J"),
                ("C","T"),("C","9"),("D","8"),("H","7")]
        x = start_x
        for s, r in hand:
            self.cards.append(CardView(s, r, x, y))
            x += CARD_W + gap

        self.table_pos = (W//2 - CARD_W//2, H//2 - CARD_H//2)
        self.table_cards = []   # 今のトリックに出たカード
        self.trick_count = {"NS":0, "EW":0}  # 獲得トリック数
        self.log = []
        pyxel.run(self.update, self.draw)

    def update(self):
        for c in self.cards:
            c.update()

        # スペースキーでカードを出す
        if pyxel.btnp(pyxel.KEY_SPACE):
            for c in reversed(self.cards):
                if not c.removed and c.anim_to is None and c.contains_mouse():
                    c.anim_to = (self.table_pos[0] + len(self.table_cards)*15,
                                 self.table_pos[1])  # 並べて置く
                    self.table_cards.append((c.suit, c.rank))
                    self.log.append(f"PLAY {c.rank}{c.suit}")
                    break

        # 4枚出たら判定（簡略版：一番左のカード勝ち）
        if len(self.table_cards) == 4:
            winner = self.table_cards[0]  # TODO: 本当はルールで判定
            self.log.append(f"Trick winner: {winner}")
            self.trick_count["NS"] += 1   # 仮でNS側に加算
            self.table_cards.clear()

        # 消えたカードを除去
        self.cards = [c for c in self.cards if not c.removed]

        if pyxel.btnp(pyxel.KEY_Q):
            pyxel.quit()

    def draw(self):
        pyxel.cls(0)
        pyxel.rectb(0, 0, W, H, 1)

        # テーブル中央
        pyxel.rectb(self.table_pos[0], self.table_pos[1], CARD_W, CARD_H, 13)

        for c in self.cards:
            c.draw()

        # ログ表示
        y = 6
        for s in self.log[-5:][::-1]:
            pyxel.text(6, y, s, 7)
            y += 7

        # トリック数表示
        pyxel.text(W-60, 6, f"NS: {self.trick_count['NS']}", 7)
        pyxel.text(W-60, 14, f"EW: {self.trick_count['EW']}", 7)

        # カーソル
        x, y = pyxel.mouse_x, pyxel.mouse_y
        pyxel.line(x, y, x+6, y, 7)
        pyxel.line(x, y, x, y+6, 7)

App()
