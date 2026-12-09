#!/usr/bin/env python3
"""Gera dist/trilha.svg: treinadora + dragãozinho (personagens originais em pixel art)
andando pelos quadradinhos de contribuição do GitHub.

Uso na Action:  python gen_trail.py <usuario>   (lê GITHUB_TOKEN do ambiente)
Uso local:      python gen_trail.py --demo
"""
import json, os, random, sys, urllib.request

# ---------------- sprites (cada caractere = 1 pixel) ----------------
PAL = {
    'K': '#0a1328',  # contorno
    'H': '#3a2a3f',  # cabelo
    'h': '#5a4060',  # brilho do cabelo
    'R': '#d94a4a',  # boné
    'r': '#9e2f3a',  # aba do boné
    'S': '#f2c8a0',  # pele
    'B': '#3566c4',  # jaqueta
    'L': '#7fb2ff',  # detalhe da jaqueta
    'W': '#eef5ff',  # camiseta
    'P': '#1b2f63',  # calça
    'D': '#f7b84b',  # dragão
    'd': '#d98a2b',  # sombra do dragão
    'C': '#fff0c2',  # barriga
    'Y': '#fff6dc',  # chifre
    'w': '#7fd6c8',  # asa
}

TRAINER_A = [
    "...KKKKKK.......",
    "..KRRRRRRK......",
    "..KRRRRRRRKKKK..",
    "..KHHrrrrRRRRK..",
    "..KHHHSSKSK.....",
    "..KHHHSSSSK.....",
    "...KKKKSSK......",
    "....KKBWBK......",
    "...KBLWBBBK.....",
    "...KBLBBBSK.....",
    "....KBBBBK......",
    "....KPPPPK......",
    "...KPPKKPPK.....",
    "...KPK..KPK.....",
    "..KKK....KKK....",
    "................",
]
TRAINER_B = TRAINER_A[:11] + [
    "....KPPPPK......",
    "....KPPPPK......",
    "....KPPPK.......",
    "....KKKKK.......",
    "................",
]

DRAGON_A = [
    "..........Y...",
    "........KKYK..",
    ".......KDDDDK.",
    ".......KDDKDDK",
    "..ww...KDDDDDK",
    ".KwwK.KDDDCCK.",
    "KwwwKKDDDDKK..",
    ".KKdDDDDCCK...",
    "KdDDDDDCCCK...",
    ".KdKDDDCCDK...",
    "..K.KDKKDK....",
    "....KK..KK....",
]
DRAGON_B = DRAGON_A[:10] + [
    "....KDDDDK....",
    ".....KKKK.....",
]

SCALE = 3           # cada pixel do sprite vira 3x3
CELL, GAP = 16, 4   # quadradinho de contribuição
STEP = CELL + GAP
PADX, PADY = 48, 78
LEVELS = ['#16244a', '#1f4f9a', '#2f74d0', '#59a3f5', '#9fd1ff']
STEP_TIME = 0.11    # segundos por quadradinho


def sprite_rects(rows, s=SCALE):
    out = []
    for y, row in enumerate(rows):
        x = 0
        while x < len(row):
            ch = row[x]
            if ch == '.':
                x += 1
                continue
            run = 1
            while x + run < len(row) and row[x + run] == ch:
                run += 1
            out.append(f'<rect x="{x*s}" y="{y*s}" width="{run*s}" height="{s}" fill="{PAL[ch]}"/>')
            x += run
    return ''.join(out)


