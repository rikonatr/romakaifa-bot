#!/usr/bin/env python3
"""
Builds 3 branded CUT-ROOM PDF lead magnets for «Дядя Рома» (@Mr_Romakaifa_Bot)
using local fonts and headless Google Chrome (--print-to-pdf).
"""
from __future__ import annotations

import subprocess
from pathlib import Path

BASE_DIR = Path("/Volumes/Бычья/Монтаж GPT")
OUT_DIR = BASE_DIR / "Инструменты" / "tg-bot" / "files"
SRC_DIR = BASE_DIR / "Инструменты" / "tg-bot" / "pdf_sources"
SRC_DIR.mkdir(parents=True, exist_ok=True)
OUT_DIR.mkdir(parents=True, exist_ok=True)

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

FONT_INTER_REG = (BASE_DIR / "Шрифты" / "Inter-Regular.ttf").as_uri()
FONT_INTER_MED = (BASE_DIR / "Шрифты" / "Inter-Medium.ttf").as_uri()
FONT_INTER_SEMI = (BASE_DIR / "Шрифты" / "Inter-SemiBold.ttf").as_uri()
FONT_INTER_BOLD = (BASE_DIR / "Шрифты" / "Inter-Bold.ttf").as_uri()
FONT_ITALIC = (BASE_DIR / "Проекты" / "Конвертер" / "edit_3m_v4" / "hf_v4" / "assets" / "italic.ttf").as_uri()
FONT_MONO = (BASE_DIR / "Шрифты" / "GoogleFonts" / "clean-minimal" / "IBMPlexMono-Medium.ttf").as_uri()

