import pyxel
import random

W, H = 280, 180

# ====== カード設定 ======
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


# ----- bidボタン（同じ pyxres にある想定。座標は実シートに合わせて直してください）-----
BTN_BANK = IMG_BANK  # 画像が同じバンクならそのまま。別なら番号を変えてください

# 各ボタンスプライト位置 (u, v, w, h)
SUIT_BTN = {
    "S": (  40, 96, 8, 8),  # ♠ボタン
    "H": ( 32,  96, 8, 8),  # ♥ボタン
    "D": ( 40,  88, 8, 8),  # ♦ボタン
    "C": ( 32,  88, 8, 8),  # ♣ボタン
    "NT":( 24,  96, 8, 8),  # NTボタン（No Trump）
}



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
HCP_VALUES = {"A":4, "K":3, "Q":2, "J":1}

def calc_hcp(cards):  # cards: List[CardView]
    return sum(HCP_VALUES.get(c.rank, 0) for c in cards)

def partner_of(p):
    return {"S":"N", "N":"S", "E":"W", "W":"E"}[p]

def side_of(p):
    return "NS" if p in ("N","S") else "EW"

def pick_declarer_and_dummy(decl_side, leader, hcp):
    """
    decl_side: "NS" or "EW"
    leader:    "S","W","N","E"（オープニングリーダー）
    hcp:       dict like {"S":xx, "W":.., "N":.., "E":..}
    ルール（簡易）:
      - 宣言側が NS なら South をディクレアラー、North をダミー
      - 宣言側が EW なら、オープニングリーダーの相方をダミー、もう一方をディクレアラー
        （リーダーが宣言側に居る場合は “相方がダミー／もう一方が宣言者”。居ない場合は HCP 高い方を宣言者）
    """
    if decl_side == "NS":
        return "S", "N"  # 常に人間がプレイする形に固定

    # decl_side == "EW"
    cand = ["E", "W"]
    if leader in cand:
        dummy = partner_of(leader)
        declarer = partner_of(dummy)
    else:
        declarer = max(cand, key=lambda p: hcp[p])  # HCP 高い方を宣言者
        dummy = partner_of(declarer)
    return declarer, dummy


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

