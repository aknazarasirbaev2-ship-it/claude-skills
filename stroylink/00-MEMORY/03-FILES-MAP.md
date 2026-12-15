# 03 · Файлдар картасы (репо: `aknazarasirbaev2-ship-it/claude-skills`, бұтақ `claude/charming-brahmagupta-s6kl63`)

```
/CLAUDE.md                               ← жаңа сессия осыдан басталады (00-MEMORY-ға сілтейді)
.claude/skills/ig-analytics/             ← үшінші тарап скилі (Instagram Graph API → Supabase/Notion), тексерілген, скрипт импорты ../lib/ түзетілген
plugins/ecc/                             ← репоның бастапқы плагині (StroyLink-ке қатысы жоқ)
stroylink/
  00-MEMORY/                             ← ОСЫ папка (есте сақтау)
  site/                                  ← статикалық сайт: RU `/`, KK `/kk/`; README.md ішінде жариялау қадамдары
  reels/
    reel1..reel22_ru.mp4 (+reel1_kk)     ← дайын рилстар
    01-viral-reels-analysis.md           ← ниша үшін вирал рилс талдауы
    02…14-*.md                           ← әр рилс: сипаттама, хэштег, бекітілген комментарий, құрам
    tools/                               ← рилс жасау құралдары (04-ті қара)
      clips.py, slideshow.py, overlay.py, fxburn.py, textfx.py, blueprint.py, calm.py, styles.py, beat_grid.py, gen_reels16_22.py
      plan_reel*.json / spec_reel*.json / fx_reel*.json  ← әр рилстің жоспары
      fonts/ (Montserrat-900, Italic-900, Manrope-500/800, Inter)
  instagram/
    carousel5_priemka/                   ← карусель (caption.md, content.json, out/, src/)
    tools/carousel.py                    ← карусель рендері
  sales/
    stroylink_partners_A4.pdf/.png       ← серіктеске бір беттік ұсыныс (make_onepager.py)
    online_messages.md                   ← онлайн жіберетін хабарламалар
    card/ make_card.py, make_a4_sheets.py, *.pdf/*.png  ← визитка (90×50, 2 мм bleed, 600 dpi), А4 дуплекс 10/бет, cut_lines_preview.png
```

## Репода ЖОҚ (сессия аяқталса жоғалады — қайта жүктеу керек)
- Pexels фотолары (`ph/`): ID-лер — 13722861, 22447800, 29303037, 30615188, 33685860, 33685861, 38310837, 40059230, 40454341, 41389773, 41389839, 9757618. Pexels-тен ID бойынша жүктейді.
- Pixabay музыка файлдары (mp3). Қолданылғандары: аты — Pixabay ID, `04-…` ішінде тізім.
- Scratchpad (`/tmp/...`) уақытша; `beat_grid.py` енді репода.