SHARED_CSS = f"""
@font-face {{
  font-family: 'InterLocal';
  src: url('{FONT_INTER_REG}') format('truetype');
  font-weight: 400;
  font-style: normal;
}}
@font-face {{
  font-family: 'InterLocal';
  src: url('{FONT_INTER_MED}') format('truetype');
  font-weight: 500;
  font-style: normal;
}}
@font-face {{
  font-family: 'InterLocal';
  src: url('{FONT_INTER_SEMI}') format('truetype');
  font-weight: 600;
  font-style: normal;
}}
@font-face {{
  font-family: 'InterLocal';
  src: url('{FONT_INTER_BOLD}') format('truetype');
  font-weight: 700;
  font-style: normal;
}}
@font-face {{
  font-family: 'EditorialItalic';
  src: url('{FONT_ITALIC}') format('truetype');
  font-weight: 400;
  font-style: italic;
}}
@font-face {{
  font-family: 'MonoLocal';
  src: url('{FONT_MONO}') format('truetype');
  font-weight: 500;
  font-style: normal;
}}

@page {{
  size: A4 portrait;
  margin: 0;
}}

* {{
  box-sizing: border-box;
  margin: 0;
  padding: 0;
  -webkit-print-color-adjust: exact !important;
  print-color-adjust: exact !important;
}}

:root {{
  --bg: #080808;
  --card: #131110;
  --card-2: #191513;
  --accent: #ff683d;
  --peach: #ff9e69;
  --ink: #f9f5ed;
  --muted: #b4aca6;
  --dim: #7c746e;
  --line: #2d2622;
  --line-warm: #47352c;
  --cream: #fff6eb;
}}

html, body {{
  background: var(--bg);
  color: var(--ink);
  font-family: 'InterLocal', -apple-system, BlinkMacSystemFont, sans-serif;
  font-size: 10.2pt;
  line-height: 1.46;
}}

.page {{
  width: 210mm;
  height: 297mm;
  padding: 13mm 14mm 12mm;
  position: relative;
  overflow: hidden;
  page-break-after: always;
  background: var(--bg);
  display: flex;
  flex-direction: column;
}}
.page:last-child {{
  page-break-after: auto;
}}
.page.hero-page {{
  background:
    radial-gradient(ellipse 95% 36% at 50% -4%, rgba(255, 104, 61, 0.25) 0%, rgba(120, 30, 14, 0.16) 42%, transparent 74%),
    var(--bg);
}}

/* Header meta bar */
.topbar {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 11px;
}}
.badge {{
  display: inline-flex;
  align-items: center;
  gap: 7px;
  background: rgba(255, 104, 61, 0.13);
  border: 1px solid rgba(255, 104, 61, 0.36);
  color: var(--peach);
  font-family: 'MonoLocal', monospace;
  font-size: 7.8pt;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  padding: 4px 10px;
  border-radius: 99px;
}}
.spark {{
  width: 6.5px;
  height: 6.5px;
  border-radius: 50%;
  background: var(--accent);
  box-shadow: 0 0 8px var(--accent);
}}
.brand-mark {{
  font-family: 'MonoLocal', monospace;
  font-size: 7.8pt;
  color: var(--dim);
  letter-spacing: 0.05em;
  text-transform: uppercase;
}}

/* Hero title */
h1 {{
  font-weight: 700;
  font-size: 27pt;
  line-height: 1.03;
  letter-spacing: -0.045em;
  color: var(--ink);
  margin-bottom: 8px;
}}
h1 em, h2 em {{
  font-family: 'EditorialItalic', Georgia, serif;
  font-style: italic;
  font-weight: 400;
  color: var(--peach);
  letter-spacing: -0.02em;
  font-size: 1.12em;
  padding-right: 2px;
}}
.lead {{
  font-size: 10pt;
  color: var(--muted);
  line-height: 1.48;
  margin-bottom: 12px;
  max-width: 96%;
}}
.lead code, .step-desc code, .note code, .check-text code {{
  font-family: 'MonoLocal', monospace;
  font-size: 8.8pt;
  color: var(--peach);
  background: rgba(255, 104, 61, 0.12);
  padding: 1px 5px;
  border-radius: 5px;
}}

/* Roadmap pills */
.roadmap {{
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  padding: 9px 0 12px;
  margin-bottom: 12px;
  border-top: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
}}
.rm-item {{
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 8.3pt;
  color: var(--muted);
  background: var(--card);
  border: 1px solid var(--line);
  padding: 3px 8px 3px 4px;
  border-radius: 99px;
}}
.rm-num {{
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 17px;
  height: 17px;
  border-radius: 50%;
  background: var(--accent);
  color: #190a04;
  font-family: 'MonoLocal', monospace;
  font-size: 7.4pt;
  font-weight: 700;
}}
.rm-num.dark {{
  background: #2b2420;
  color: var(--ink);
}}

/* Section title */
h2 {{
  font-weight: 700;
  font-size: 15pt;
  letter-spacing: -0.03em;
  color: var(--ink);
  margin-bottom: 3px;
}}
.sub {{
  font-size: 9pt;
  color: var(--dim);
  margin-bottom: 10px;
}}

/* Checklist items */
.checklist {{
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 7px;
  margin-bottom: 12px;
}}
.checklist li {{
  display: flex;
  align-items: flex-start;
  gap: 9px;
  font-size: 9.4pt;
  color: #d7cfc9;
  line-height: 1.42;
}}
.box {{
  width: 14px;
  height: 14px;
  min-width: 14px;
  margin-top: 2px;
  border-radius: 4px;
  border: 1.4px solid #59463c;
  background: #171311;
}}
.checklist li strong {{
  color: var(--ink);
  font-weight: 600;
}}

/* Two-column callouts */
.grid-2 {{
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
  margin-top: 6px;
}}
.callout {{
  border-radius: 14px;
  padding: 12px 13px;
  border: 1px solid var(--line-warm);
  background: var(--card);
}}
.callout.warn {{
  background: linear-gradient(155deg, rgba(255, 104, 61, 0.14) 0%, rgba(25, 18, 14, 0.96) 70%);
  border-color: rgba(255, 104, 61, 0.42);
}}
.callout.safe {{
  background: linear-gradient(155deg, rgba(255, 246, 235, 0.06) 0%, rgba(19, 17, 16, 0.98) 70%);
  border-color: var(--line-warm);
}}
.callout-tag {{
  font-family: 'MonoLocal', monospace;
  font-size: 7.4pt;
  letter-spacing: 0.07em;
  text-transform: uppercase;
  color: var(--accent);
  margin-bottom: 5px;
}}
.callout.safe .callout-tag {{
  color: var(--peach);
}}
.callout-title {{
  font-size: 11.5pt;
  font-weight: 700;
  color: var(--ink);
  letter-spacing: -0.02em;
  margin-bottom: 5px;
}}
.callout p, .callout li {{
  font-size: 8.8pt;
  color: #cfc6c0;
  line-height: 1.44;
}}
.callout ol, .callout ul {{
  padding-left: 15px;
  display: flex;
  flex-direction: column;
  gap: 5px;
}}

/* Step cards */
.step-card {{
  background: var(--card);
  border: 1px solid var(--line);
  border-radius: 16px;
  padding: 12px 14px;
  margin-bottom: 10px;
}}
.step-head {{
  display: flex;
  align-items: flex-start;
  gap: 10px;
  margin-bottom: 8px;
}}
.step-num {{
  width: 24px;
  height: 24px;
  min-width: 24px;
  border-radius: 50%;
  background: var(--accent);
  color: #1a0b04;
  font-family: 'MonoLocal', monospace;
  font-size: 10pt;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-top: 1px;
}}
.step-num.inf {{
  background: var(--cream);
  color: #160e0b;
  font-size: 12pt;
}}
.step-title {{
  font-size: 12pt;
  font-weight: 700;
  letter-spacing: -0.025em;
  color: var(--ink);
  margin-bottom: 2px;
}}
.step-desc {{
  font-size: 8.9pt;
  color: var(--muted);
  line-height: 1.4;
}}

/* Prompt box */
.prompt-box {{
  background: #1a1512;
  border: 1px solid var(--line-warm);
  border-left: 3px solid var(--accent);
  border-radius: 10px;
  padding: 9px 11px;
  margin: 7px 0;
}}
.prompt-label {{
  font-family: 'MonoLocal', monospace;
  font-size: 7.2pt;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--peach);
  margin-bottom: 4px;
}}
.prompt-text {{
  font-size: 9pt;
  color: var(--ink);
  line-height: 1.44;
  white-space: pre-wrap;
}}
.prompt-text.mono {{
  font-family: 'MonoLocal', monospace;
  font-size: 8.3pt;
  line-height: 1.48;
  color: #f4e8de;
}}
.var {{
  color: var(--peach);
  font-weight: 600;
}}

.note {{
  font-size: 8.7pt;
  color: var(--muted);
  line-height: 1.42;
  margin: 5px 0 7px;
}}
.note strong {{
  color: var(--ink);
}}

.mini-checks {{
  display: flex;
  flex-direction: column;
  gap: 5px;
  margin-top: 7px;
  padding-top: 7px;
  border-top: 1px solid #241f1c;
}}
.mini-check {{
  display: flex;
  align-items: flex-start;
  gap: 8px;
  font-size: 8.8pt;
  color: #cfc7c1;
}}

/* Tip box inside card */
.tip-box {{
  background: #100e0d;
  border: 1px dashed var(--line-warm);
  border-radius: 10px;
  padding: 8px 11px;
  margin-top: 7px;
  font-size: 8.6pt;
  color: var(--muted);
  line-height: 1.42;
}}
.tip-box strong {{
  color: var(--ink);
}}

/* Table */
.tbl {{
  width: 100%;
  border-collapse: collapse;
  margin: 7px 0;
  font-size: 8.6pt;
}}
.tbl th {{
  text-align: left;
  font-family: 'MonoLocal', monospace;
  font-size: 7.3pt;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--peach);
  padding: 6px 8px;
  border-bottom: 1px solid var(--line-warm);
}}
.tbl td {{
  padding: 6px 8px;
  border-bottom: 1px solid #211c19;
  color: #d8d0ca;
  vertical-align: top;
}}
.tbl td strong {{
  color: var(--ink);
}}

/* CTA Banner */
.cta-banner {{
  margin-top: auto;
  border-radius: 18px;
  padding: 15px 17px;
  background:
    radial-gradient(ellipse 85% 90% at 12% 110%, rgba(255, 130, 50, 0.34) 0%, rgba(243, 65, 12, 0.22) 45%, rgba(25, 16, 12, 0.95) 85%),
    #16100d;
  border: 1px solid rgba(255, 104, 61, 0.5);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
}}
.cta-copy h3 {{
  font-size: 13pt;
  font-weight: 700;
  letter-spacing: -0.025em;
  color: var(--ink);
  margin-bottom: 4px;
}}
.cta-copy p {{
  font-size: 8.8pt;
  color: #e4d8cf;
  line-height: 1.42;
}}
.cta-btn {{
  display: inline-block;
  white-space: nowrap;
  background: var(--cream);
  color: #160e0b;
  font-weight: 700;
  font-size: 9.2pt;
  text-decoration: none;
  padding: 10px 16px;
  border-radius: 99px;
  letter-spacing: -0.015em;
}}

/* Page footer */
.footer {{
  margin-top: 9px;
  padding-top: 7px;
  border-top: 1px solid #211c19;
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-family: 'MonoLocal', monospace;
  font-size: 7.4pt;
  color: var(--dim);
}}
.footer a {{
  color: var(--peach);
  text-decoration: none;
}}
"""