def fetch(user, token):
    q = {"query": """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
        weeks{contributionDays{contributionLevel weekday}}}}}}""", "variables": {"u": user}}
    req = urllib.request.Request("https://api.github.com/graphql", data=json.dumps(q).encode(),
                                 headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"})
    data = json.load(urllib.request.urlopen(req))
    lv = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    grid = [[None] * len(weeks) for _ in range(7)]
    for c, w in enumerate(weeks):
        for d in w["contributionDays"]:
            grid[d["weekday"]][c] = lv[d["contributionLevel"]]
    return grid


def demo():
    random.seed(3)
    return [[random.choice([0, 0, 0, 1, 1, 2, 3, 4]) for _ in range(53)] for _ in range(7)]


def build(grid):
    rows, cols = 7, len(grid[0])
    W = PADX * 2 + cols * STEP - GAP
    H = PADY + rows * STEP - GAP + 40
    # caminho em zigue-zague: linha 0 da esquerda pra direita, linha 1 de volta, ...
    path = []
    for r in range(rows):
        cs = range(cols) if r % 2 == 0 else range(cols - 1, -1, -1)
        path += [(r, c) for c in cs]
    n = len(path)
    T = n * STEP_TIME
    lag = 2  # o dragão vem 2 quadradinhos atrás

    def pos(i):
        r, c = path[max(i, 0)]
        return PADX + c * STEP, PADY + r * STEP

    css = [f'.fa{{animation:fa .26s steps(1) infinite}}.fb{{animation:fb .26s steps(1) infinite}}'
           f'@keyframes fa{{50%{{opacity:0}}}}@keyframes fb{{0%{{opacity:0}}50%{{opacity:1}}}}'
           '.pass{opacity:0;animation:pass ' + f'{T:.2f}' + 's linear infinite}'
           '@keyframes pass{0%{opacity:1}2.5%{opacity:0}100%{opacity:0}}']

    def move_kf(name, offset_steps, sx, sy):
        kf = []
        for i in range(n):
            x, y = pos(i - offset_steps)
            kf.append(f'{i/n*100:.3f}%{{transform:translate({x+sx}px,{y+sy}px)}}')
        x, y = pos(n - 1 - offset_steps)
        kf.append(f'100%{{transform:translate({x+sx}px,{y+sy}px)}}')
        return f'@keyframes {name}{{' + ''.join(kf) + '}'

    def face_kf(name, offset_steps, right):
        kf = []
        for i in range(n):
            r, _ = path[max(i - offset_steps, 0)]
            vis = (r % 2 == 0) == right
            kf.append(f'{i/n*100:.3f}%{{opacity:{1 if vis else 0}}}')
        return f'@keyframes {name}{{' + ''.join(kf) + '}'

    tw = len(TRAINER_A[0]) * SCALE; th = len(TRAINER_A) * SCALE
    dw = len(DRAGON_A[0]) * SCALE; dh = len(DRAGON_A) * SCALE
    css.append(move_kf('mt', 0, (CELL - tw) // 2, CELL - th + 2))
    css.append(move_kf('md', lag, (CELL - dw) // 2, CELL - dh + 2))
    css.append(face_kf('tr', 0, True)); css.append(face_kf('tl', 0, False))
    css.append(face_kf('dr', lag, True)); css.append(face_kf('dl', lag, False))
    css.append(f'.mt{{animation:mt {T:.2f}s linear infinite}}.md{{animation:md {T:.2f}s linear infinite}}'
               f'.tr{{animation:tr {T:.2f}s steps(1) infinite}}.tl{{animation:tl {T:.2f}s steps(1) infinite}}'
               f'.dr{{animation:dr {T:.2f}s steps(1) infinite}}.dl{{animation:dl {T:.2f}s steps(1) infinite}}')

    def char(cls_move, cls_r, cls_l, A, B, w):
        a, b = sprite_rects(A), sprite_rects(B)
        frames = f'<g class="fa">{a}</g><g class="fb">{b}</g>'
        return (f'<g class="{cls_move}"><g class="{cls_r}">{frames}</g>'
                f'<g class="{cls_l}"><g transform="translate({w},0) scale(-1,1)">{frames}</g></g></g>')

    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" shape-rendering="crispEdges">',
         '<style>' + ''.join(css) + '</style>']
    # moldura pixelada no estilo do perfil
    def stepped(x, y, w, h, c, st=6, k=3):
        return ''.join(f'<rect x="{x+(k-i)*st}" y="{y+i*st}" width="{w-2*(k-i)*st}" height="{h-2*i*st}" fill="{c}"/>' for i in range(k + 1))
    s.append(stepped(0, 0, W, H, '#0a1328'))
    s.append(stepped(6, 6, W - 12, H - 12, '#2a55a8'))
    s.append(f'<rect x="18" y="18" width="{W-36}" height="{H-36}" fill="#0a1328"/>')
    # quadradinhos
    order = {p: i for i, p in enumerate(path)}
    for r in range(rows):
        for c in range(cols):
            lvl = grid[r][c]
            if lvl is None:
                continue
            x, y = PADX + c * STEP, PADY + r * STEP
            if lvl > 0:
                t = order[(r, c)] * STEP_TIME
                s.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" fill="{LEVELS[lvl]}"/>')
                s.append(f'<rect class="pass" style="animation-delay:{t:.2f}s" x="{x}" y="{y}" width="{CELL}" height="{CELL}" fill="#ffd98a"/>')
            else:
                s.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" fill="{LEVELS[0]}"/>')
    # personagens (dragão atrás, treinadora na frente)
    s.append(char('md', 'dr', 'dl', DRAGON_A, DRAGON_B, dw))
    s.append(char('mt', 'tr', 'tl', TRAINER_A, TRAINER_B, tw))
    s.append('</svg>')
    return '\n'.join(s)


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--demo':
        grid = demo()
    else:
        grid = fetch(sys.argv[1], os.environ['GITHUB_TOKEN'])
    os.makedirs('dist', exist_ok=True)
    open('dist/trilha.svg', 'w').write(build(grid))
    print('dist/trilha.svg gerado')
