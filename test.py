# -*- coding: utf-8 -*-

import pyxel

class APP:
  def __init__(self):
      pyxel.init(128, 128, title="pyxel")
      
      pyxel.load('/Users/nana/game/bridge/charactor/test.pyxres')
      
      pyxel.run(self.update, self.draw)
     
  def update(self):
      pass

  def draw(self):
      pyxel.cls(10)

      pyxel.blt(50, 50, 2, 0, 72, 44, 16, 0)
      
      
APP()