def wrap_html(title: str, body: str) -> str:
    return f"""<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8" />
  <title>{title}</title>
  <style>{SHARED_CSS}</style>
</head>
<body>
{body}
</body>
</html>
"""


# =====================================================================
# PDF 1: Базовая инструкция для ИИ-агента и автоматизации монтажа (4 стр)
# =====================================================================
PDF1_BODY = """
<!-- PAGE 1 -->
<section class="page hero-page">
  <div class="topbar">
    <div class="badge"><span class="spark"></span> Чек-лист · Дядя Рома</div>
    <div class="brand-mark">dydya-roma.ru · @kaifasquad</div>
  </div>

  <h1>Первый ролик,<br/>смонтированный <em>ИИ-агентом</em></h1>
  <p class="lead">
    Базовая инструкция и готовые запросы для автоматизации монтажа в <strong>Claude Code</strong>, <strong>ChatGPT Codex (GPT-6.3 Astra)</strong> или <strong>Gemini (Antigravity)</strong>. Иди сверху вниз, копируй запросы целиком, а в <code>{фигурных скобках}</code> подставь своё.
  </p>

  <div class="roadmap">
    <span class="rm-item"><span class="rm-num dark">0</span> Подготовка</span>
    <span class="rm-item"><span class="rm-num">1</span> Память AGENTS.md</span>
    <span class="rm-item"><span class="rm-num">2</span> Карта ролика</span>
    <span class="rm-item"><span class="rm-num">3</span> Отбор дублей</span>
    <span class="rm-item"><span class="rm-num">4</span> Нарезка + XML</span>
    <span class="rm-item"><span class="rm-num">5</span> Стиль и графика</span>
    <span class="rm-item"><span class="rm-num">6</span> Сборка</span>
    <span class="rm-item"><span class="rm-num dark">∞</span> Доводка</span>
  </div>

  <h2>Подготовка</h2>
  <p class="sub">Шесть шагов до первого запроса — без них агент будет выдавать «нейрослоп»</p>

  <ul class="checklist">
    <li><span class="box"></span><div><strong>Выбери локального ИИ-агента с доступом к файлам.</strong> Подойдут <strong>Antigravity (Gemini)</strong>, <strong>ChatGPT Codex (GPT-6.3 Astra)</strong> или <strong>Claude Code</strong>. Обычный чат в браузере не умеет резать тяжёлое видео на диске.</div></li>
    <li><span class="box"></span><div><strong>Выстави средний или высокий уровень рассуждений.</strong> На лёгком режиме агент экономит шаги и вместо нормальной графики лепит примитивные плашки.</div></li>
    <li><span class="box"></span><div><strong>Создай отдельную рабочую папку</strong> (например, <code>Монтаж_ИИ/</code>) и положи туда <strong>копию</strong> исходного видео. Оригинал всегда храни в другом месте.</div></li>
    <li><span class="box"></span><div><strong>Открой эту папку внутри агента.</strong> Агент будет читать инструкции и запускать команды <code>ffmpeg</code> прямо в твоей папке на компьютере.</div></li>
    <li><span class="box"></span><div><strong>Проверь, что установлен FFmpeg</strong> (а для моушен-графики — Remotion и HyperFrames, см. отдельный гайд в боте). Если чего-то нет — просто попроси агента проверить и установить.</div></li>
    <li><span class="box"></span><div><strong>Закинь в папку один из готовых паков стиля</strong> (например, <code>02 — Журнальный минимализм</code> или <code>04 — Инди-коллаж</code> — лежат рядом в боте), чтобы не придумывать визуал с нуля.</div></li>
  </ul>

  <div class="grid-2">
    <div class="callout warn">
      <div class="callout-tag">Не пиши никогда</div>
      <div class="callout-title">«Смонтируй красиво»</div>
      <p>Нейросеть не знает, что для тебя «красиво», и сделает шаблонный нейрослоп. Разбивай монтаж на 6 коротких шагов: <strong>один запрос — одна конкретная задача</strong>.</p>
    </div>
    <div class="callout safe">
      <div class="callout-tag">Две страховки</div>
      <ol>
        <li><strong>Всегда работай с копией исходника.</strong> Оригинал в отдельной папке — агент не сможет случайно перезаписать файл.</li>
        <li><strong>Фраза «Ничего не режь» на шаге карты.</strong> Сначала таблица с таймкодами, потом нарезка — так агент не пропустит дубли.</li>
      </ol>
    </div>
  </div>

  <div class="footer">
    <span>Дядя Рома · Базовая инструкция ИИ-агента</span>
    <span>Стр. 1 / 4</span>
  </div>
</section>

<!-- PAGE 2 -->
<section class="page">
  <div class="topbar">
    <div class="badge"><span class="spark"></span> Шаги 1–3 · Память, карта и отбор дублей</div>
    <div class="brand-mark">@Mr_Romakaifa_Bot</div>
  </div>

  <div class="step-card">
    <div class="step-head">
      <div class="step-num">1</div>
      <div>
        <div class="step-title">Создай файл памяти <code>AGENTS.md</code></div>
        <div class="step-desc">Главная причина, почему у одних агент монтирует круто, а у других каждый раз «забывает» всё — наличие файла правил в корне папки.</div>
      </div>
    </div>
    <div class="prompt-box">
      <div class="prompt-label">Запрос 1 · Скопируй агенту один раз при старте папки</div>
      <div class="prompt-text">Создай в корне этой папки файл AGENTS.md и запиши туда мои базовые правила монтажа:
1. Оригиналы видео никогда не перезаписывай — все рендеры клади в папку renders/.
2. Темп речи: плотный YouTube-ритм, паузы длиннее 0.35 сек вырезай, но дыхание внутри фраз не режь.
3. Из повторных дублей оставляй самый живой и чистый (обычно последний удачный), фальстарты убирай.
4. Перед объявлением готовности проверяй результат через ffprobe (синхрон звука) и показывай мне 3–5 ключевых кадров.
5. Все мои новые правки и предпочтения сразу дописывай в AGENTS.md.</div>
    </div>
    <div class="mini-checks">
      <div class="mini-check"><span class="box"></span><span>В корне папки появился файл <code>AGENTS.md</code> — теперь агент помнит твой стиль в каждом новом чате.</span></div>
    </div>
  </div>

  <div class="step-card">
    <div class="step-head">
      <div class="step-num">2</div>
      <div>
        <div class="step-title">Отдай запись и собери карту нарезки</div>
        <div class="step-desc">Хороший монтажёр сначала отсматривает материал с блокнотом, а ножницы берёт потом. С агентом работает ровно то же правило.</div>
      </div>
    </div>
    <div class="prompt-box">
      <div class="prompt-label">Запрос 2 · Карта и расшифровка (ничего не режем)</div>
      <div class="prompt-text">Исходник лежит тут: <span class="var">{путь к файлу, на Mac скопируй через Option+Cmd+C}</span>.
Ничего не режь. Сделай полную расшифровку с точными таймкодами (до десятых секунды) и составь таблицу: где я говорю по делу, где молчу дольше 0.5 сек, где запинаюсь или начинаю фразу заново. Сохрани таблицу в файл map.md.</div>
    </div>
    <p class="note"><strong>Лайфхак:</strong> если исходник тяжелее 2 ГБ, попроси сначала сделать лёгкую прокси-копию <code>720p</code> для просмотра, но резать строго оригинал.</p>
    <div class="mini-checks">
      <div class="mini-check"><span class="box"></span><span>Пробежал таблицу глазами — таймкоды и смысловые блоки на месте.</span></div>
    </div>
  </div>

  <div class="step-card">
    <div class="step-head">
      <div class="step-num">3</div>
      <div>
        <div class="step-title">Отбери лучшие дубли</div>
        <div class="step-desc">Часто одну мысль проговариваешь 2–3 раза. Последний дубль не всегда самый живой — пусть агент покажет варианты.</div>
      </div>
    </div>
    <div class="prompt-box">
      <div class="prompt-label">Запрос 3 · Выбор дублей</div>
      <div class="prompt-text">Найди в map.md все места, где я повторяю одну и ту же мысль несколько раз. Выпиши варианты, выбери лучший дубль по чистоте речи, энергии и отсутствию сбивок — и коротко объясни, почему оставил именно его. Пока ничего не режь, жду моего «ок».</div>
    </div>
    <div class="mini-checks">
      <div class="mini-check"><span class="box"></span><span>Проверил выбор агента: если не согласен с дублем — просто написал номер нужного варианта.</span></div>
    </div>
  </div>

  <div class="footer">
    <span>Дядя Рома · Базовая инструкция ИИ-агента</span>
    <span>Стр. 2 / 4</span>
  </div>
</section>

<!-- PAGE 3 -->
<section class="page">
  <div class="topbar">
    <div class="badge"><span class="spark"></span> Шаги 4–5 · Черновая нарезка и готовый стиль</div>
    <div class="brand-mark">@Mr_Romakaifa_Bot</div>
  </div>

  <div class="step-card">
    <div class="step-head">
      <div class="step-num">4</div>
      <div>
        <div class="step-title">Порежь кодом + сделай проект для монтажки</div>
        <div class="step-desc">Агент режет видео командами FFmpeg и параллельно собирает XML-проект, чтобы ты мог за 2 минуты подправить любую склейку руками.</div>
      </div>
    </div>
    <div class="prompt-box">
      <div class="prompt-label">Запрос 4 · Черновая нарезка</div>
      <div class="prompt-text">Порежь оригинал по утверждённой карте кодом (FFmpeg). Между фразами склейка плотно встык, микропаузы внутри фраз до 0.35 сек оставь. Лишние дубли убери целиком.
Сохрани результат как renders/rough_cut.mp4 и сделай рядом проект для <span class="var">{Final Cut / Premiere / DaVinci}</span> (.fcpxml / .xml).</div>
    </div>
    <div class="prompt-box">
      <div class="prompt-label">Сразу следом · Самопроверка склеек</div>
      <div class="prompt-text">Проверь renders/rough_cut.mp4: синхронны ли видео и аудио (ffprobe), нет ли обрезанных концовок слов и провалов звука на стыках. Что найдёшь — исправь и отчитайся.</div>
    </div>
    <div class="mini-checks">
      <div class="mini-check"><span class="box"></span><span>Появился <code>renders/rough_cut.mp4</code>, оригинал рядом не тронут.</span></div>
      <div class="mini-check"><span class="box"></span><span>Быстро прощёлкал стыки — дубли действительно исчезли.</span></div>
    </div>
  </div>

  <div class="step-card">
    <div class="step-head">
      <div class="step-num">5</div>
      <div>
        <div class="step-title">Подключи готовый стиль и графику</div>
        <div class="step-desc">Вместо долгих объяснений словами отдай агенту готовый пак стиля (шрифты + код сцен + субтитры) или покажи референс.</div>
      </div>
    </div>
    <div class="prompt-box">
      <div class="prompt-label">Вариант А · Через мои готовые паки стилей (из бота)</div>
      <div class="prompt-text">Смонтируй ролик renders/rough_cut.mp4 строго по файлу ИНСТРУКЦИЯ.md из папки <span class="var">{02 — Журнальный минимализм — ПАК или 04 — Инди-коллаж — ПАК}</span>. Используй шрифты и шаблоны из этой папки. Сначала сделай тестовые 3–5 кадров вставок, покажи мне на согласование — и только потом рендери целиком.</div>
    </div>
    <div class="prompt-box">
      <div class="prompt-label">Вариант Б · Точечная вставка под конкретную фразу</div>
      <div class="prompt-text">На фразе «<span class="var">{фраза из ролика}</span>» нужна вставка на 4–5 сек: <span class="var">{что показать — цифра, схема из 3 шагов, скрин}</span>. Собери её кодом в 1920×1080 (или 1080×1920 для Reels), тёмный фон, акцентный цвет <span class="var">{#ff683d}</span>. Сначала покажи 3 кадра (начало / середина / финал), потом рендери.</div>
    </div>
    <div class="tip-box">
      <strong>Что лежит в приложенных паках:</strong> <code>02 — Журнальный минимализм</code> (воздушные субтитры, заголовок за головой, blueprint-эффект) и <code>04 — Инди-коллаж</code> (бумажные вырезки, рукописные акценты, шрифты с кириллицей). Просто распакуй архив рядом с исходником.
    </div>
  </div>

  <div class="footer">
    <span>Дядя Рома · Базовая инструкция ИИ-агента</span>
    <span>Стр. 3 / 4</span>
  </div>
</section>

<!-- PAGE 4 -->
<section class="page">
  <div class="topbar">
    <div class="badge"><span class="spark"></span> Шаг 6, доводка и выбор нейросети</div>
    <div class="brand-mark">@Mr_Romakaifa_Bot</div>
  </div>

  <div class="step-card">
    <div class="step-head">
      <div class="step-num">6</div>
      <div>
        <div class="step-title">Финальная сборка, субтитры и музыка</div>
        <div class="step-desc">Соединяем чистую нарезку, утверждённую графику, аккуратные субтитры и тихую фоновую музыку в готовый файл под загрузку.</div>
      </div>
    </div>
    <div class="prompt-box">
      <div class="prompt-label">Запрос 6 · Финальный рендер</div>
      <div class="prompt-text">Поставь утверждённые вставки ровно под фразы. Добавь аккуратные субтитры (белый текст без жирной обводки, числа цифрами, без перекрытия лица). Подложи фоновую музыку из <span class="var">{путь к треку}</span> на уровне −32…−36 dB, чтобы голос оставался главным. Собери финальный H.264 MP4 в 1080p (bt709, 30 fps) в renders/final.mp4.</div>
    </div>
    <div class="mini-checks">
      <div class="mini-check"><span class="box"></span><span><code>renders/final.mp4</code> открывается в QuickTime / плеере, цвета не «поплыли», звук не хрипит.</span></div>
    </div>
  </div>

  <div class="step-card">
    <div class="step-head">
      <div class="step-num inf">∞</div>
      <div>
        <div class="step-title">Доводка по кадрам (как убрать 90% косяков)</div>
        <div class="step-desc">Ни один агент не делает идеал с первой итерации — сила в том, что ты правишь словами за 30 секунд.</div>
      </div>
    </div>
    <div class="prompt-box">
      <div class="prompt-label">Запрос на полировку</div>
      <div class="prompt-text">Извлеки контакт-лист из 16 кадров renders/final.mp4 и проверь сам: нет ли наездов текста на края кадра, перекрытия лица или пустых чёрных кадров. Исправь всё, что найдёшь, и пересобери только изменённые куски.</div>
    </div>
  </div>

  <div class="step-card" style="padding: 11px 14px;">
    <div class="step-title" style="margin-bottom: 6px;">Какого агента выбрать прямо сейчас?</div>
    <table class="tbl">
      <thead>
        <tr>
          <th style="width: 24%;">Агент</th>
          <th style="width: 38%;">В чём сильнее всего</th>
          <th style="width: 38%;">На что обратить внимание</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td><strong>Antigravity (Gemini)</strong></td>
          <td>Отличный визуал, стабильная работа с файлами и медиа, без банов.</td>
          <td>Идеален как основной рабочий центр для контента и монтажа.</td>
        </tr>
        <tr>
          <td><strong>Codex (GPT-6.3 Astra)</strong></td>
          <td>Режим долгой работы (24 ч), сильный код, 3D-сцены и сайты.</td>
          <td>Всегда держи правила в <code>AGENTS.md</code>, чтобы не терял контекст.</td>
        </tr>
        <tr>
          <td><strong>Claude Code</strong></td>
          <td>Очень чисто пишет тексты и сценарии, аккуратный монтаж.</td>
          <td>Частые блокировки аккаунтов из ограниченных регионов.</td>
        </tr>
      </tbody>
    </table>
  </div>

  <div class="cta-banner">
    <div class="cta-copy">
      <h3>Хочешь собрать полноценного ИИ-агента за 1 вечер?</h3>
      <p>Один смонтированный ролик денег не приносит — приносит система. В закрытом уроке я показал всю свою связку целиком: память, монтаж, превью, автоупаковка и клиенты.</p>
    </div>
    <a class="cta-btn" href="https://t.me/Mr_Romakaifa_Bot?start=urok__pdf_agent">Смотреть урок →</a>
  </div>

  <div class="footer">
    <span>Собрал Дядя Рома · <a href="https://t.me/kaifasquad">@kaifasquad</a></span>
    <span>Стр. 4 / 4</span>
  </div>
</section>
"""


