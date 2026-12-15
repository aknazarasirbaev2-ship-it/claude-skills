import json
def w(n,o): json.dump(o,open(n,'w'),ensure_ascii=False,indent=1)
CTA=lambda sec,sub:{"text":"НАПИШИ «ПОДБОР»","subtext":sub,"seconds":sec}
top=lambda a,b,t:{"start":a,"end":b,"text":t,"style":"plain","position":"top","effect":"apple"}
# A countdown
w("a.json",{"bpm":130.03,"audio":"t571897.mp3","audio_start":44.33,"fade_out":0.6,"segments":[
{"kind":"real","beats":2,"img":"33685860.jpg"},
{"kind":"warn","beats":6,"img":"6957081.jpg"},{"kind":"warn","beats":6,"img":"6903157.jpg"},{"kind":"warn","beats":6,"img":"8135492.jpg"},
{"kind":"real","beats":4,"imgs":["30699851.jpg","34496715.jpg","31488380.jpg","33685860.jpg"]},
{"kind":"tail","beats":6,"img":"33685860.jpg"}]})
st=lambda a,b,t,sty="flag":{"start":a,"end":b,"text":t,"style":sty,"position":"center","effect":"stamp","tilt":-3.5}
w("a_fx.json",{"overlays":[top(0.3,9.2,"3 ОШИБКИ, КОТОРЫЕ СЪЕДАЮТ БЮДЖЕТ"),
 st(1.0,3.6,"1 · ДЕШЁВЫЙ ЧЕРНОВОЙ МАТЕРИАЛ"),st(3.75,6.35,"2 · РЕМОНТ БЕЗ ДОГОВОРА"),st(6.5,9.1,"3 · ОПЛАТА 100% ВПЕРЁД")],
 "end_card":CTA(2.77,"ПОДБЕРЁМ ПРОВЕРЕННОГО МАСТЕРА В АЛМАТЫ")})
# B mosaic
w("b.json",{"bpm":130.03,"audio":"t577761.mp3","audio_start":14.79,"fade_out":0.6,"segments":[
{"kind":"real","beats":2,"img":"34496715.jpg"},
{"kind":"mosaic","beats":20,"build":16,"img":"34496715.jpg"},
{"kind":"tail","beats":6,"img":"34496715.jpg"}]})
w("b_fx.json",{"overlays":[top(0.3,8.3,"РЕМОНТ ПОД КЛЮЧ: 4 ЭТАПА"),
 st(1.0,2.8,"1 · ЧЕРНОВАЯ","step"),st(2.85,4.65,"2 · ЭЛЕКТРИКА И ВОДА","step"),st(4.7,6.5,"3 · СТЕНЫ И ПОЛ","step"),st(6.55,8.3,"4 · ЧИСТОВАЯ И СВЕТ","step")],
 "end_card":CTA(2.77,"ОДИН МАСТЕР НА ВЕСЬ РЕМОНТ — ПОДБЕРЁМ")})
# C slider
w("c.json",{"bpm":152.35,"audio":"t588464.mp3","audio_start":12.72,"fade_out":0.6,"segments":[
{"kind":"real","beats":2,"img":"31488380.jpg"},
{"kind":"slide","beats":20,"img":"31488380.jpg"},
{"kind":"tail","beats":6,"img":"31488380.jpg"}]})
w("c_fx.json",{"overlays":[top(0.3,8.6,"ЧЕРНОВАЯ → ЧИСТОВАЯ"),st(0.95,3.0,"ДО")],
 "end_card":CTA(2.36,"ПОДБЕРЁМ МАСТЕРА, КОТОРЫЙ СДЕЛАЕТ ТАК ЖЕ")})
