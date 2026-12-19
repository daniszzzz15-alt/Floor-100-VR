"""Единая палитра материалов «Этаж −100»."""
from kit import M

# ---- металл
M('steel', '#8d959c', metal=1.0, rough=0.36, wear='#dfe3e6', noise_amp=0.12)
M('dark_steel', '#3a4046', metal=0.95, rough=0.42, wear='#a0a8ae', noise_amp=0.14)
M('iron', '#4a4d52', metal=0.9, rough=0.55, wear='#9a9ea3', noise_amp=0.18)
M('chrome', '#c9ced2', metal=1.0, rough=0.12, wear='#ffffff', noise_amp=0.05)
M('brass', '#b58f3c', metal=1.0, rough=0.32, wear='#f0dc95', noise_amp=0.12)
M('copper', '#b4683c', metal=1.0, rough=0.35, wear='#f0b88a', noise_amp=0.12)
M('rust', '#8c4a27', metal=0.35, rough=0.85, wear='#b9753f', noise_amp=0.25, grime=1.6)
M('rust_dark', '#5b3320', metal=0.3, rough=0.9, wear='#8a5530', noise_amp=0.25, grime=1.6)

# ---- краска
M('yellow_paint', '#d8a21c', metal=0.35, rough=0.5, wear='#a8a8a0', noise_amp=0.16)
M('orange_paint', '#d9591c', metal=0.35, rough=0.5, wear='#aaa59a', noise_amp=0.16)
M('red_paint', '#b52a1f', metal=0.3, rough=0.5, wear='#cfcac2', noise_amp=0.14)
M('blue_paint', '#2c60b4', metal=0.3, rough=0.5, wear='#b8bcc0', noise_amp=0.14)
M('green_paint', '#3b7d46', metal=0.3, rough=0.55, wear='#b5bbb0', noise_amp=0.16)
M('teal_paint', '#2f7f84', metal=0.3, rough=0.55, wear='#b5c0be', noise_amp=0.16)
M('olive_paint', '#6b7440', metal=0.3, rough=0.6, wear='#a8a98a', noise_amp=0.16)
M('white_paint', '#e6e4dc', metal=0.25, rough=0.5, wear='#9a9a96', noise_amp=0.12)
M('grey_paint', '#7d848a', metal=0.3, rough=0.55, wear='#c5c8ca', noise_amp=0.14)
M('purple_paint', '#6a3aa8', metal=0.3, rough=0.45, wear='#c0b4d8', noise_amp=0.12)

# ---- неметаллы
M('rubber', '#1b1c1e', rough=0.9, wear='#4a4b4e', noise_amp=0.08)
M('rubber_red', '#a82a24', rough=0.85, wear='#d06a5a', noise_amp=0.10)
M('plastic_black', '#222426', rough=0.5, wear='#5a5d60', noise_amp=0.08)
M('plastic_white', '#e8e5db', rough=0.45, wear='#ffffff', noise_amp=0.10)
M('wood', '#8a5a2b', rough=0.7, wear='#c99d63', noise_amp=0.14)
M('wood_dark', '#4e3119', rough=0.75, wear='#8a6034', noise_amp=0.14)
M('bakelite', '#2a1c16', rough=0.4, wear='#6a4a3a', noise_amp=0.06)
M('ceramic', '#efece2', rough=0.25, wear='#ffffff', noise_amp=0.07)
M('cork', '#b98d58', rough=0.9, noise_amp=0.2)
M('tape', '#c9c4a0', rough=0.7, noise_amp=0.12)
M('concrete', '#6e7377', rough=0.95, wear='#9a9fa2', noise_amp=0.2, grime=1.6)
M('concrete_dark', '#43484c', rough=0.95, wear='#6e7377', noise_amp=0.2, grime=1.6)
M('tile_white', '#cfd6d4', rough=0.35, wear='#eef2f0', noise_amp=0.1)
M('tile_green', '#4c7f6f', rough=0.35, wear='#9cc0b2', noise_amp=0.1)

# ---- светящееся и прозрачное
M('emit_red', '#ff3a20', emit='#ff3a20', estr=5.0)
M('emit_orange', '#ff8a20', emit='#ff8a20', estr=5.0)
M('emit_yellow', '#ffd23a', emit='#ffd23a', estr=4.5)
M('emit_green', '#3cff7a', emit='#3cff7a', estr=4.5)
M('emit_cyan', '#3ad8ff', emit='#3ad8ff', estr=5.0)
M('emit_blue', '#4a7bff', emit='#4a7bff', estr=5.0)
M('emit_purple', '#c05aff', emit='#c05aff', estr=5.0)
M('emit_white', '#fff3d8', emit='#fff3d8', estr=6.0)
M('glass_clear', '#bfe0e8', metal=0.0, rough=0.05, alpha=0.35, noise_amp=0.02)
M('glass_amber', '#e0a040', metal=0.0, rough=0.05, alpha=0.55, noise_amp=0.02)

M('screen_dark', '#0d1c20', emit='#0c3a44', estr=0.9)
M('screen_green', '#103018', emit='#1e8a3a', estr=1.2)
M('hazard_black', '#1d1e20', rough=0.6, wear='#55575a', noise_amp=0.14)
M('floor_a', '#4d535a', metal=0.8, rough=0.55, wear='#9aa0a5', noise_amp=0.2, grime=1.5)
M('floor_b', '#3a3f45', metal=0.8, rough=0.55, wear='#8a9096', noise_amp=0.2, grime=1.5)