class SuitButton:
    def __init__(self, label, x, y):
        self.label = label  # "S","H","D","C","NT"
        self.x = x
        self.y = y
        u, v, w, h = SUIT_BTN[label]
        self.u, self.v, self.w, self.h = u, v, w, h

    def contains_mouse(self):
        return mouse_in_rect(self.x, self.y, self.w, self.h)

    def draw(self, selected=False):
        # ボタン本体
        pyxel.blt(self.x, self.y, BTN_BANK, self.u, self.v, self.w, self.h, COLOR_KEY)
        # 選択中は枠でハイライト
        if selected:
            pyxel.rectb(self.x-1, self.y-1, self.w+2, self.h+2, 10)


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
        pos = (W//2  , H//2 + 20)
    elif player == "N":
        pos = (W//2  -20, H//2 - 20)
    elif player == "W":
        pos = (W//2 -50  , H//2)
    else:  # E
        pos = (W//2 + 35, H//2 - CARD_H//2)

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
    weak_key = lambda c: RANK_ORDER[c.rank]
    # リード（場が空）→ いちばん弱いカードで開始
    if not table_cards:
        return min(hand, key=weak_key)

    lead_suit = table_cards[0][1]

    # フォローできる？
    follow = [c for c in hand if c.suit == lead_suit]
    if follow:
        # フォロー可能 → いちばん弱いカードを出す
        return min(follow, key=weak_key)

    # フォローできない
    if trump is not None:
        trumps = [c for c in hand if c.suit == trump]
        if trumps:
            # 最弱トランプで切る（シンプル版）
            return min(trumps, key=weak_key)

    # トランプも無ければ全体最弱を捨てる
    return min(hand, key=weak_key)

HCP_VALUES = {"A":4, "K":3, "Q":2, "J":1}

def calc_hcp(cards):  # cards: List[CardView]
    return sum(HCP_VALUES.get(c.rank, 0) for c in cards)

def partner_of(p):
    return {"S":"N", "N":"S", "E":"W", "W":"E"}[p]

def left_of(p):
    order = ["S","W","N","E"]
    return order[(order.index(p)+1)%4]


class App:
    def __init__(self):
        pyxel.init(W, H, title="Bridge - Dealing")
        pyxel.mouse(True)
        pyxel.load("charactor/test.pyxres")

        self.players = ["S", "W", "N", "E"]
        self.turn = 0
        self.turn_player = self.players[self.turn]
        
        ##　==========トランプ設定=========
        self.trump = None  # ← 最初はノートランプ
        # 画面上部に横並びで配置（座標はお好みで）
        bx = 70
        by = 135
        gap = 14
        self.suit_buttons = [
            SuitButton("S", bx + 0*(gap), by),
            SuitButton("H", bx + 1*(gap), by),
            SuitButton("D", bx + 2*(gap), by),
            SuitButton("C", bx + 3*(gap), by),
            SuitButton("NT", bx + 4*(gap)+4, by),  # NT は幅が広い前提で少しずらす
        ]
        #================
        
        # --- デッキを作って配る --- 
        deck = [(suit, rank) for suit in SUITS for rank in RANKS]
        random.shuffle(deck)

        self.hands = {
            "S": [],
            "W": [],
            "N": [],
            "E": []
        }
        # --- South（自分の手札） ---
        south_cards = [CardView(suit, rank, 0, 0, face_up=True, orientation="vertical")
                    for (suit, rank) in deck[0:13]]
        south_cards = sort_hand(south_cards)   # ← ソート
        # 横一列に配置
        start_x, y, gap = 20, H - CARD_H - 5, 4
        x = start_x
        for c in south_cards:
            c.x, c.y = x, y
            x += CARD_W + gap
        self.hands["S"] = south_cards

        # --- West（相手）は裏 ---
        west_cards = [CardView(suit, rank, 0, 0, face_up=False, orientation="horizontal")
                    for (suit, rank) in deck[13:26]]
        west_cards = sort_hand(west_cards)     # ← ソート
        # 縦に配置
        start_x, start_y, gap = 10, 30, 0
        for i, c in enumerate(west_cards):
            c.x = start_x
            c.y = start_y + i * (CARD_H // 2)
        self.hands["W"] = west_cards

        # --- North（相手）は裏（ダミーになる可能性あり）---
        north_cards = [CardView(suit, rank, 0, 0, face_up=False, orientation="vertical")
                    for (suit, rank) in deck[26:39]]
        north_cards = sort_hand(north_cards)   # ← ソート
        start_x, y, gap = 20, 5, 2
        x = start_x
        for c in north_cards:
            c.x, c.y = x, y
            x += CARD_W + gap
        self.hands["N"] = north_cards

        # --- East（相手）は裏 ---
        east_cards = [CardView(suit, rank, 0, 0, face_up=False, orientation="horizontal")
                    for (suit, rank) in deck[39:52]]
        east_cards = sort_hand(east_cards)     # ← ソート
        start_x, start_y, gap = W - CARD_W - 100, 30, 4
        for i, c in enumerate(east_cards):
            c.x = start_x
            c.y = start_y + i * (CARD_H // 2)
        self.hands["E"] = east_cards
        self.table_cards = []
        self.tricks = {"NS": 0, "EW": 0}
        self.log = []

        self.ai_delay = 0
        self.trick_complete = False
        self.winner = None
        # --- 親（オープニングリーダー）を決める：ここではランダム、必要なら固定化可 ---
        self.leader = random.choice(self.players)
        self.turn = self.players.index(self.leader)
        self.turn_player = self.players[self.turn]

        # --- HCP を集計して宣言側を決定 ---
        hcp = {p: calc_hcp(self.hands[p]) for p in self.players}
        hcp_NS = hcp["N"] + hcp["S"]
        hcp_EW = hcp["E"] + hcp["W"]
        decl_side = "NS" if hcp_NS >= hcp_EW else "EW"

        # --- ディクレアラーとダミー決定 ---
        self.declarer, self.dummy = pick_declarer_and_dummy(decl_side, self.leader, hcp)

        # --- ダミーは最初から公開。1トリック目の最初のリードが出た直後に公開 ---
        self.dummy_opened = True
        self.trick_number = 0  # 0始まりでカウント
        # …配札とSouthの整列など既存処理の直後…
        self.setup_minibridge()
        self.hcp_start = {p: calc_hcp(self.hands[p]) for p in self.players}
        pyxel.run(self.update, self.draw)
    
    def setup_minibridge(self):
        # HCP集計→宣言側判定
        hcp = {p: calc_hcp(self.hands[p]) for p in self.players}
        decl_side = "NS" if (hcp["N"]+hcp["S"]) >= (hcp["E"]+hcp["W"]) else "EW"

        # ディクレアラー/ダミー決定（常に人間=Southがプレイしたい前提）
        if decl_side == "NS":
            self.declarer, self.dummy = "S", "N"
        else:
            self.declarer = "E" if hcp["E"] >= hcp["W"] else "W"
            self.dummy    = "W" if self.declarer == "E" else "E"

        # 親（オープニングリーダー）＝宣言者の左隣
        self.leader = left_of(self.declarer)
        self.turn   = self.players.index(self.leader)
        self.turn_player = self.players[self.turn]

        # ★ ダミーはここで即オープン（表・縦向き）
        for c in self.hands[self.dummy]:
            c.face_up = True
            c.orientation = "vertical"

        # ★ EWがダミーのときは4行グリッドに再配置（見やすさUP）
        if self.dummy in ("E", "W"):
            self.relayout_dummy_ew_grid(self.dummy)  # 先に渡した関数

        # フェーズ：まず切り札選択（人間ならボタン、AIなら自動）
        self.trump = None
        self.phase = "choose_trump"
        self.dummy_opened = True
        self.trick_number = 0

    
    def next_turn(self):
        self.turn = (self.turn + 1) % 4
        self.turn_player = self.players[self.turn]
        
    def play_card(self, player, card):
        first_of_trick = (len(self.table_cards) == 0)  # 出す前に判定

        # 位置決定～table 追加は今まで通り
        if player == "S":
            pos = (W//2 - CARD_W//2, H//2 + 20)
        elif player == "N":
            pos = (W//2 - CARD_W//2, H//2 - CARD_H - 20)
        elif player == "W":
            pos = (W//2 - CARD_W - 20, H//2 - CARD_H//2)
        else:
            pos = (W//2 + 20, H//2 - CARD_H//2)

        card.anim_to = pos
        card.face_up = True
        card.orientation = "vertical"
        self.table_cards.append((player, card.suit, card.rank, card))
        self.hands[player].remove(card)
        self.log.append(f"{player} played {card.rank}{card.suit}")

    def draw_hcp_mini(self, x=None, y=None):
        # 小さいボックスに変更
        box_w, box_h = 48, 36   # ← だいぶ小さくした
        if x is None: x = W - box_w - 3
        if y is None: y = 3

        # 外枠
        pyxel.rectb(x, y, box_w, box_h, 7)

        # 中央点
        cx = x + box_w // 2
        cy = y + box_h // 2

        # North（上）
        pyxel.text(cx-7, y+1, f"N{self.hcp_start['N']}", 10)
        # South（下）
        pyxel.text(cx-7, y+box_h-7, f"S{self.hcp_start['S']}", 10)
        # West（左）
        pyxel.text(x+2, cy-3, f"W{self.hcp_start['W']}", 10)
        # East（右）
        pyxel.text(x+box_w-12, cy-3, f"E{self.hcp_start['E']}", 10)


    def relayout_dummy_ew_grid(self, player):
        """
        EW がダミーになったとき専用の並べ替え:
        - 表(face_up=True)、縦向き(orientation='vertical')
        - スートごとに横並び（4行：S, H, D, C）
        - Wは左寄せ、Eは右寄せで綺麗に収める
        """
        assert player in ("E", "W")
        hand = self.hands[player]
        if not hand:
            return

        # スートでグループ化し、各行の中でランク順に並べる
        groups = {s: [] for s in SUITS}  # SUITS = ["S","H","D","C"]
        for c in hand:
            groups[c.suit].append(c)
        for s in SUITS:
            groups[s] = sorted(groups[s], key=lambda c: RANK_ORDER[c.rank])  # A,K,...,2 の弱い順など

        # 配置パラメータ（お好みで微調整可）
        col_gap = 1
        row_gap = 3
        top_margin = 40
        side_margin = 8

        # 最大列数（いちばん枚数の多いスート）を取り、全体幅を計算
        max_cols = max((len(v) for v in groups.values()), default=0)
        total_w = max(0, max_cols * (CARD_W + col_gap) - col_gap)

        # アンカー（左上）を決める：Wは左寄せ / Eは右寄せ
        x0 = side_margin if player == "W" else (W - total_w - side_margin -70)
        y0 = top_margin

        # 実配置：行=スート、列=同スート内の順位
        for row, suit in enumerate(SUITS):  # 行順：S, H, D, C
            for i, c in enumerate(groups[suit]):
                c.x = x0 + i * (CARD_W + col_gap)
                c.y = y0 + row * (CARD_H + row_gap)
                c.face_up = True
                c.orientation = "vertical"


    def update(self):
        # アニメーション更新
        for plist in self.hands.values():
            for c in plist:
                c.update()
        for _,_,_, c in self.table_cards:
            c.update()

        # --- 切り札ボタン：宣言者決定後、プレイ前（choose_trump）だけ有効 ---
        if self.phase == "choose_trump":
            # 宣言者が人間（S）の場合はクリックで設定
            if self.declarer == "S":
                if pyxel.btnp(pyxel.KEY_SPACE): 
                    for btn in self.suit_buttons:
                        if btn.contains_mouse():
                            self.trump = None if btn.label == "NT" else btn.label
                            self.log.append(f"Trump set to: {btn.label if btn.label!='NT' else 'NT'}")
                            self.phase = "play"   # → プレイ開始
                            # 宣言者の左隣（すでにself.leader）から出番開始
                            self.turn = self.players.index(self.leader)
                            self.turn_player = self.players[self.turn]
                            self.ai_delay = 20 if self.turn_player != "S" else 0
                            break
            else:
                # 宣言者がEW（AI）の場合は自動で選ぶ（最長スート、同数は♠>♥>♦>♣）
                suit_len = {s: len([c for c in self.hands[self.declarer] if c.suit==s]) for s in SUITS}
                best = max(SUITS, key=lambda s: (suit_len[s], -SUIT_ORDER[s]))
                self.trump = best if suit_len[best] >= 4 else None  # 4枚未満ならNT
                self.log.append(f"Trump set to: {self.trump if self.trump else 'NT'} (AI)")
                self.phase = "play"
                self.turn = self.players.index(self.leader)
                self.turn_player = self.players[self.turn]
                self.ai_delay = 20 if self.turn_player != "S" else 0

        #-----------------------------------------
        # フェーズがchoose_trumpの間はカードを出させない
        if self.phase != "play":
            # ここではダミーと宣言者表示やガイド文だけ出して待機
            if pyxel.btnp(pyxel.KEY_SPACE):
                pyxel.quit()
            return

        if not self.trick_complete:
            # Southのターン
            # South or Dummy(North) を人間が操作（South が declarer のとき）
            # South or Dummy(North) を人間が操作（South が declarer のとき）
            is_human_turn = (self.turn_player == "S") or (self.declarer == "S" and self.turn_player == self.dummy)

            if is_human_turn and not self.trick_complete:
                hand_key = self.turn_player  # ← 今の手番のプレイヤー ("S" または "N")
                if pyxel.btnp(pyxel.KEY_SPACE):
                    for c in self.hands[hand_key]:                # ★ ここを "S" 固定にしない
                        if c.contains_mouse():
                            # フォロー強制（場にカードがある時）
                            if self.table_cards:
                                lead_suit = self.table_cards[0][1]
                                has_follow = any(cc.suit == lead_suit for cc in self.hands[hand_key])  # ★ hand_key を見る
                                if has_follow and c.suit != lead_suit:
                                    self.log.append("You must follow suit.")
                                    break  # 何も出さない
                            # OKなら出す
                            self.play_card(hand_key, c)           # ★ "S" 固定にしない
                            self.next_turn()
                            break

            # 他プレイヤー
            else:
                if self.ai_delay > 0:
                    self.ai_delay -= 1
                else:
                    player = self.players[self.turn]
                    if self.hands[player]:
                        card = choose_ai_card(self.hands[player], self.table_cards, trump=self.trump)
                        self.play_card(player, card)
                    self.next_turn()
                    if self.turn != 0:
                        self.ai_delay = 20



            # 4枚出たら「トリック完了」フラグを立てる
            if len(self.table_cards) == 4 and not self.trick_complete:
                winner = decide_trick_winner(self.table_cards, trump=self.trump)
                self.log.append(f"Trick winner: {winner}. Press SPACE to continue")

                # チーム判定
                if winner in ("S", "N"):
                    self.tricks["NS"] += 1
                else:
                    self.tricks["EW"] += 1

                self.trick_complete = True
                self.winner = winner
                self.trick_number += 1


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
        # --- 切り札ボタン描画 ---
        for btn in self.suit_buttons:
            selected = (self.trump is None and btn.label=="NT") or (self.trump == btn.label)
            btn.draw(selected=selected)
        # --- 現在のトランプ表記 ---
        trump_text = f"TRUMP: {self.trump}" if self.trump else "TRUMP: NT"
        pyxel.text(W-80, 22, trump_text, 7)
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
        
        self.draw_hcp_mini()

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
