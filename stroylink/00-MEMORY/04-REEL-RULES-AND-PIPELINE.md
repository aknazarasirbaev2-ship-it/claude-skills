# 04 · Рилс ережелері және технология

## Пайдаланушы талаптары (БҰЗБА)
1. **Нәтиже бірінші 1–2 секундта** көрінсін; ракурс жылдам ауысады.
2. **Дайын бөлменің үстінде мәтін жоқ.** Мәтін тек чертеж/саз/жөндеу кезеңдерінде (немесе соңғы CTA-карточкада). Жоғарғы кішкентай тақырып — қолайлы.
3. Кесулер **музыка битіне** дәл түседі (frame-exact). Музыка — нақты ұнамды, синтезделген емес (Pixabay тегін). Тыныш стильде бит-синхрон жоқ.
4. **«Визуализация (ИИ)» / «GPT Image» белгісі жоқ.**
5. Мәтін **кішкентай**, қара қорапсыз, әдемі қаріп (Montserrat Black), анимациялы кіру (apple/slam/stamp/wipe…).
6. **Instagram сапасы:** H.264 High 4.2, 1080×1920@30, ~16 Мбит/с, BT.709, GOP 30, AAC 256k, **−14 LUFS**.
7. Әр рилсқа: орысша **сипаттама + хэштегтер + бекітілген комментарий** (`NN-reel-X.md`).
8. Күнде **жаңа, бұрын қолданылмаған стиль**. Бұрынғы стильдер: стоктан шапшаң монтаж (1–9), кезеңдер (10), чертеж→саз→нақты + фонк (11), смета тізімі (12), қызыл «флаг» штамп (13), жасыл «проверка» штамп (14), тыныш Ken Burns (15).
9. CTA орындалатын болсын: «ПОДБОР» (мастер таңдап береміз). Орындалмайтын уәде бермеу.

## Құралдар (`stroylink/reels/tools/`)
| Құрал | Не істейді | Команда |
|---|---|---|
| `blueprint.py` | Фото → чертеж → саз → нақты бөлме, бит-синхрон, OpenCV | `python3 blueprint.py plan.json raw.mp4` (plan: `bpm, audio, audio_offset, audio_af, segments[room/montage/tail]`; `ph/` және mp3 жұмыс папкасында) |
| `fxburn.py` | Анимациялы жазулар + соңғы CTA, Instagram-encode | `python3 fxburn.py raw.mp4 fx.json out.mp4` |
| `textfx.py` | Эффекттер: pop, apple, slam, wipe, karaoke, rise, **stamp**; стильдер: hook, step, plain, accent, pill, **flag (қызыл), ok (жасыл)** | кітапхана |
| `styles.py` | 7 стиль: real/warn/mosaic/slide/stack/strip/duo/dim/tail, бәрі битке дәл | `python3 styles.py spec.json raw.mp4` → сосын `fxburn.py` |
| `calm.py` | Тыныш рилс: Ken Burns, еріту, жылы түс, жұмсақ CTA | `python3 calm.py spec.json out.mp4` |
| `clips.py` | Видеоклиптерден бит-синхрон монтаж (Pexels клиптері) | `python3 clips.py spec.json out.mp4` |
| `beat_grid.py` | Mp3-тің BPM, фаза, әр 4 битке энергия (дроп табу) | `python3 beat_grid.py track.mp3` |
| `slideshow.py`, `overlay.py` | Дауыспен слайдшоу (рилс 2), ескі жазу құралы | README.md |

## Жұмыс барысы (рецепт)
1. Тақырып + жаңа стиль таңда. Музыка: Pixabay-дан Firecrawl `rawHtml` скрейп → `cdn.pixabay.com/...mp3` сілтемесін regex-пен ал → `curl -A "Mozilla/5.0"`.
2. `beat_grid.py` → BPM `P`, фаза, дроп. Рилс старты = дроп битінде (`audio_offset = phase + k·P`). Бит саны: hook2+blue3+clay2+real3 және т.б. (рилс 12–14: 38 бит ≈ 17,5 с @130 BPM).
3. Фото: Pexels (толық ID тізімі `03-FILES-MAP.md`). Клиптер: `https://www.pexels.com/download/video/<ID>/` + UA `Mozilla/5.0`.
4. `blueprint.py` → `fxburn.py` → дауысты −14 LUFS-ке түзету: `ffmpeg -i in.mp4 -c:v copy -af "volume=XdB,alimiter=limit=0.89:level=false" -c:a aac -b:a 256k out.mp4`, `ebur128` арқылы тексер.
5. Contact sheet (16 кадр) жасап көзбен тексер: мәтін оқылады ма, дайын бөлмеде мәтін жоқ па, қаріп глифтері (мысалы «✓» Montserrat-та жоқ → шаршы болып шығады, қолданба).
6. `NN-reel-X.md` жаз, `git add -A stroylink && commit && push` (stop hook талап етеді), файлды `SendUserFile`-мен жібер.

## Қолданылған музыка (Pixabay)
Рилс 5 — «Beautiful Interior»; 11 — aura funk (≈130 BPM, offset 2.86); 12 — Brazilian Phonk Bounce Heat (573874, 130 BPM); 13 — «Brazil» AbsoluteSound (529761, 100.14 BPM, offset 53.31); 14 — Sub_Clair Brazilian Phonk (607622, 130 BPM, offset 7.395); 15 — Calm Piano leberch (586711).

## Шрифт
`tools/fonts`: Montserrat-900, Montserrat-Italic-900, Manrope-500/800, Inter-ExtraBold. Басқа қаріптер scratchpad-та болды (уақытша).