# =====================================================================
# PDF 2: Гайд по установке Remotion и HyperFrames (3 стр)
# =====================================================================
PDF2_BODY = """
<!-- PAGE 1 -->
<section class="page hero-page">
  <div class="topbar">
    <div class="badge"><span class="spark"></span> Технический гайд · Дядя Рома</div>
    <div class="brand-mark">dydya-roma.ru · @kaifasquad</div>
  </div>

  <h1>Установка <em>Remotion</em><br/>и <em>HyperFrames</em></h1>
  <p class="lead">
    Два главных движка, благодаря которым ИИ-агент рисует моушен-графику, 3D-вставки и чистые субтитры кодом — без After Effects. Ставится за <strong>10 минут</strong>, писать код руками не придётся.
  </p>

  <div class="roadmap">
    <span class="rm-item"><span class="rm-num dark">0</span> База (Node + FFmpeg)</span>
    <span class="rm-item"><span class="rm-num">1</span> Remotion</span>
    <span class="rm-item"><span class="rm-num">2</span> HyperFrames</span>
    <span class="rm-item"><span class="rm-num">3</span> Прописать в AGENTS.md</span>
    <span class="rm-item"><span class="rm-num dark">✓</span> Первый тест</span>
  </div>

  <h2>Зачем нужны оба инструмента?</h2>
  <p class="sub">Их не нужно выбирать «или-или» — в связке они закрывают 100% графики в ролике</p>

  <div class="grid-2" style="margin-bottom: 12px;">
    <div class="callout safe">
      <div class="callout-tag">Движок 01 · Поверх камеры</div>
      <div class="callout-title">Remotion (React → видео)</div>
      <p>Идеален для <strong>прозрачных слоёв (ProRes 4444 RGBA)</strong> поверх говорящей головы: кинетические субтитры, боковые плашки, счётчики, титры, всплывающие подсказки.</p>
    </div>
    <div class="callout warn">
      <div class="callout-tag">Движок 02 · Полноэкранные сцены</div>
      <div class="callout-title">HyperFrames (HTML/CSS/GSAP → видео)</div>
      <p>Идеален для <strong>полноэкранной графики и 3D-вставок</strong>: газетные вырезки с маркером, 3D-скроллы сайтов и каналов, схемы, диаграммы, карточки офферов и презентации.</p>
    </div>
  </div>

  <div class="step-card">
    <div class="step-head">
      <div class="step-num" style="background: #2b2420; color: var(--ink);">0</div>
      <div>
        <div class="step-title">Установи базу: Node.js, pnpm и FFmpeg</div>
        <div class="step-desc">Самый простой способ — вообще не гуглить установщики, а отправить этот запрос своему ИИ-агенту в рабочей папке.</div>
      </div>
    </div>
    <div class="prompt-box">
      <div class="prompt-label">Запрос 0 · Проверка и установка базы через агента</div>
      <div class="prompt-text">Проверь, установлены ли у меня на компьютере Node.js (версия 20+), pnpm и FFmpeg.
Если чего-то не хватает — установи сам (на Mac через Homebrew, на Windows через winget) и покажи версии всех трёх инструментов.</div>
    </div>
    <p class="note"><strong>Если ставишь руками на Mac:</strong> открой Терминал и выполни <code>brew install node ffmpeg && npm i -g pnpm</code>. На Windows скачай Node.js LTS с <code>nodejs.org</code> и выполни <code>winget install Gyan.FFmpeg</code>.</p>
    <div class="mini-checks">
      <div class="mini-check"><span class="box"></span><span>Команды <code>node -v</code>, <code>pnpm -v</code> и <code>ffmpeg -version</code> отвечают без ошибок.</span></div>
    </div>
  </div>

  <div class="footer">
    <span>Дядя Рома · Гайд по установке Remotion и HyperFrames</span>
    <span>Стр. 1 / 3</span>
  </div>
</section>

<!-- PAGE 2 -->
<section class="page">
  <div class="topbar">
    <div class="badge"><span class="spark"></span> Шаги 1–2 · Установка движков и тестовый рендер</div>
    <div class="brand-mark">@Mr_Romakaifa_Bot</div>
  </div>

  <div class="step-card">
    <div class="step-head">
      <div class="step-num">1</div>
      <div>
        <div class="step-title">Установи Remotion в папку <code>remotion/</code></div>
        <div class="step-desc">Держи Remotion в отдельной подпапке внутри своей рабочей папки — так его зависимости не будут мешать проектам.</div>
      </div>
    </div>
    <div class="prompt-box">
      <div class="prompt-label">Команды (или просто отдай агенту)</div>
      <div class="prompt-text mono">mkdir -p remotion && cd remotion
pnpm init
pnpm add remotion @remotion/cli @remotion/renderer react react-dom
pnpm add -D typescript @types/react</div>
    </div>
    <div class="prompt-box">
      <div class="prompt-label">Тест · Проверка, что Remotion реально рендерит прозрачный слой</div>
      <div class="prompt-text">В папке remotion/ создай тестовую композицию TestBadge (1920×1080, 30 fps, 3 секунды) с прозрачным фоном: плавное появление оранжевой плашки «ТЕСТ ГОТОВ» в правом верхнем углу. Отрендери её в ProRes 4444 (.mov с альфа-каналом) и покажи кадр на 1.5 сек.</div>
    </div>
    <div class="mini-checks">
      <div class="mini-check"><span class="box"></span><span>Файл <code>TestBadge.mov</code> отрендерился, на кадре видна чёткая плашка без чёрного фона.</span></div>
    </div>
  </div>

  <div class="step-card">
    <div class="step-head">
      <div class="step-num">2</div>
      <div>
        <div class="step-title">Установи HyperFrames в папку <code>hyperframes/</code></div>
        <div class="step-desc">HyperFrames рендерит любые HTML/CSS/SVG/GSAP-сцены в идеальное видео с настоящей 3D-перспективой и точным таймингом.</div>
      </div>
    </div>
    <div class="prompt-box">
      <div class="prompt-label">Команды (или просто отдай агенту)</div>
      <div class="prompt-text mono">mkdir -p hyperframes && cd hyperframes
pnpm init
pnpm add hyperframes gsap
npx hyperframes --version</div>
    </div>
    <div class="prompt-box">
      <div class="prompt-label">Тест · Проверка, что HyperFrames рендерит сцену в MP4</div>
      <div class="prompt-text">В папке hyperframes/ создай тестовую HTML-сцену (1920×1080, 30 fps, 3 секунды): тёмный фон #080808, карточка в центре, которая вылетает снизу с анимацией GSAP и текстом «HYPERFRAMES РАБОТАЕТ». Отрендери в MP4, проверь через ffprobe и покажи 2 кадра.</div>
    </div>
    <div class="mini-checks">
      <div class="mini-check"><span class="box"></span><span>Тестовый MP4 собрался за несколько секунд, анимация плавная, шрифт и цвета читаются.</span></div>
    </div>
  </div>

  <div class="footer">
    <span>Дядя Рома · Гайд по установке Remotion и HyperFrames</span>
    <span>Стр. 2 / 3</span>
  </div>
</section>

<!-- PAGE 3 -->
<section class="page">
  <div class="topbar">
    <div class="badge"><span class="spark"></span> Шаг 3 · Закрепляем в памяти и убираем типовые ошибки</div>
    <div class="brand-mark">@Mr_Romakaifa_Bot</div>
  </div>

  <div class="step-card">
    <div class="step-head">
      <div class="step-num">3</div>
      <div>
        <div class="step-title">Пропиши оба движка в <code>AGENTS.md</code></div>
        <div class="step-desc">Чтобы не объяснять агенту в каждом новом ролике, где лежат инструменты и какой движок под какую задачу брать.</div>
      </div>
    </div>
    <div class="prompt-box">
      <div class="prompt-label">Скопируй и добавь в конец файла AGENTS.md</div>
      <div class="prompt-text">## Инструменты моушен-графики
- Remotion установлен в папке remotion/ — используй для субтитров и прозрачных плашек поверх камеры (рендер ProRes 4444 RGBA).
- HyperFrames установлен в папке hyperframes/ — используй для полноэкранных 3D-сцен, инфографики, карточек и вставок (рендер H.264 1080p 30 fps bt709).
- Шрифты бери локально из папки fonts/ (не надейся на Google Fonts при рендере).
- Перед финальной сборкой всегда показывай мне 3–5 стоп-кадров сцен для проверки вёрстки.</div>
    </div>
    <div class="mini-checks">
      <div class="mini-check"><span class="box"></span><span>Блок добавлен в <code>AGENTS.md</code> — теперь агент сам выбирает нужный движок под задачу.</span></div>
    </div>
  </div>

  <div class="step-card">
    <div class="step-title" style="margin-bottom: 6px;">3 частые ошибки на старте (и как их решить за минуту)</div>
    <table class="tbl">
      <thead>
        <tr>
          <th style="width: 34%;">Проблема</th>
          <th style="width: 66%;">Быстрое решение</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td><strong>Слетели кириллические шрифты</strong></td>
          <td>Не грузи шрифты по ссылке из интернета — положи <code>.ttf</code> в папку проекта и подключи через <code>@font-face</code> локально.</td>
        </tr>
        <tr>
          <td><strong>Цвета после рендера стали бледнее</strong></td>
          <td>В команде FFmpeg всегда добавляй теги цветового профиля: <code>-pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709</code>.</td>
        </tr>
        <tr>
          <td><strong>Remotion / Chrome не запускается</strong></td>
          <td>Один раз выполни <code>npx remotion browser ensure</code> (или попроси агента скачать встроенный headless-браузер).</td>
        </tr>
      </tbody>
    </table>
  </div>

  <div class="cta-banner">
    <div class="cta-copy">
      <h3>Хочешь получить готовую папку-шаблон со всеми настройками?</h3>
      <p>На воркшопе «ИИ-Агент за 1 вечер» я шаг за шагом показываю, как связать память, нарезку, моушен-графику и упаковку в один конвейер без возни с кодом.</p>
    </div>
    <a class="cta-btn" href="https://t.me/Mr_Romakaifa_Bot?start=urok__pdf_remotion">Смотреть урок →</a>
  </div>

  <div class="footer">
    <span>Собрал Дядя Рома · <a href="https://t.me/kaifasquad">@kaifasquad</a></span>
    <span>Стр. 3 / 3</span>
  </div>
</section>
"""