# D stack
ph=["20418771","28456460","29012619","30699851","32579238","33685860","34574606","36099777","40467076","6588580","6980724","7166645","8092431","8146330"]
w("d.json",{"bpm":115.79,"audio":"t561449.mp3","audio_start":24.91,"fade_out":0.6,"segments":[
{"kind":"real","beats":2,"img":"28456460.jpg"},
{"kind":"stack","beats":14,"imgs":[p+".jpg" for p in ph]},
{"kind":"tail","beats":6,"img":"7166645.jpg"}]})
w("d_fx.json",{"overlays":[top(0.3,8.2,"ИДЕИ ДЛЯ ТВОЕГО ИНТЕРЬЕРА")],
 "end_card":CTA(3.11,"ПОКАЖИ СВОЮ ИДЕЮ — ПОДБЕРЁМ МАСТЕРА")})
# E strip
e=["20418771","30699851","33685860","34496715","6957083","7166645","8146330","36099777"]
w("e.json",{"bpm":121.38,"audio":"t505181.mp3","audio_start":65.34,"fade_out":0.6,"segments":[
{"kind":"real","beats":2,"img":"20418771.jpg"},
{"kind":"strip","beats":20,"imgs":[p+".jpg" for p in e]},
{"kind":"tail","beats":6,"img":"33685860.jpg"}]})
sl=lambda a,b,t:{"start":a,"end":b,"text":t,"style":"accent","position":"center","effect":"slam"}
w("e_fx.json",{"overlays":[top(0.3,10.7,"ВЫБЕРИ СВОЙ СТИЛЬ"),sl(1.0,2.9,"МИНИМАЛИЗМ"),sl(3.0,4.9,"КЛАССИКА"),sl(5.0,6.9,"ЛОФТ"),sl(7.0,8.9,"СКАНДИ"),sl(9.0,10.7,"ЯПОНСКИЙ")],
 "end_card":CTA(2.97,"ПОДБЕРЁМ МАСТЕРА ПОД ТВОЙ СТИЛЬ")})
# F duotone
w("f.json",{"bpm":173.38,"audio":"t585585.mp3","audio_start":58.4,"fade_out":0.6,"segments":[
{"kind":"real","beats":4,"img":"28456460.jpg"},
{"kind":"duo","beats":24,"step":2,"img":"28456460.jpg"},
{"kind":"tail","beats":8,"img":"28456460.jpg"}]})
pl=lambda a,b,t:{"start":a,"end":b,"text":t,"style":"pill","position":"center","effect":"pop"}
w("f_fx.json",{"overlays":[top(0.3,9.6,"ЦВЕТ В ИНТЕРЬЕРЕ: ПРАВИЛО 60-30-10"),pl(1.5,4.2,"60% — ОСНОВНОЙ ЦВЕТ"),pl(4.3,7.0,"30% — ВТОРОЙ ЦВЕТ"),pl(7.1,9.6,"10% — АКЦЕНТ")],
 "end_card":CTA(2.77,"ПОДБЕРЁМ ДИЗАЙНЕРА И МАСТЕРА")})
# G kinetic
w("g.json",{"bpm":130.03,"audio":"t594269.mp3","audio_start":16.64,"fade_out":0.6,"segments":[
{"kind":"real","beats":2,"img":"20418771.jpg"},
{"kind":"dim","beats":20,"img":"20418771.jpg"},
{"kind":"tail","beats":6,"img":"20418771.jpg"}]})
w("g_fx.json",{"overlays":[sl(1.0,2.8,"НЕ ИЩИ МАСТЕРА ЧАСАМИ"),sl(2.9,4.7,"МЫ ПОДБЕРЁМ ПРОВЕРЕННОГО"),sl(4.8,6.6,"ПОД ТВОЙ БЮДЖЕТ"),sl(6.7,8.5,"ДОГОВОР · СМЕТА · СРОКИ"),sl(8.6,10.0,"РЕМОНТ БЕЗ НЕРВОВ")],
 "end_card":CTA(2.77,"ПОДБЕРЁМ МАСТЕРА В АЛМАТЫ")})
