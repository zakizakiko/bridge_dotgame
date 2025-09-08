import pyxel
import random

W, H = 240, 180

# ====== スプライトシート設定 ======
IMG_BANK   = 2             # 画像バンク（0/1/2のどれにあるか）
CARD_W     = 10            # 各カードの幅
CARD_H     = 16            # 各カードの高さ
GRID_COLS  = 13            # 列数（ランク数）
GRID_ROWS  = 4             # 行数（スート数）
START_U    = 1             # シート上の開始X
START_V    = 0             # シート上の開始Y
PADDING_X  = 1             # 水平余白
PADDING_Y  = 1             # 垂直余白
COLOR_KEY  = 0             # 透過色インデックス（通常は0 = 黒）
BACK_U, BACK_V = 0, 72   # 裏面スプライトの位置（例）
BACK_W, BACK_H = 10, 16  # 裏面の大きさ（カードと同じ）

# ランク並び（シートの左→右の順）
RANKS = ["A","K","Q","J","T","9","8","7","6","5","4","3","2"]
# ランクの強さ（Aが最強）
RANK_STRENGTH = {r:i for i, r in enumerate(RANKS[::-1])}
# 例: {"2":0, "3":1, ..., "A":12}

# スート並び（シートの上→下の順）
SUITS = ["S","H","D","C"]   # 例: S=♠, H=♥, D=♦, C=♣
# スート優先順位（左から右に表示したい順）
SUIT_ORDER = {"S": 0, "H": 1, "D": 2, "C": 3}
# ランク強さ（Aを一番左にしたいならこう）
RANK_ORDER = {r: i for i, r in enumerate(["A","K","Q","J","T","9","8","7","6","5","4","3","2"])}
def sort_hand(cards):
    """CardView のリストをスート→ランクで並べ替える"""
    return sorted(cards, key=lambda c: (SUIT_ORDER[c.suit], RANK_ORDER[c.rank]))


def atlas_uv(suit:str, rank:str):
    col = RANKS.index(rank)
    row = SUITS.index(suit)
    u = START_U + col * (CARD_W + PADDING_X)
    v = START_V + row * (CARD_H + PADDING_Y)
    return u, v

def mouse_in_rect(x, y, w, h):
    return x <= pyxel.mouse_x <= x + w and y <= pyxel.mouse_y <= y + h

class CardView:
    def __init__(self, suit, rank, x, y, face_up=True, orientation="vertical"):
        self.suit, self.rank = suit, rank
        self.x, self.y = x, y
        self.removed = False
        self.anim_to = None
        self.face_up = face_up          # True=表, False=裏
        self.orientation = orientation  # "vertical" or "horizontal"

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
        if self.face_up:
            u, v = atlas_uv(self.suit, self.rank)
            # 表面は回転なし
            pyxel.blt(int(self.x), int(self.y),
                      IMG_BANK, u, v, CARD_W, CARD_H, COLOR_KEY,0,1)
        else:
            # 裏面（縦 or 横）※横は rotate=90 を使用
            if self.orientation == "vertical":
                pyxel.blt(int(self.x), int(self.y),
                          IMG_BANK, BACK_U, BACK_V, BACK_W, BACK_H, COLOR_KEY,
                          0, 1)      # rotate=0, scale=1
            else:  # horizontal
                pyxel.blt(int(self.x), int(self.y),
                          IMG_BANK, BACK_U, BACK_V, BACK_W, BACK_H, COLOR_KEY,
                          90, 1)     # rotate=90°, scale=1

        # 自分の手札だけホバー枠
        if self.face_up and self.contains_mouse() and not self.removed:
            pyxel.rectb(int(self.x)-1, int(self.y)-1, CARD_W+2, CARD_H+2, 10)