# =====================================================================
# PDF 3: Промпты и инструкция по созданию ИИ-мультиков (3 стр)
# =====================================================================
PDF3_BODY = """
<!-- PAGE 1 -->
<section class="page hero-page">
  <div class="topbar">
    <div class="badge"><span class="spark"></span> Промпты и схема · Дядя Рома</div>
    <div class="brand-mark">dydya-roma.ru · @kaifasquad</div>
  </div>

  <h1>ИИ-мультики на <em>миллионы</em><br/>просмотров за 15–30 ₽</h1>
  <p class="lead">
    Пошаговая инструкция и рабочие промпты из ролика: как собрать короткую серию за один вечер почти бесплатно — от идеи и озвучки до готового видео с субтитрами.
  </p>

  <div class="roadmap">
    <span class="rm-item"><span class="rm-num dark">0</span> 4 правила хита</span>
    <span class="rm-item"><span class="rm-num">1</span> План серии</span>
    <span class="rm-item"><span class="rm-num">2</span> Текст + эмоции</span>
    <span class="rm-item"><span class="rm-num">3</span> Озвучка SYNTX</span>
    <span class="rm-item"><span class="rm-num">4</span> Визуал (2 пути)</span>
    <span class="rm-item"><span class="rm-num">5</span> Правка и деньги</span>
  </div>

  <h2>Почему такие мультики залетают?</h2>
  <p class="sub">Четыре критерия, которые отличают канал-миллионник от случайных роликов</p>

  <div class="grid-2" style="margin-bottom: 11px;">
    <div class="callout safe">
      <div class="callout-tag">1 + 2 · Узнаваемость и смысл</div>
      <ul>
        <li><strong>Постоянный герой:</strong> один и тот же персонаж переходит из серии в серию, зритель его сразу узнаёт в ленте.</li>
        <li><strong>Простая история:</strong> понятна любому за 3 секунды — без заумных терминов и долгих вступлений.</li>
      </ul>
    </div>
    <div class="callout warn">
      <div class="callout-tag">3 + 4 · Подача и серийность</div>
      <ul>
        <li><strong>Спокойный голос рассказчика:</strong> нейтральный, документальный, без наигранного «рекламного» крика.</li>
        <li><strong>Лёгкая графика:</strong> простые линии (как в «Симпсонах» или «Южном Парке»), которые легко штамповать сериями.</li>
      </ul>
    </div>
  </div>

  <div class="step-card">
    <div class="step-head">
      <div class="step-num">1</div>
      <div>
        <div class="step-title">Собери минималистичный план серии</div>
        <div class="step-desc">Сначала не пишем полный текст — фиксируем структуру, героя и поворот в конце.</div>
      </div>
    </div>
    <div class="prompt-box">
      <div class="prompt-label">Промпт 1 · План мультика (Claude / ChatGPT / Gemini)</div>
      <div class="prompt-text">Придумай минималистичный пошаговый план короткого мультика для Shorts/Reels.
— Тема: <span class="var">{например: как выжить в лесу зимой / история одного изобретения}</span>
— Длина: <span class="var">{35–45 секунд}</span>
— Главный герой: <span class="var">{опиши героя или прикрепи картинку-референс}</span>
— Мораль / интрига в финале: <span class="var">{какой неожиданный вывод зритель вынесет}</span>
Не пиши пока полный текст диктора — разбей историю на 6–8 коротких сцен (по 4–5 сек каждая).</div>
    </div>
  </div>

  <div class="step-card" style="margin-bottom: 0;">
    <div class="step-head">
      <div class="step-num">2</div>
      <div>
        <div class="step-title">Напиши текст диктора под ElevenLabs Turbo</div>
        <div class="step-desc">Обязательно указывай название нейросети озвучки — так агент сам расставит паузы и теги эмоций.</div>
      </div>
    </div>
    <div class="prompt-box" style="margin-bottom: 0;">
      <div class="prompt-label">Промпт 2 · Сценарий озвучки</div>
      <div class="prompt-text">По этому плану напиши готовый текст для озвучки в ElevenLabs Turbo.
Стиль: спокойный документальный рассказчик, короткие живые фразы без канцелярита.
Длина: ровно на <span class="var">{35–40 секунд}</span> спокойной речи (~75–90 слов).
Проставь в квадратных скобках нужные эмоции и паузы для диктора.</div>
    </div>
  </div>

  <div class="footer">
    <span>Дядя Рома · Промпты и инструкция по ИИ-мультикам</span>
    <span>Стр. 1 / 3</span>
  </div>
</section>

<!-- PAGE 2 -->
<section class="page">
  <div class="topbar">
    <div class="badge"><span class="spark"></span> Шаги 3–4 · Озвучка и два способа визуализации</div>
    <div class="brand-mark">@Mr_Romakaifa_Bot</div>
  </div>

  <div class="step-card">
    <div class="step-head">
      <div class="step-num">3</div>
      <div>
        <div class="step-title">Озвучь текст в SYNTX (ElevenLabs)</div>
        <div class="step-desc">Быстрее и дешевле всего делать озвучку внутри платформы SYNTX — там же лежат все генераторы картинок.</div>
      </div>
    </div>
    <ul class="checklist" style="margin-bottom: 6px;">
      <li><span class="box"></span><div>Открой вкладку <strong>Audio → ElevenLabs → Text-to-Speech</strong> (режим «Диалог» не нужен).</div></li>
      <li><span class="box"></span><div>Параметры стабильности и выразительности оставь около <strong>0.5</strong> — это золотая середина для естественной речи.</div></li>
      <li><span class="box"></span><div>Выбери спокойный голос рассказчика (в моём ролике это был голос уровня <strong>«Александр · документалка»</strong>), прослушай 2–3 варианта и скачай готовый <code>voice.mp3</code>.</div></li>
    </ul>
    <p class="note" style="margin-bottom: 0;"><strong>Стоимость:</strong> ~30 секунд озвучки обходятся примерно в <strong>5 токенов (~10–15 ₽)</strong>.</p>
  </div>

  <div class="step-card">
    <div class="step-head">
      <div class="step-num">4</div>
      <div>
        <div class="step-title">Собери визуал под готовую озвучку (2 пути)</div>
        <div class="step-desc">Закинь скачанный <code>voice.mp3</code> в папку к ИИ-агенту (Claude / Antigravity / Codex) и выбери формат картинки.</div>
      </div>
    </div>
    <div class="prompt-box">
      <div class="prompt-label">Путь А · Мультик полностью кодом (0 ₽ на генерацию картинок)</div>
      <div class="prompt-text">Вот готовая озвучка voice.mp3. Расшифруй её по таймкодам, разбей на сцены по смыслу и нарисуй под неё минималистичный 2D-мультик кодом (SVG/HTML/Remotion, 1080×1920, 30 fps).
Сохраняй единого персонажа во всех сценах, добавь плавные движения камеры и синхронизируй смену сцен точно со словами диктора.</div>
    </div>
    <div class="prompt-box">
      <div class="prompt-label">Путь Б · 8–10 картинок (Nano Banana / GPT Image) + динамичная сборка</div>
      <div class="prompt-text">Расшифруй voice.mp3 по таймкодам и разбей на 8–10 коротких эпизодов. Для каждого эпизода напиши промпт в одном стиле (плоская 2D-иллюстрация, один и тот же персонаж, единая цветовая палитра).
После того как картинки будут в папке frames/, собери вертикальный ролик 1080×1920: плавный zoom-in / zoom-out на каждом кадре, мягкие склейки и чистые субтитры под голос.</div>
    </div>
    <div class="mini-checks">
      <div class="mini-check"><span class="box"></span><span>Готов первый черновой мультик <code>cartoon_v1.mp4</code> — переходим к быстрой полировке под смартфон.</span></div>
    </div>
  </div>

  <div class="footer">
    <span>Дядя Рома · Промпты и инструкция по ИИ-мультикам</span>
    <span>Стр. 2 / 3</span>
  </div>
</section>

<!-- PAGE 3 -->
<section class="page">
  <div class="topbar">
    <div class="badge"><span class="spark"></span> Шаг 5 · Полировка, честная экономика и монетизация</div>
    <div class="brand-mark">@Mr_Romakaifa_Bot</div>
  </div>

  <div class="step-card">
    <div class="step-head">
      <div class="step-num">5</div>
      <div>
        <div class="step-title">Исправь субтитры и стиль под экран телефона</div>
        <div class="step-desc">Самая частая проблема первой версии — слишком широкие субтитры, которые залезают под кнопки YouTube Shorts / Reels.</div>
      </div>
    </div>
    <div class="prompt-box">
      <div class="prompt-label">Промпт 5 · Финальная доводка (проверено на моём ролике)</div>
      <div class="prompt-text">Сделай субтитры компактнее: максимум 2–3 слова в строке, безопасные отступы от правого и нижнего краёв (не ниже 22% от низа кадра), чтобы не перекрывались интерфейсом Shorts/Reels. Убери лишние плашки за текстом, оставь чистую мягкую тень. Покажи 3 кадра перед финальным рендером.</div>
    </div>
  </div>

  <div class="step-card">
    <div class="step-title" style="margin-bottom: 6px;">Честная экономика 1 серии (30–40 секунд)</div>
    <table class="tbl">
      <thead>
        <tr>
          <th style="width: 34%;">Статья расходов</th>
          <th style="width: 24%;">Наш способ</th>
          <th style="width: 42%;">Для сравнения (видео-нейросети)</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td><strong>Озвучка (ElevenLabs)</strong></td>
          <td>~10–15 ₽</td>
          <td>~10–15 ₽</td>
        </tr>
        <tr>
          <td><strong>Визуал (код / 10 картинок)</strong></td>
          <td>0–10 ₽</td>
          <td>500–600 ₽ (Seedance / Kling в минималке)</td>
        </tr>
        <tr>
          <td><strong>Сборка и субтитры агентом</strong></td>
          <td>~1–2 ₽ (из тарифа)</td>
          <td>Отдельно монтаж руками или фрилансер</td>
        </tr>
        <tr>
          <td><strong>Итого за 1 мультик</strong></td>
          <td><strong>15–30 ₽</strong></td>
          <td><strong>500–600+ ₽</strong> (в 20 раз дороже)</td>
        </tr>
      </tbody>
    </table>
  </div>

  <div class="step-card" style="padding: 10px 14px;">
    <div class="step-title" style="margin-bottom: 5px;">3 способа монетизации (главное — регулярность)</div>
    <ul class="checklist" style="margin-bottom: 0; gap: 5px;">
      <li><span class="box"></span><div><strong>Монетизация YouTube (Shorts + длинные):</strong> основной доход большинства таких каналов при системной выкладке.</div></li>
      <li><span class="box"></span><div><strong>Прямая реклама и интеграции:</strong> бренды и каналы покупают упоминания внутри вирусных серий.</div></li>
      <li><span class="box"></span><div><strong>Продажа своих продуктов и товаров:</strong> от цифровых гайдов до товаров на маркетплейсах — был бы стабильный трафик.</div></li>
    </ul>
  </div>

  <div class="cta-banner">
    <div class="cta-copy">
      <h3>Хочешь поставить производство роликов на конвейер?</h3>
      <p>В закрытом уроке показал, как собрать личного ИИ-агента, который сам пишет сценарии, монтирует видео и упаковывает контент под 4 соцсети.</p>
    </div>
    <a class="cta-btn" href="https://t.me/Mr_Romakaifa_Bot?start=urok__pdf_multiki">Смотреть урок →</a>
  </div>

  <div class="footer">
    <span>Собрал Дядя Рома · <a href="https://t.me/kaifasquad">@kaifasquad</a></span>
    <span>Стр. 3 / 3</span>
  </div>
</section>
"""


JOBS = [
    ("01_Базовая_инструкция_ИИ_агент_монтаж", "Первый ролик, смонтированный ИИ-агентом — Дядя Рома", PDF1_BODY),
    ("02_Гайд_установка_Remotion_и_HyperFrames", "Установка Remotion и HyperFrames — Дядя Рома", PDF2_BODY),
    ("03_Промпты_и_инструкция_ИИ_мультики", "ИИ-мультики на миллионы просмотров — Дядя Рома", PDF3_BODY),
]


def main() -> None:
    for stem, title, body in JOBS:
        html_path = SRC_DIR / f"{stem}.html"
        pdf_path = OUT_DIR / f"{stem}.pdf"
        html_path.write_text(wrap_html(title, body), encoding="utf-8")
        cmd = [
            CHROME,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--user-data-dir=/tmp/chrome-pdf",
            "--allow-file-access-from-files",
            "--print-to-pdf-no-header",
            f"--print-to-pdf={pdf_path}",
            html_path.as_uri(),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0 or not pdf_path.exists():
            raise RuntimeError(f"Chrome failed for {stem}: {res.stderr}")
        print(f"OK: {pdf_path.name} ({pdf_path.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
