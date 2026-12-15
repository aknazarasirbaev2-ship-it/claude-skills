# 06 · Құралдар, шектеулер, Instagram аналитикасы

## Жұмыс істейтін (тегін)
ffmpeg, Python (Pillow, OpenCV, librosa, numpy), Pexels/Pixabay, Firecrawl (Pixabay сілтемесі), GitHub (`git push` + stop hook талабы).

## Шектеулі / жұмыс істемейтін
- **vidIQ**: 6 кредит қалды (**23.12.2026 жаңарады**, шамамен 150). `ig_profile_reels` 5 кр, `watch_shortform_content` 10 кр, `instagram_my_post_analytics` 5 кр. `@stroy.ling` профилі «not found» (жабық немесе handle басқа болуы мүмкін).
- **ElevenLabs** кредиті ≈0. **Unsplash**: email расталмаған → қолданылмайды.
- **Firecrawl** Instagram парақшаларын оқи алмайды (блок).
- AI-кадр генерациясы (кредит жоқ) → тек стокпен/процедуралық.

## Instagram аналитикасы — екі жол
**A) Meta Graph API + `ig-analytics` скилі (шексіз, тегін, vidIQ-сіз).** Скил тек **өз** аккаунтыңды оқиды (басқа аккаунттар — Business Discovery, көрілім саны көрінбейді). Қадамдар:
1. ✅ Instagram → **Business** (пайдаланушы жасады).
2. ⏳ Facebook Page «StroyLink» жасау + Instagram-ға байлау (Баптаулар → Аккаунт орталығы → Беттер).
3. ⏳ developers.facebook.com → Create App (Business) → Graph API Explorer: рұқсаттар `instagram_basic, instagram_manage_insights, pages_show_list, pages_read_engagement` → токен + Page ID (`me/accounts`). Токен 1 сағат → ұзақ токен 60 күн.
4. Токенді **`request_credential`** формасымен (`graph.facebook.com`) қабылда — чатқа жазылмайды. Env: `FACEBOOK_ACCESS_TOKEN`, `FACEBOOK_PAGE_ID` (smoke-test тек осыларды керек етеді).
5. `cd .claude/skills/ig-analytics && node --env-file=.env.local --experimental-strip-types scripts/smoke-test.ts` → 5 соңғы рилс + 7 күн статистикасы. Толық пайплайнға Supabase, Notion, Vercel, Anthropic кілті керек (ауыр).
6. Содан кейін күнделікті есепті scheduled task етіп қою мүмкін.

**B) vidIQ OAuth**: `vidiq_social_account_connect` (INSTAGRAM, oauth) → пайдаланушы сілтеме ашып Allow басады → `vidiq_instagram_my_post_analytics` (`limit` 50 бір сұраныста). Кредит бар кезде ғана.

## Қауіпсіздік
- `ig-analytics` (coopersimson96/ai-content-system) тексерілді: желі тек graph.facebook.com / api.notion.com / supabase / Anthropic; exec/eval/обфускация жоқ. Бір ескертпе: `CRON_SECRET` қойылмаса cron-эндпоинт ашық.
- Парольді ешқашан сұрама/қабылдама. Токен тек `request_credential` арқылы.
- Пайдаланушының email-ын сыртқы сервистерге жіберме.