def decide_trick_winner(table_cards, trump=None):
    """
    table_cards: [(player, suit, rank, CardView)]
    trump: 切り札スート (例 "S")、なければ None
    """
    lead_suit = table_cards[0][1]  # 最初のカードのスート
    winning = table_cards[0]       # (player, suit, rank, card)
    for player, suit, rank, card in table_cards[1:]:
        if trump and suit == trump:
            # 相手がトランプなら勝ちやすい
            if winning[1] != trump or RANK_STRENGTH[rank] > RANK_STRENGTH[winning[2]]:
                winning = (player, suit, rank, card)
        elif suit == lead_suit and winning[1] == lead_suit:
            # リードスート同士なら強さ比較
            if RANK_STRENGTH[rank] > RANK_STRENGTH[winning[2]]:
                winning = (player, suit, rank, card)
    return winning[0]  # 勝者のプレイヤーIDを返す

def play_card(self, player, card):
    # 場に出す位置を決める
    if player == "S":
        pos = (W//2 - CARD_W//2, H//2 + 20)
    elif player == "N":
        pos = (W//2 - CARD_W//2, H//2 - CARD_H - 20)
    elif player == "W":
        pos = (W//2 - CARD_W - 20, H//2 - CARD_H//2)
    else:  # E
        pos = (W//2 + 20, H//2 - CARD_H//2)

    card.anim_to = pos
    card.face_up = True
    card.orientation = "vertical"
    self.table_cards.append((player, card.suit, card.rank, card))
    self.hands[player].remove(card)
    self.log.append(f"{player} played {card.rank}{card.suit}")

'''
def choose_ai_card(hand, table_cards, trump=None):
    if not table_cards:
        # まだ誰も出していない（リード）
        return random.choice(hand)

    lead_suit = table_cards[0][1]  # 最初のカードのスート
    # フォロー可能なカード
    follow = [c for c in hand if c.suit == lead_suit]
    if follow:
        return random.choice(follow)
    else:
        return random.choice(hand)
'''

def choose_ai_card(hand, table_cards, trump=None):
    """
    hand: List[CardView]
    table_cards: [(player, suit, rank, CardView), ...]
    """
    # リード（場が空）→ いちばん弱いカードで開始
    if not table_cards:
        return min(hand, key=lambda c: RANK_ORDER[c.rank])

    lead_suit = table_cards[0][1]

    # フォローできる？
    follow = [c for c in hand if c.suit == lead_suit]
    if follow:
        # フォロー可能 → いちばん弱いカードを出す
        return min(follow, key=lambda c: RANK_ORDER[c.rank])

    # フォロー不可 → 全体でいちばん弱いカード（捨て札）
    return min(hand, key=lambda c: RANK_ORDER[c.rank])


class App:
    def __init__(self):
        pyxel.init(W, H, title="Bridge - Dealing")
        pyxel.mouse(True)
        pyxel.load("/Users/nana/game/bridge/charactor/test.pyxres")

        self.players = ["S", "W", "N", "E"]
        self.turn = 0
        self.turn_player = self.players[self.turn]

        # --- デッキを作って配る ---
        deck = [(suit, rank) for suit in SUITS for rank in RANKS]
        random.shuffle(deck)

        self.hands = {
            "S": [],
            "W": [],
            "N": [],
            "E": []
        }
        # South（自分の手札）
        south_cards = [CardView(suit, rank, 0, 0, face_up=True, orientation="vertical")
                    for (suit, rank) in deck[0:13]]

        # 並べ替え
        south_cards = sort_hand(south_cards)

        # 横一列に配置
        start_x, y, gap = 20, H - CARD_H - 5, 4
        x = start_x
        for c in south_cards:
            c.x, c.y = x, y
            x += CARD_W + gap

        self.hands["S"] = south_cards

        # West（相手）は裏
        start_x, start_y, gap = 10, 30, 0
        for i, (suit, rank) in enumerate(deck[13:26]):
            y = start_y + i * (CARD_H//2 )
            self.hands["W"].append(CardView(suit, rank, start_x, y, face_up=False,orientation="horizontal"))

        # North（相手）は裏
        start_x, y, gap = 20, 5, 2
        for i, (suit, rank) in enumerate(deck[26:39]):
            x = start_x + i * (CARD_W + gap)
            self.hands["N"].append(CardView(suit, rank, x, y, face_up=False,orientation="vertical"))

        # East（相手）は裏
        start_x, start_y, gap = W - CARD_W - 40, 30, 4
        for i, (suit, rank) in enumerate(deck[39:52]):
            y = start_y + i * (CARD_H//2 )
            self.hands["E"].append(CardView(suit, rank, start_x, y, face_up=False,orientation="horizontal"))

        self.table_cards = []
        self.tricks = {"NS": 0, "EW": 0}
        self.log = []

        self.ai_delay = 0
        self.trick_complete = False
        self.winner = None

        pyxel.run(self.update, self.draw)
    
    def next_turn(self):
        self.turn = (self.turn + 1) % 4
        self.turn_player = self.players[self.turn]
        
    def play_card(self, player, card):
        """カードを場に出す（アニメーション移動）"""
        if player == "S":
            pos = (W//2 - CARD_W//2, H//2 + 20)
        elif player == "N":
            pos = (W//2 - CARD_W//2, H//2 - CARD_H - 20)
        elif player == "W":
            pos = (W//2 - CARD_W - 20, H//2 - CARD_H//2)
        else:  # E
            pos = (W//2 + 20, H//2 - CARD_H//2)

        card.anim_to = pos
        card.face_up = True
        self.table_cards.append((player, card.suit, card.rank, card))
        self.hands[player].remove(card)
        self.log.append(f"{player} played {card.rank}{card.suit}")

    def update(self):
        # アニメーション更新
        for plist in self.hands.values():
            for c in plist:
                c.update()
        for _,_,_, c in self.table_cards:
            c.update()

        if not self.trick_complete:
            # Southのターン
            
            if self.turn_player == "S" and not self.trick_complete:
                if pyxel.btnp(pyxel.KEY_SPACE):
                    for c in self.hands["S"]:
                        if c.contains_mouse():  # ここで South のカードかどうか確認
                            self.play_card("S", c)
                            self.next_turn()
                            break

            # 他プレイヤー
            else:
                if self.ai_delay > 0:
                    self.ai_delay -= 1
                else:
                    player = self.players[self.turn]
                    if self.hands[player]:
                        card = choose_ai_card(self.hands[player], self.table_cards, trump=None)
                        self.play_card(player, card)
                    self.next_turn()
                    if self.turn != 0:
                        self.ai_delay = 20



            # 4枚出たら「トリック完了」フラグを立てる
            if len(self.table_cards) == 4 and not self.trick_complete:
                winner = decide_trick_winner(self.table_cards, trump=None)
                self.log.append(f"Trick winner: {winner}. Press SPACE to continue")

                # チーム判定
                if winner in ("S", "N"):
                    self.tricks["NS"] += 1
                else:
                    self.tricks["EW"] += 1

                self.trick_complete = True
                self.winner = winner


        else:
            # トリック完了中
            if pyxel.btnp(pyxel.KEY_SPACE):
                self.table_cards.clear()
                # ★勝者から次トリックを開始する
                self.turn = self.players.index(self.winner)
                self.turn_player = self.players[self.turn]
                self.trick_complete = False
                # 次がAIなら少し間を置いてから出す（Southなら即操作）
                self.ai_delay = 20 if self.turn_player != "S" else 0


        if pyxel.btnp(pyxel.KEY_Q):
            pyxel.quit()

    def draw(self):
        pyxel.cls(11)
        # 手札を描画
        for plist in self.hands.values():
            for c in plist:
                c.draw()
        # 場のカードを描画
        for _,_,_, c in self.table_cards:
            c.draw()
        # トリック数表示
        pyxel.text(W-60, 6, f"NS: {self.tricks['NS']}", 7)
        pyxel.text(W-60, 14, f"EW: {self.tricks['EW']}", 7)

        
        '''
        # ログ表示
        y = 6
        for s in self.log[-5:][::-1]:
            pyxel.text(6, y, s, 7)
            y += 7
        '''

        if self.trick_complete:
            pyxel.text(20, 20, "Trick Done! SPACE to continue", 10)


App()
