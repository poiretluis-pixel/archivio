#!/usr/bin/env python3
"""Prova completa della pagina in un browser vero, con un GitHub simulato e dati inventati.

    python3 prove/prova.py [cartella_schermate]

Serve Playwright con Chromium. Termina con "TUTTO OK" oppure con l'elenco dei controlli falliti.
Da eseguire dopo ogni modifica e prima di ogni pubblicazione.
"""
import asyncio, base64, datetime as dt, functools, hashlib, http.server, json, pathlib, re, sys, threading
from playwright.async_api import async_playwright

RADICE = pathlib.Path(__file__).resolve().parent.parent
SCHERMATE = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else None
UTENTE, REPO, TOKEN = "prova", "dati", "TOKEN-GIUSTO"
FRASE = "frase di prova abbastanza lunga"
fallimenti, errori_console = [], []


def controlla(cond, cosa):
    print(("ok   " if cond else "FAIL ") + cosa)
    if not cond:
        fallimenti.append(cosa)


def serializza(A):
    d = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
    testa = ["{", f' "schema": {d(A["schema"])},', f' "meta": {d(A["meta"])},', f' "impostazioni": {d(A["impostazioni"])},']
    liste = []
    for n in ["persone", "voci", "allegati", "aree", "registro"]:
        el = sorted(A[n], key=lambda x: x["id"])
        liste.append(f' "{n}": [' + ("\n" + ",\n".join("  " + d(x) for x in el) + "\n ]" if el else "]"))
    return "\n".join(testa) + "\n" + ",\n".join(liste) + "\n}\n"


def mesi_completi(oggi, quanti):
    y, m, out = oggi.year, oggi.month, []
    for _ in range(quanti):
        m -= 1
        if m < 1:
            m, y = 12, y - 1
        out.insert(0, f"{y}-{m:02d}")
    return out


def voci_nuove(T, oggi):
    """Finanze, organizzazione, sport, mindfulness e lettura: 3 mesi di movimenti con un giroconto che non deve contare."""
    v, n = [], 0
    def add(**x):
        nonlocal n
        n += 1
        v.append({"id": f"n-{n:03d}", "persona": "mario", "creato": T, "agg": T, **x})
    for k in mesi_completi(oggi, 3):
        add(area="finanze", tipo="movimento", data=k + "-05", descrizione="Compenso", categoria="Compensi e stipendio", valore=5000, conto="BPM personale")
        add(area="finanze", tipo="movimento", data=k + "-10", descrizione="Affitto", categoria="Casa", valore=-1500, conto="BPM famiglia")
        add(area="finanze", tipo="movimento", data=k + "-12", descrizione="Cene", categoria="Ristoranti e bar", valore=-600, conto="BPM personale")
        add(area="finanze", tipo="movimento", data=k + "-22", descrizione="Capitale sociale", categoria="Investimenti e partecipazioni", valore=-3000, conto="BPM personale")
        add(area="finanze", tipo="movimento", data=k + "-23", descrizione="Prestito", categoria="Prestiti ricevuti", valore=4000, conto="BPM personale")
        add(area="finanze", tipo="movimento", data=k + "-20", descrizione="Rata finanziamento", categoria="Rate e finanziamenti", valore=-1000, conto="BPM personale")
        add(area="finanze", tipo="movimento", data=k + "-15", descrizione="Bonifico al conto famiglia", categoria="Giroconto", valore=-2000, conto="BPM personale")
        add(area="finanze", tipo="movimento", data=k + "-15", descrizione="Bonifico dal conto personale", categoria="Giroconto", valore=2000, conto="BPM famiglia")
    add(area="finanze", tipo="budget", data="2026-01-01", categoria="Ristoranti e bar", valore=400)
    # Alimentazione: piano in uso da 2500 kcal, due alimenti oggi e uno ieri
    add(area="salute", tipo="alimentazione", data="2026-01-01", titolo="Piano di prova", calorie=2500, stato="in uso")
    add(area="salute", tipo="pasto", data=oggi.isoformat(), pasto="Pranzo", alimento="Riso di prova", grammi=100, kcal=350, proteine=7, carboidrati=79, grassi=1, stimato=True)
    add(area="salute", tipo="pasto", data=oggi.isoformat(), pasto="Colazione", alimento="Avena di prova", grammi=50, kcal=190, proteine=7, carboidrati=30, grassi=4)
    add(area="salute", tipo="pasto", data=(oggi - dt.timedelta(days=1)).isoformat(), pasto="Cena", alimento="Pollo di prova", grammi=200, kcal=220, proteine=46, carboidrati=0, grassi=3)
    add(area="salute", tipo="regola", gruppo="Da ridurre", categoria="Verdure", titolo="Verdura da ridurre di prova", ordine=1)
    add(area="salute", tipo="regola", gruppo="Va bene", categoria="Frutta", titolo="Frutta che va bene di prova", dettaglio="Una porzione.", ordine=1)
    add(area="salute", tipo="regola", gruppo="Abitudine", titolo="Abitudine di prova", ordine=1)
    add(area="salute", tipo="menu", giorno="Martedì", colazione="Colazione del martedì", pranzo="Pranzo del martedì", cena="Cena del martedì", piano="Piano di prova", nota="Nota del menù di prova")
    add(area="salute", tipo="menu", giorno="Lunedì", colazione="Colazione del lunedì", pranzo="Pranzo del lunedì", cena="Cena del lunedì", piano="Piano di prova")
    add(area="salute", tipo="reintroduzione", gruppo="Gruppo di prova", alimento="Alimento di prova", ordine=1, esito="ok")
    add(area="finanze", tipo="saldo", data=oggi.isoformat(), conto="BPM personale", categoria="Conto corrente", valore=12600)
    add(area="patrimonio", tipo="debito", titolo="Mutuo casa", categoria="Mutuo", valore=150000, rata=900)
    add(area="organizzazione", tipo="obiettivo", data="2026-01-01", titolo="Riserva di 6 mesi", ambito="Finanze", avanzamento=40, stato="attivo")
    add(area="organizzazione", tipo="attivita", data=(oggi - dt.timedelta(days=1)).isoformat(), titolo="Rinnovo assicurazione auto", ambito="Famiglia", priorita="alta", stato="da fare")
    ieri = (oggi - dt.timedelta(days=1)).isoformat()
    add(area="organizzazione", tipo="attivita", data=oggi.isoformat(), titolo="Chiamare il fornitore", ambito="Lavoro", lista="Domani", lista_dal=ieri, priorita="media", stato="da fare")
    v.append({"id": "n-senza-data", "persona": "mario", "creato": T, "agg": T, "area": "organizzazione", "tipo": "attivita", "titolo": "Task senza scadenza", "casella": "Psiche e Soma", "lista": "Archivio", "lista_dal": ieri, "priorita": "media", "stato": "da fare"})
    add(area="organizzazione", tipo="attivita", data=oggi.isoformat(), titolo="Report settimanale", casella="3MEDical Pioltello", ripeti="ogni settimana", lista="Coda", lista_dal=oggi.isoformat(), priorita="media", stato="da fare")
    add(area="organizzazione", tipo="attivita", data=oggi.isoformat(), titolo="Potare le rose", ambito="Personale", casella="GIARDINO", lista="Oggi", lista_dal=oggi.isoformat(), priorita="media", stato="da fare")
    add(area="organizzazione", tipo="attivita", titolo="Montare la mensola", ambito="Personale", casella="CASA", lista="Coda", lista_dal=ieri, priorita="bassa", stato="da fare")
    # Personal trainer: due clienti, un corsista, presenze del mese, una lezione del corso e un nome da abbinare
    mese = oggi.isoformat()[:7]
    giorno = lambda n: f"{mese}-{n:02d}"
    add(area="pt", tipo="cliente", titolo="Anna Prova", calendario="Annina", servizio="Personal", stato="attivo", tariffa=30, pagamento="carta", ha_scheda=True, pacchetto=10, pacchetto_dal=mese + "-01", scheda_fine=(oggi + dt.timedelta(days=5)).isoformat())
    add(area="pt", tipo="cliente", titolo="Bruno Prova", servizio="Personal", stato="attivo", tariffa_mese=100, pagamento="contanti")
    add(area="pt", tipo="cliente", titolo="Dario Fermo", servizio="Personal", stato="inattivo", tariffa=25, pagamento="contanti")
    add(area="pt", tipo="cliente", titolo="Carla Corso", servizio="Corso posturale", stato="attivo", tariffa=15)
    for gg in (1, 2):
        add(area="pt", tipo="presenza", data=giorno(gg), ora="08:00", cliente="Anna Prova", stato="fatta", origine="calendario")
    add(area="pt", tipo="presenza", data=giorno(1), ora="11:30", cliente="Bruno Prova", stato="fatta", origine="calendario")
    add(area="pt", tipo="presenza", data=giorno(1), ora="09:00", cliente="Corso posturale", stato="fatta", origine="calendario")
    add(area="pt", tipo="presenza", data=giorno(1), ora="10:00", cliente="Pt Sconosciuto", stato="da abbinare", origine="calendario")
    add(area="pt", tipo="presenza", data=giorno(1), ora="12:00", cliente="Bruno Prova", stato="da confermare", origine="MioDottore", md_chiave="900001", md_importo=40)
    add(area="pt", tipo="presenza", data=giorno(1), ora="13:00", cliente="Annina Rossi", stato="da confermare", origine="MioDottore", md_chiave="900002", abbinare=True)
    add(area="pt", tipo="presenza", data=giorno(1), ora="14:00", cliente="Bruno Prova", stato="da confermare", origine="MioDottore", md_chiave="900003")
    add(area="pt", tipo="conteggio", data="2026-01-01", cliente="Anna Prova", sedute=4, valore=120, incassato=True)
    # Spese: una pagata (riconosciuta dal movimento), una di famiglia da pagare oggi, una annuale di un altro mese, una occasionale
    add(area="finanze", tipo="spesa", titolo="Internet di prova", valore=33.9, frequenza="mensile", data="2026-01-03", di_chi="mie", conto="BPM personale", riconosci="internetprova", stato="attiva")
    add(area="finanze", tipo="movimento", data=giorno(3), descrizione="ADDEBITO SDD INTERNETPROVA SPA", categoria="Casa", valore=-33.9, conto="BPM personale")
    add(area="finanze", tipo="spesa", titolo="Rata di prova", valore=241.5, frequenza="mensile", data="2026-01-" + oggi.isoformat()[8:10], di_chi="famiglia", conto="BPM famiglia", stato="attiva")
    add(area="finanze", tipo="spesa", titolo="Bollo di prova", valore=180, frequenza="annuale", data=f"2026-{(oggi.month % 12) + 1:02d}-15", di_chi="famiglia", stato="attiva")
    add(area="finanze", tipo="spesa", titolo="Regalo di prova", valore=50, frequenza="occasionale", data=oggi.isoformat()[:8] + "28", di_chi="mie", conto="BPM personale", riconosci="regaloprova", stato="attiva")
    add(area="organizzazione", tipo="sito", titolo="Gestionale di prova", link="https://gestionale.example.com/accesso", categoria="Gestionali", casella="3MEDical Pioltello")
    add(area="organizzazione", tipo="sito", titolo="Banca di prova", link="https://banca.example.com", categoria="Banche e pagamenti", casella="Personale", nota="Accesso con l'app")
    add(area="organizzazione", tipo="sito", titolo="Sito sbagliato", link="javascript:alert(1)", categoria="Altro")
    add(area="organizzazione", tipo="attivita", titolo="Idea da riprendere", ambito="Lavoro", lista="Archivio", lista_dal=ieri, priorita="bassa", stato="da fare")
    add(area="organizzazione", tipo="mail", data=ieri, titolo="Documenti per il trimestre", mittente="Studio prova", casella="3MEDical Pioltello", lista="Oggi", lista_dal=ieri, priorita="alta", stato="da gestire", azione="Mandare gli estratti conto.", link="https://mail.google.com/mail/#all/prova1")
    add(area="organizzazione", tipo="mail", data=ieri, titolo="Locandina da pubblicare", mittente="Segreteria prova", casella="Personale", lista="Coda", lista_dal=ieri, priorita="media", stato="da gestire", link="javascript:alert(1)")
    add(area="sport", tipo="attivita", data=(oggi - dt.timedelta(days=2)).isoformat(), disciplina="Padel", minuti=90, intensita="moderata")
    add(area="mindfulness", tipo="pratica", data=oggi.isoformat(), pratica="Meditazione", minuti=10, umore=4)
    add(area="lettura", tipo="libro", titolo="Libro di prova", autore="Autore", stato="in lettura", data="2026-09-01")
    return v


def repo_iniziale():
    T = "2026-01-01T10:00:00.000Z"
    oggi = dt.date.today()
    A = {"schema": "archivio-vita/1", "meta": {"creato": T, "aggiornato": T}, "impostazioni": {"agg": T, "blocco_min": 15},
         "persone": [{"id": "mario", "nome": "Mario Rossi", "nascita": "1990-01-01", "ruolo": "titolare", "creato": T, "agg": T}],
         "voci": [
             {"id": "m-1", "area": "salute", "tipo": "misura", "persona": "mario", "data": "2026-01-10", "categoria": "Rene", "parametro": "Creatinina", "valore": 1.3, "unita": "mg/dL", "rif_min": 0.7, "rif_max": 1.2, "fuori": True, "laboratorio": "Lab A", "doc": "d-1", "creato": T, "agg": T},
             {"id": "m-2", "area": "salute", "tipo": "misura", "persona": "mario", "data": "2026-05-10", "categoria": "Rene", "parametro": "Creatinina", "valore": 1.1, "unita": "mg/dL", "rif_min": 0.7, "rif_max": 1.2, "laboratorio": "Lab A", "creato": T, "agg": T},
             {"id": "m-3", "area": "salute", "tipo": "misura", "persona": "mario", "data": "2026-05-10", "categoria": "Lipidi", "parametro": "Colesterolo LDL", "valore": 160, "unita": "mg/dL", "rif_max": 115, "creato": T, "agg": T},
             {"id": "a-1", "area": "sport", "tipo": "allenamento", "persona": "mario", "data": (oggi - dt.timedelta(days=3)).isoformat(), "scheda": "Scheda prova", "seduta": "Sessione 1", "serie": 18, "dettaglio": "Squat 5×5 @8, 100 kg", "stimato": True, "creato": T, "agg": T},
             {"id": "x-1", "area": "sport", "tipo": "massimale", "persona": "mario", "data": "2026-05-01", "esercizio": "Squat", "valore": 140, "creato": T, "agg": T},
             {"id": "k-1", "area": "salute", "tipo": "consiglio", "persona": "mario", "data": "2026-05-11", "titolo": "Secondo consiglio", "priorita": 2, "stato": "da fare", "creato": T, "agg": T},
             {"id": "k-2", "area": "salute", "tipo": "consiglio", "persona": "mario", "data": "2026-05-11", "titolo": "Primo consiglio", "priorita": 1, "azione": "Fare questo.", "perche": "Per questo.", "stato": "da fare", "creato": T, "agg": T},
             {"id": "k-3", "area": "salute", "tipo": "consiglio", "persona": "mario", "data": "2026-05-11", "titolo": "Consiglio seguito", "priorita": 3, "stato": "fatto", "creato": T, "agg": T},
             {"id": "c-1", "area": "salute", "tipo": "corpo", "persona": "mario", "data": "2026-05-11", "metrica": "Altezza", "valore": 180, "unita": "cm", "creato": T, "agg": T},
             {"id": "c-2", "area": "salute", "tipo": "corpo", "persona": "mario", "data": "2026-05-11", "metrica": "Circonferenza vita", "valore": 85, "unita": "cm", "creato": T, "agg": T},
             {"id": "c-3", "area": "salute", "tipo": "corpo", "persona": "mario", "data": "2026-05-11", "metrica": "Massa grassa", "valore": 18, "unita": "%", "creato": T, "agg": T},
             {"id": "o-1", "area": "salute", "tipo": "osservazione", "persona": "mario", "data": "2026-05-11", "titolo": "LDL alto", "testo": "Da discutere col medico.", "priorita": "alta", "stato": "aperta", "creato": T, "agg": T},
         ] + voci_nuove(T, oggi),
         "allegati": [{"id": "d-1", "nome": "referto.pdf", "mime": "application/pdf", "dim": 20, "area": "salute", "persona": "mario", "data": "2026-01-10", "stato": "elaborato", "file": "documenti/d-1.pdf", "creato": T, "agg": T}],
         "aree": [], "registro": []}
    righe = ["data;tipo;metrica;valore;unita"]
    for i in range(10):
        d = (oggi - dt.timedelta(days=9 - i)).isoformat()
        righe += [f"{d};sensore;Frequenza cardiaca a riposo;{52 + i % 3};bpm", f"{d};sensore;Passi;{8000 + 100 * i};passi", f"{d};sensore;Punteggio del sonno;{75 + i};", f"{d};sensore;Stress medio;{30 + i};"]
    for i in (3, 7, 8, 9):  # sessioni di meditazione dal Garmin: 3 giorni di fila fino a oggi; la pratica a mano non conta
        d = (oggi - dt.timedelta(days=9 - i)).isoformat()
        righe += [f"{d};mindfulness;Meditazione (minuti);{6 + i};min", f"{d};mindfulness;Meditazione (sessioni);1;"]
    righe.append(f"{oggi.isoformat()};corpo;Peso;78.4;kg")
    stato = {"esito": "ok", "ultimo_avvio": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "righe": 41, "ultima_data": oggi.isoformat(), "metriche": ["Passi", "Peso"]}
    return {
        "archivio.json": serializza(A).encode(),
        "documenti/d-1.pdf": b"%PDF-1.4 finto referto",
        f"garmin/{oggi.year}.csv": ("\n".join(righe) + "\n").encode(),
        "garmin/stato.json": json.dumps(stato).encode(),
        f"garmin/attivita-{oggi.year}.csv": ("data;ora;disciplina;minuti;distanza;calorie;fc_media;id\n"
                                             f"{(oggi - dt.timedelta(days=1)).isoformat()};07:10;Corsa;46;7.42;512;148;9001\n"
                                             f"{(oggi - dt.timedelta(days=4)).isoformat()};18:00;Nuoto in acque libere;35;1.6;300;;9002\n"
                                             f"{(oggi - dt.timedelta(days=2)).isoformat()};12:00;Camminata;30;2.1;120;95;9003\n"
                                             f"{(oggi - dt.timedelta(days=3)).isoformat()};09:00;Cronometro;10;;;;9004\n"
                                             f"{(oggi - dt.timedelta(days=400)).isoformat()};08:00;Corsa;30;5;300;140;9005\n").encode(),
        "rapporti/2026-09.md": "# Rapporto di settembre 2026\n\nIn breve: **tutto stabile**.\n\n## Cosa fare\n\n- Ripetere LDL\n- Camminare\n\n| Metrica | Valore |\n|---|---|\n| Passi | 8.500 |\n".encode(),
    }


repo = repo_iniziale()
sha = lambda b: hashlib.sha1(b).hexdigest()


async def github(route):
    rq = route.request
    H = {"Access-Control-Allow-Origin": "*", "Content-Type": "application/json"}
    m = re.match(rf"https://api\.github\.com/repos/{UTENTE}/{REPO}/contents/([^?]*)", rq.url)
    if rq.headers.get("authorization") != "Bearer " + TOKEN:
        return await route.fulfill(status=401, headers=H, body="{}")
    if rq.url == f"https://api.github.com/repos/{UTENTE}/{REPO}":
        return await route.fulfill(status=200, headers=H, body="{}")
    if not m:
        return await route.fulfill(status=404, headers=H, body="{}")
    p = m.group(1)
    if rq.method == "GET":
        if p in repo:
            c = repo[p]
            if "raw" in rq.headers.get("accept", ""):
                return await route.fulfill(status=200, headers={**H, "Content-Type": "application/octet-stream"}, body=c)
            return await route.fulfill(status=200, headers=H, body=json.dumps({"sha": sha(c), "type": "file", "content": base64.b64encode(c).decode() if len(c) < 1_000_000 else ""}))
        figli = [k for k in repo if k.startswith(p + "/") and "/" not in k[len(p) + 1:]]
        if figli:
            return await route.fulfill(status=200, headers=H, body=json.dumps([{"name": k.split("/")[-1], "sha": sha(repo[k]), "type": "file"} for k in figli]))
        return await route.fulfill(status=404, headers=H, body="{}")
    corpo = json.loads(rq.post_data)
    if rq.method == "PUT":
        if (p in repo) != bool(corpo.get("sha")) or (p in repo and corpo["sha"] != sha(repo[p])):
            return await route.fulfill(status=409, headers=H, body="{}")
        repo[p] = base64.b64decode(corpo["content"])
        return await route.fulfill(status=200, headers=H, body="{}")
    if rq.method == "DELETE":
        repo.pop(p, None)
        return await route.fulfill(status=200, headers=H, body="{}")


def avvia_server():
    class Silenzioso(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    gestore = functools.partial(Silenzioso, directory=str(RADICE))
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), gestore)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{s.server_address[1]}/index.html"


async def scatta(pg, nome, intera=True):
    if SCHERMATE:
        SCHERMATE.mkdir(parents=True, exist_ok=True)
        await pg.screenshot(path=str(SCHERMATE / f"{nome}.png"), full_page=intera)


async def main():
    URL = avvia_server()
    async with async_playwright() as p:
        b = await p.chromium.launch()

        async def dispositivo(w, h):
            ctx = await b.new_context(viewport={"width": w, "height": h}, accept_downloads=True)
            await ctx.route("https://api.github.com/**", github)
            pg = await ctx.new_page()
            pg.on("console", lambda m: errori_console.append(m.text) if m.type == "error" and not re.search(r"40[149]|409", m.text) else None)
            pg.on("pageerror", lambda e: errori_console.append("ERRORE PAGINA " + str(e)))
            pg.on("dialog", lambda d: asyncio.ensure_future(d.accept()))
            await pg.goto(URL)
            await pg.wait_for_selector(".blocco")
            return pg

        async def collega(pg, token=TOKEN):
            await pg.click("text=Collega il mio archivio")
            await pg.fill("[name=proprietario]", UTENTE)
            await pg.fill("[name=repo]", REPO)
            await pg.fill("[name=token]", token)
            await pg.fill("[name=frase]", FRASE)
            await pg.fill("[name=ripeti]", FRASE)
            await pg.fill("[name=promemoria]", "Domanda di prova")
            await pg.click("text=Collega e apri")

        sincronizza = lambda pg: pg.evaluate("sincronizza(false)")

        # --- dispositivo A: primo collegamento
        A = await dispositivo(1280, 900)
        await scatta(A, "01-benvenuto", False)
        await collega(A, "TOKEN-SBAGLIATO")
        await A.wait_for_function("document.querySelector('.errore') && document.querySelector('.errore').textContent.length > 0")
        controlla("token" in (await A.inner_text(".errore")).lower(), "token errato: messaggio chiaro")
        await A.fill("[name=token]", TOKEN)
        await A.click("text=Collega e apri")
        await A.wait_for_selector("h1:has-text('Quadro generale')")
        await A.wait_for_function("S.sync.stato === 'ok'")
        N0 = len(json.loads(repo["archivio.json"])["voci"])
        controlla(await A.evaluate("S.A.voci.length") == N0, "archivio scaricato dal repository")
        controlla(await A.evaluate("S.estVoci.length") == 54, "dati Garmin letti dal repository (49 righe e 5 attività)")
        ind = await A.evaluate("(i => i && {v: i.valore, k: Object.keys(i.componenti)})(indiceSalute())")
        controlla(ind and 0 < ind["v"] <= 100 and sorted(ind["k"]) == ["attivita", "corpo", "esami", "recupero", "sonno"], f"indice di salute con cinque componenti {ind}")
        controlla(await A.locator(".scheda:has-text('Indice di salute')").count() == 1 and await A.locator("section:has(h2:has-text('Consigli principali')) li").count() == 2, "quadro generale: indice e consigli principali")
        controlla(await A.locator("text=Rapporto di settembre 2026").count() > 0, "ultimo rapporto in prima pagina")
        controlla(await A.locator("text=Scaricamento Garmin non ancora attivo").count() == 0, "Garmin risulta attivo")
        await scatta(A, "02-quadro")
        await A.goto(URL + "#/rapporti")
        controlla(await A.locator("article table td:has-text('8.500')").count() == 1 and await A.locator("article strong:has-text('tutto stabile')").count() == 1, "rapporto mostrato con tabella e grassetto")
        await A.goto(URL + "#/a/salute")
        await A.wait_for_timeout(300)
        await scatta(A, "03-salute")
        controlla(await A.locator("section:has(h2:has-text('Dati del dispositivo')) .grafico svg").count() == 1, "grafico dei dati Garmin")
        controlla(await A.locator("section.indice svg.anello").count() == 1 and await A.locator("section.indice .componente").count() == 5, "situazione del corpo: anello e cinque componenti")
        primi = await A.locator("section:has(h2:has-text('Consigli in ordine')) li strong").all_inner_texts()
        controlla(primi == ["Primo consiglio", "Secondo consiglio"], f"consigli ordinati per priorità, senza quelli seguiti {primi}")
        # --- finanze: indice, giroconti esclusi, tetti di spesa
        fin = await A.evaluate("(i => i && {v: i.valore, k: Object.keys(i.componenti), r: i.componenti.risparmio.punti, b: i.componenti.budget.punti})(indiceFinanze())")
        controlla(fin and sorted(fin["k"]) == ["budget", "debiti", "riserva", "risparmio"], f"indice finanziario con quattro componenti {fin}")
        controlla(fin and abs(fin["r"] - 100) < 1e-6 and fin["b"] == 0, f"risparmio 38% (giroconti, investimenti e prestiti esclusi) e tetto ristoranti sforato {fin}")
        deb = await A.evaluate("indiceFinanze().componenti.debiti.punti")
        controlla(abs(deb - 75) < 1e-6, f"rate pagate (1.000 €) prevalgono su quelle dichiarate (900 €): 20% delle entrate, 75 punti {deb}")
        await A.goto(URL + "#/a/finanze")
        await A.wait_for_timeout(300)
        await scatta(A, "04-finanze")
        controlla(await A.locator("section.indice:has(h2:has-text('Salute finanziaria')) .componente").count() == 4, "finanze: pannello dell'indice con quattro componenti")
        controlla(await A.locator("nav.schede a").all_inner_texts() == ["Panoramica", "Conti", "Entrate e uscite", "Patrimonio", "Tetti di spesa"] and await A.locator("nav.schede a.attiva").inner_text() == "Panoramica", "finanze: linguette delle sezioni, si apre sulla panoramica")
        controlla(await A.locator("#vista .dato:has-text('Patrimonio netto')").count() == 1, "finanze: patrimonio netto nella panoramica")
        voci_pers = await A.locator(".menu a.m-personale").evaluate_all("l => l.map(a => a.getAttribute('href'))")
        controlla(voci_pers[:3] == ["#/a/organizzazione", "#/spese", "#/a/finanze"] and "#/a/patrimonio" not in voci_pers, f"menu personale: Task, Spese, Finanze; Patrimonio dentro Finanze {voci_pers}")
        controlla(await A.locator(".menu a.aperta[href='#/a/finanze'] ~ a.m-sotto[href^='#/a/finanze/']").count() == 4 and await A.locator(".menu a.attiva[href='#/a/finanze']").count() == 1, "sottomenu di Finanze aperto con quattro sezioni")
        await A.goto(URL + "#/a/finanze/tetti")
        await A.wait_for_timeout(200)
        controlla(await A.locator("section:has(h2:has-text('Tetti di spesa')) li:has-text('Ristoranti e bar')").count() == 1 and await A.locator(".menu a.m-sotto.attiva[href='#/a/finanze/tetti']").count() == 1, "finanze: tetti di spesa nella loro sezione, segnata nel sottomenu")
        await A.goto(URL + "#/a/finanze/movimenti")
        await A.wait_for_timeout(200)
        await scatta(A, "04b-finanze-movimenti")
        controlla(await A.locator("section:has(h2:has-text('Uscite per categoria'))").count() == 1 and await A.locator("section:has(h2:has-text('Uscite per categoria')) :text('Giroconto')").count() == 0, "i giroconti non compaiono tra le uscite")
        await A.goto(URL + "#/a/finanze/conti")
        await A.wait_for_timeout(200)
        controlla(await A.locator("section:has(h2:has-text('Ultimo saldo di ogni conto')) li:has-text('BPM personale')").count() == 1, "finanze: sezione conti")
        await A.goto(URL + "#/a/patrimonio")
        await A.wait_for_timeout(200)
        await scatta(A, "04c-finanze-patrimonio")
        controlla(await A.locator("h1:has-text('Finanze')").count() == 1 and await A.locator("nav.schede a.attiva").inner_text() == "Patrimonio" and await A.locator("section:has(h2:has-text('Debiti')) td:has-text('Mutuo casa')").count() == 1, "il vecchio indirizzo del patrimonio apre la sezione Patrimonio di Finanze")
        await A.goto(URL + "#/a/patrimonio/debito")
        await A.wait_for_timeout(200)
        controlla(await A.locator(".briciole a[href='#/a/finanze']").count() == 1 and await A.locator(".menu a.aperta[href='#/a/finanze']").count() == 1, "tabella dei debiti dentro Finanze")
        # --- sport, organizzazione, mindfulness, lettura
        await A.goto(URL + "#/a/sport")
        await A.wait_for_timeout(300)
        # vista per anno: le attività di prova (ultimi 4 giorni) cadono nello stesso anno salvo i primi giorni di gennaio
        await A.click(".periodo-scala:has-text('Anno')")
        await A.wait_for_timeout(250)
        ua = A.locator("section:has(h2:text-is('Attività'))")
        controlla(await ua.locator(".sp-attivita:has-text('Corsa')").count() >= 1 and await ua.locator(".sp-attivita:has-text('Nuoto in acque libere')").count() == 1 and await ua.locator(".sp-attivita:has-text('7,42 km')").count() == 1, "sport: attività ricevute da Garmin")
        controlla(await ua.locator(":text('Padel')").count() == 0 and await A.locator("#vista :text('Scheda prova')").count() == 0, "sport: solo le attività del Garmin, niente voci a mano né sedute da scheda")
        controlla(await A.locator("#vista button:has-text('Aggiungi')").count() == 0 and await A.locator("#vista .sezione").count() == 0, "sport: nessun pulsante per aggiungere")
        controlla(await A.locator("#vista :text('Camminata')").count() == 0 and await A.locator("#vista :text('Cronometro')").count() == 0, "sport: camminata, cronometro, mobilità e cardio non si mostrano")
        controlla(await A.locator("section:has(h2:has-text('Tempo di attività')) .grafico svg .sp-pila").count() >= 2 and await A.locator(".sp-disc").count() == 2 and await A.locator(".kpi").count() == 4, "sport: riquadri, grafico impilato per disciplina e discipline")
        etich = await A.locator(".periodo-etichetta strong").inner_text()
        controlla(etich == str(dt.date.today().year) and await A.locator(".periodo-freccia[aria-label='Periodo successivo']").is_disabled(), "sport: anno in corso, niente futuro")
        await A.click(".periodo-scala:has-text('Mese')")
        await A.wait_for_timeout(150)
        await A.click(".periodo-freccia[aria-label='Periodo precedente']")
        await A.wait_for_timeout(200)
        controlla(await A.locator(".periodo-etichetta strong").inner_text() != etich and await A.locator(".periodo-oggi").count() == 1, "sport: si torna indietro di un mese")
        await A.click(".periodo-oggi")
        await A.wait_for_timeout(200)
        controlla(await A.locator(".periodo-adesso:has-text('Questo mese')").count() == 1, "sport: torna a oggi")
        await A.click(".periodo-scala:has-text('Anno')")
        await A.wait_for_timeout(200)
        await scatta(A, "05-sport")
        await A.set_viewport_size({"width": 390, "height": 844})
        await A.wait_for_timeout(200)
        await scatta(A, "05b-sport-telefono")
        await A.set_viewport_size({"width": 1280, "height": 900})
        for area_, testo, nome in [("organizzazione", "Riserva di 6 mesi", "06-organizzazione"), ("mindfulness", "Meditazione", "07-mindfulness"), ("lettura", "Libro di prova", "08-lettura")]:
            await A.goto(URL + "#/a/" + area_)
            await A.wait_for_timeout(300)
            await scatta(A, nome)
            controlla(await A.locator(f"#vista :text('{testo}')").count() >= 1 and await A.locator("#vista .errore").count() == 0, f"cartella {area_} mostrata")
        await A.goto(URL + "#/a/mindfulness")
        await A.wait_for_timeout(200)
        await A.click(".periodo-scala:has-text('Anno')")
        await A.wait_for_timeout(250)
        controlla(await A.locator("#vista .kpi:has-text('Stress medio Garmin')").count() == 1, "mindfulness: stress dal Garmin")
        controlla(await A.locator("#vista .med-frase").count() == 1 and await A.locator("#vista .med-frase:has-text('3 giorni di fila')").count() == 1, "mindfulness: frase del giorno con la serie")
        controlla(await A.locator("#vista .med-num").inner_text() == "3" and await A.locator("#vista .med-testa.fatto").count() == 1, "mindfulness: serie in evidenza e fatto oggi")
        controlla(await A.locator("#vista .med-sett .med-giorno").count() == 7 and await A.locator("#vista .med-giorno.e-oggi.fatto").count() == 1, "mindfulness: settimana in corso con oggi fatto")
        controlla(await A.locator("#vista button:has-text('Aggiungi')").count() == 0 and await A.locator("#vista :text('a mano')").count() == 0 and await A.locator("#vista :text('Umore')").count() == 0, "mindfulness: niente inserimento a mano")
        controlla(await A.locator("#vista .med-cella.oggi.l3").count() == 1 and await A.locator("#vista .med-griglia .med-cella[class*=' l']").count() == 4, "mindfulness: griglia con i 4 giorni di pratica")
        controlla(await A.locator("section:has(h2:has-text('Minuti di pratica')) .grafico svg").count() == 1, "mindfulness: grafico dei minuti")
        controlla(await A.locator("section:has(h2:has-text('Stress nei giorni in cui mediti')) .rip-riga").count() == 2, "mindfulness: stress con e senza meditazione")
        controlla(await A.locator(".periodo-freccia[aria-label='Periodo precedente']").is_disabled() and await A.locator(".periodo-freccia[aria-label='Periodo successivo']").is_disabled(), "mindfulness: non si va prima dei primi dati né nel futuro")
        await A.set_viewport_size({"width": 390, "height": 844})
        await A.wait_for_timeout(200)
        await scatta(A, "07b-mindfulness-telefono")
        await A.set_viewport_size({"width": 1280, "height": 900})
        await A.goto(URL + "#/a/salute")
        await A.wait_for_timeout(200)
        controlla(await A.locator("section:has(h2:has-text('Dati del dispositivo')) option:has-text('Meditazione')").count() == 0, "salute: la meditazione resta in Mindfulness")
        await A.goto(URL + "#/")
        await A.wait_for_timeout(200)
        controlla(await A.locator("li:has-text('Rinnovo assicurazione auto')").count() == 1, "quadro generale: cose da fare in ritardo")
        controlla(await A.locator("li:has-text('Documenti per il trimestre')").count() == 0, "quadro generale: niente mail (Gestione mail tolta)")
        # --- Task: pagina con Oggi, Coda, Archivio
        await A.goto(URL + "#/task")
        await A.wait_for_timeout(300)
        await scatta(A, "09-task")
        schede = await A.locator("nav.schede a").all_inner_texts()
        controlla([x.split()[0] for x in schede] == ["Oggi", "Coda", "Archivio", "Tutti"] and await A.locator("nav.schede a.attiva").inner_text() == "Oggi\n2" and await A.locator("#vista li.lavoro").count() == 2 and await A.locator("#vista section h2").count() == 0, f"schede in alto, si apre su Oggi {schede}")
        await A.click("nav.schede a:has-text('Archivio')")
        await A.wait_for_timeout(200)
        controlla(A.url.endswith("#/task/archivio") and await A.locator("#vista li.lavoro").count() == 2 and await A.locator("li:has-text('Idea da riprendere')").count() == 1, "scheda Archivio")
        controlla(await A.locator("li:has-text('Task senza scadenza') .etichetta.e-arancione").inner_text() == "PSICHE E SOMA", "etichetta colorata di chi riguarda il task, in maiuscolo")
        controlla(await A.evaluate("RIGUARDA.includes('Personal trainer') && etichettaColore('Personal trainer').className + ' ' + etichettaColore('3MEDical').className") == "etichetta e-nero etichetta e-bluscuro", "etichetta PERSONAL TRAINER nei task")
        await A.click("button:has-text('Aggiungi un task')")
        controlla("PSICHE E SOMA" in await A.locator("[name=casella]").inner_text() and await A.locator("[name=casella] option[value='Psiche e Soma']").count() == 1, "nel modulo i contesti sono in maiuscolo")
        await A.evaluate("chiudiModale()")
        await A.goto(URL + "#/task/tutti")
        oggi_ = dt.date.today()
        await A.wait_for_timeout(300)
        titoli = await A.locator("section:has(h2:has-text('Oggi')) li strong").all_inner_texts()
        controlla(titoli == ["Rinnovo assicurazione auto", "Chiamare il fornitore"], f"Task, Oggi: priorità alta in cima, vecchio Domani con scadenza oggi passato a oggi, nessuna mail {titoli}")
        controlla(await A.locator("section:has(h2:has-text('Archivio')) li:has-text('Idea da riprendere')").count() == 1 and await A.locator("#vista li[data-tipo=mail]").count() == 0, "Task: archivio, senza mail")
        riga = A.locator("li:has-text('Task senza scadenza')")
        controlla(await riga.locator("button:has-text('Aggiungi al calendario')").count() == 0, "senza scadenza nessun pulsante per il calendario")
        await riga.locator("input[type=date]").fill("2026-12-01")
        await A.wait_for_timeout(200)
        r = A.locator("li:has-text('Task senza scadenza')")
        controlla(await A.evaluate("S.A.voci.find(v => v.titolo === 'Task senza scadenza').data") == "2026-12-01" and await r.locator("button:has-text('Aggiungi al calendario')").count() == 1 and await r.locator(":text('calendario TASK')").count() == 0, "scadenza dal calendario della riga, fuori dal calendario finché non lo chiedi")
        await r.locator("button:has-text('Aggiungi al calendario')").click()
        await A.wait_for_timeout(200)
        r = A.locator("li:has-text('Task senza scadenza')")
        controlla(await A.evaluate("S.A.voci.find(v => v.titolo === 'Task senza scadenza').calendario") is True and await r.locator(":text('entra nel calendario')").count() == 1, "Aggiungi al calendario: richiesta registrata")
        await A.evaluate("(v => metti({...v, evento_id: 'e1', evento_data: '2026-12-01'}))(S.A.voci.find(v => v.titolo === 'Task senza scadenza'))")
        await A.wait_for_timeout(200)
        r = A.locator("li:has-text('Task senza scadenza')")
        controlla(await r.locator(":text('nel calendario TASK')").count() == 1 and await r.locator("button:has-text('Togli dal calendario')").count() == 1, "task nel calendario TASK, con il pulsante per toglierlo")
        await r.locator("button:has-text('Togli dal calendario')").click()
        await A.wait_for_timeout(200)
        controlla(await A.locator("li:has-text('Task senza scadenza') :text('esce dal calendario')").count() == 1, "Togli dal calendario: uscita registrata")
        # Calendario Google collegato dalla pagina: l'evento si crea, si sposta e si toglie subito, con Google simulato.
        chiamate = []
        async def google(route):
            rq = route.request
            chiamate.append((rq.method, rq.url, rq.post_data or ""))
            if rq.method == "POST":
                return await route.fulfill(status=200, headers={"Content-Type": "application/json"}, body=json.dumps({"id": "ev-prova"}))
            if rq.method == "PATCH":
                return await route.fulfill(status=200, headers={"Content-Type": "application/json"}, body="{}")
            return await route.fulfill(status=204, body="")
        await A.route("https://www.googleapis.com/**", google)
        await A.evaluate("S.A.impostazioni.google_client_id = 'prova.apps.googleusercontent.com'; S.A.impostazioni.calendario_task = 'cal-prova@group.calendar.google.com'; GCAL.token = 'tok'; GCAL.scade = Date.now() + 3600e3; (v => metti(senzaEvento({...v, calendario: false})))(S.A.voci.find(v => v.titolo === 'Task senza scadenza'))")
        await A.wait_for_timeout(200)
        await A.locator("li:has-text('Task senza scadenza') button:has-text('Aggiungi al calendario')").click()
        await A.wait_for_timeout(600)
        t = await A.evaluate("S.A.voci.find(v => v.titolo === 'Task senza scadenza')")
        post = [c for c in chiamate if c[0] == "POST"]
        controlla(t.get("evento_id") == "ev-prova" and t.get("evento_data") == "2026-12-01" and len(post) == 1 and "cal-prova%40group.calendar.google.com" in post[0][1]
                  and json.loads(post[0][2]).get("start") == {"date": "2026-12-01"} and json.loads(post[0][2]).get("end") == {"date": "2026-12-02"} and json.loads(post[0][2]).get("transparency") == "transparent", f"Google collegato: evento creato subito {post}")
        controlla(await A.locator("li:has-text('Task senza scadenza') :text('nel calendario TASK')").count() == 1, "Google collegato: la riga dice nel calendario TASK")
        await A.locator("li:has-text('Task senza scadenza') input[type=date]").fill("2026-12-03")
        await A.wait_for_timeout(200)
        await A.locator("li:has-text('Task senza scadenza') button:has-text('Togli dal calendario')").click()
        await A.wait_for_timeout(600)
        t = await A.evaluate("S.A.voci.find(v => v.titolo === 'Task senza scadenza')")
        controlla(any(c[0] == "DELETE" and "ev-prova" in c[1] for c in chiamate) and "evento_id" not in t and not t.get("calendario"), "Google collegato: Togli dal calendario cancella l'evento")
        await A.evaluate("delete S.A.impostazioni.google_client_id; delete S.A.impostazioni.calendario_task; GCAL.token = ''")
        await A.goto(URL + "#/impostazioni")
        await A.wait_for_timeout(300)
        controlla(await A.locator("h2:has-text('Calendario Google TASK')").count() == 1, "Impostazioni: pannello del calendario Google")
        await A.goto(URL + "#/task/tutti")
        await A.wait_for_timeout(300)
        await A.locator("li:has-text('Task senza scadenza') input[type=date]").fill("")
        await A.wait_for_timeout(200)
        controlla(await A.evaluate("!('data' in S.A.voci.find(v => v.titolo === 'Task senza scadenza'))"), "scadenza tolta")
        controlla(await A.locator("section:has(h2:has-text('Archivio')) li:has-text('Task senza scadenza')").count() == 1 and await A.locator("#vista .errore").count() == 0, "task senza scadenza in archivio, senza errori")
        rr = A.locator("li:has-text('Report settimanale')")
        controlla(await rr.locator(":text('si ripete ogni settimana')").count() == 1, "task ricorrente indicato")
        await rr.locator("button:has-text('Fatta')").click()
        await A.wait_for_timeout(200)
        rep = await A.evaluate("(v => ({d: v.data, l: v.lista, s: v.stato}))(S.A.voci.find(v => v.titolo === 'Report settimanale'))")
        settimana = (oggi_ + dt.timedelta(days=7)).isoformat()
        controlla(rep == {"d": settimana, "l": "Coda", "s": "da fare"} and await A.locator("section:has(h2:has-text('Coda')) li:has-text('Report settimanale')").count() == 1, f"task ricorrente fatto: torna in Coda con la scadenza della settimana dopo {rep}")
        prox = await A.evaluate("[prossimaRipetizione({ripeti: 'ogni mese', data: '2026-01-31'}) > oggi(), passoRipeti('2026-10-16', 'nei giorni lavorativi'), passoRipeti('2026-01-31', 'ogni mese')]")
        controlla(prox == [True, "2026-10-19", "2026-02-28"], f"calcolo delle ripetizioni: dopo oggi, salta il fine settimana, fine mese {prox}")
        gruppi = await A.locator(".menu .menu-gruppo").all_text_contents()
        controlla(gruppi == ["Lavoro", "Personale", "Archivio"] and await A.locator(".menu-gruppo:has-text('Lavoro') + a[href='#/task'] + a[href='#/pt']").count() == 1 and await A.locator(".menu a[href='#/mail']").count() == 0, f"menu con i gruppi Lavoro e Personale {gruppi}")
        controlla(await A.locator(".menu a[href='#/task'] .conta").inner_text() == "2", "il menu conta i task di oggi, senza mail")
        await A.click("li:has-text('Idea da riprendere') >> button:has-text('In oggi')")
        controlla(await A.locator("section:has(h2:has-text('Oggi')) li:has-text('Idea da riprendere')").count() == 1, "spostamento dall'archivio a oggi")
        await A.goto(URL + "#/mail")
        await A.wait_for_timeout(300)
        controlla(await A.locator("h1:has-text('Gestione mail')").count() == 0 and await A.locator("#vista h1").first.inner_text() == "Task" and await A.locator("#vista li[data-tipo=mail]").count() == 0, "il vecchio indirizzo della Gestione mail apre Task, senza mail")
        await A.click("button.filtro:has-text('Tutto')") if await A.locator("button.filtro:has-text('Tutto')").count() else None
        await A.goto(URL + "#/siti")
        await A.wait_for_timeout(300)
        await scatta(A, "09-siti")
        controlla(await A.locator(".menu-gruppo:has-text('Lavoro') + a[href='#/task'] + a[href='#/pt'] + a[href='#/siti']").count() == 1 and await A.locator("h1:has-text('Siti e gestionali')").count() == 1, "pagina Siti e gestionali sotto Lavoro")
        g = A.locator("section:has(h2:has-text('Gestionali')) a.sito-link")
        controlla(await g.get_attribute("href") == "https://gestionale.example.com/accesso" and await g.get_attribute("target") == "_blank" and "noopener" in (await g.get_attribute("rel")), "collegamento che si apre in una scheda nuova")
        controlla(await A.locator("li.sito:has-text('Banca di prova') .etichetta.e-rosso").count() == 1 and await A.locator("a[href^='javascript']").count() == 0 and await A.locator("li.sito:has-text('Sito sbagliato') :text('Indirizzo non valido')").count() == 1, "etichette e solo indirizzi https")
        # --- Organizzazione: task personali con le etichette CASA, GIARDINO e PROGETTI, fuori dalla pagina Task
        controlla(await A.locator("li:has-text('Potare le rose')").count() == 0 and await A.locator("li:has-text('Montare la mensola')").count() == 0, "i task personali non sono nella pagina Task")
        await A.goto(URL + "#/a/organizzazione")
        await A.wait_for_timeout(300)
        await scatta(A, "06-organizzazione-task")
        controlla(await A.locator("h1:has-text('Task personali')").count() == 1 and await A.locator(".menu a.m-personale.attiva[href='#/a/organizzazione']").inner_text() == "Task\n1" and await A.locator("nav.schede a.attiva").inner_text() == "Oggi\n1" and await A.locator("#vista li.lavoro").count() == 1, "Task personali si apre su Oggi con i soli task personali")
        controlla(await A.locator("li:has-text('Potare le rose') .etichetta.e-verde").inner_text() == "GIARDINO" and await A.locator("li:has-text('Rinnovo assicurazione auto')").count() == 0, "etichetta GIARDINO verde, niente task di lavoro")
        controlla(await A.locator("button.filtro").all_inner_texts() == ["Tutto", "CASA", "GIARDINO", "PROGETTI"], "filtri CASA, GIARDINO, PROGETTI sempre visibili")
        controlla(await A.locator(".menu a[href='#/a/organizzazione'] .conta").inner_text() == "1" and await A.locator(".menu a[href='#/task'] .conta").inner_text() == "3", "il menu conta i task personali a parte")
        await A.goto(URL + "#/a/organizzazione/coda")
        await A.wait_for_timeout(200)
        controlla(await A.locator("li:has-text('Montare la mensola') .etichetta.e-viola").count() == 1 and await A.locator("nav.schede a.attiva").inner_text() == "Coda\n1", "scheda Coda con il task CASA")
        await A.click("button.filtro:has-text('PROGETTI')")
        await A.click("button:has-text('Aggiungi un task')")
        controlla(await A.locator("[name=casella]").input_value() == "PROGETTI" and await A.locator("[name=ambito]").input_value() == "Personale", "nuovo task con l'etichetta del filtro scelto")
        await A.evaluate("chiudiModale()")
        await A.click("button.filtro:has-text('Tutto')")
        await A.click("li:has-text('Montare la mensola') >> button:has-text('In oggi')")
        controlla(await A.evaluate("S.A.voci.find(v => v.titolo === 'Montare la mensola').lista") == "Oggi", "task personale spostato in Oggi")
        controlla(await A.locator("section:has(h2:has-text('Obiettivi')) :text('Riserva di 6 mesi')").count() == 1 and await A.locator("section:has(h2:has-text('Revisione della settimana'))").count() == 1, "sotto i task restano obiettivi e revisione")
        # --- Sport e Mindfulness voci proprie (prima Passioni e Progetti); Lettura, Viaggi e Progetti fuori dal menu; nome Life Planning
        voci_menu = [x.split("\n")[0] for x in await A.locator(".menu a").all_inner_texts()]
        controlla("Sport" in voci_menu and "Mindfulness" in voci_menu and not any(x in voci_menu for x in ("Passioni", "Progetti", "Lettura", "Viaggi ed esperienze")), f"voci Sport e Mindfulness nel menu, senza Passioni e Progetti {voci_menu}")
        controlla(await A.locator(".barra .marchio").inner_text() == "Life Planning" and await A.title() == "Life Planning", "il gestionale si chiama Life Planning")
        icona = await A.evaluate("document.querySelector('link[rel=icon]').href")
        controlla(icona.startswith("data:image/svg+xml,") and "c9a54e" in icona and await A.evaluate("document.querySelector('link[rel=apple-touch-icon]').getAttribute('href')") == "icone/apple-touch-icon.png", "logo Life Planning come icona")
        controlla(await A.locator(".barra .marchio img.logo").evaluate("i => i.complete && i.naturalWidth > 0"), "logo accanto al nome in alto")
        await A.goto(URL + "#/passioni")
        await A.wait_for_timeout(200)
        controlla(await A.locator("h1:has-text('Sport')").count() == 1, "il vecchio indirizzo Passioni apre Sport")
        await A.goto(URL + "#/a/sport")
        await A.wait_for_timeout(200)
        controlla(await A.locator(".menu a.attiva").inner_text() == "Sport", "menu su Sport")
        await A.goto(URL + "#/")
        await A.wait_for_timeout(200)
        controlla(await A.locator(".griglia a.scheda[href='#/a/sport']").count() == 1 and await A.locator(".griglia a.scheda[href='#/a/mindfulness']").count() == 1 and await A.locator(".griglia a.scheda[href='#/passioni'], .griglia a.scheda[href='#/a/progetti']").count() == 0, "quadro generale con le schede Sport e Mindfulness")
        # --- Tema: chiaro anche con il dispositivo in modalità scura, scuro o automatico a scelta
        await A.emulate_media(color_scheme="dark")
        sfondo = "getComputedStyle(document.body).backgroundColor"
        controlla(await A.evaluate(sfondo) == "rgb(236, 230, 217)", "tema chiaro anche con il dispositivo in modalità scura")
        await A.goto(URL + "#/impostazioni")
        await A.wait_for_timeout(200)
        await A.select_option("select[name=tema]", "automatico")
        controlla(await A.evaluate(sfondo) == "rgb(22, 21, 18)" and await A.evaluate("localStorage.getItem('tema')") == "automatico", "tema automatico: segue la modalità scura")
        await A.select_option("select[name=tema]", "chiaro")
        controlla(await A.evaluate(sfondo) == "rgb(236, 230, 217)", "di nuovo chiaro")
        await A.emulate_media(color_scheme="light")
        # --- Personal trainer sotto Lavoro
        await A.goto(URL + "#/pt")
        await A.wait_for_timeout(300)
        await scatta(A, "24-personal-trainer")
        controlla(await A.locator(".menu-gruppo:has-text('Lavoro') ~ a[href='#/pt']").count() == 1 and await A.locator(".menu a[href='#/pt'] .conta").inner_text() == "4", "voce Personal trainer sotto Lavoro, con una presenza da abbinare e tre da confermare")
        # sedute da MioDottore: contano solo dopo la conferma
        sedute_bruno = lambda: A.locator(".tabella-pt tr:has-text('Bruno Prova') .contatore-pt strong").inner_text()
        controlla(await A.locator(".da-confermare").count() == 3 and await sedute_bruno() == "1", "tre sedute da confermare, non ancora contate")
        href = await A.locator("a.btn:has-text('Aggiorna da MioDottore')").first.get_attribute("href")
        controlla(href.startswith("https://claude.ai/new?q=") and "MioDottore" in href, "tasto Aggiorna da MioDottore")
        controlla("40" in await A.locator(".da-confermare:has-text('12:00') .importo-md").inner_text(), "importo di MioDottore visibile prima della conferma")
        await A.click(".da-confermare:has-text('12:00') button:has-text('Conferma')")
        controlla(await sedute_bruno() == "2" and await A.locator(".da-confermare").count() == 2, "seduta confermata e contata")
        controlla(await A.evaluate("S.A.voci.find(v => v.md_chiave === '900001').importo") == 40, "l'importo di MioDottore diventa l'importo della seduta")
        await A.click(".da-confermare:has-text('14:00') button:has-text('Scarta')")
        controlla(await sedute_bruno() == "2" and await A.evaluate("S.A.voci.find(v => v.md_chiave === '900003').stato") == "annullata", "seduta scartata")
        await A.select_option("select[aria-label='Cliente per Annina Rossi']", "Anna Prova")
        controlla(await A.evaluate("S.A.voci.find(v => v.md_chiave === '900002').cliente") == "Anna Prova" and "Annina Rossi" in await A.evaluate("S.A.voci.find(v => v.titolo === 'Anna Prova').calendario"), "nome di MioDottore abbinato e ricordato nel cliente")
        await A.click(".pannello button:has-text('Conferma tutte')")
        controlla(await A.locator(".da-confermare").count() == 0 and await A.evaluate("S.A.voci.find(v => v.md_chiave === '900002').stato") == "fatta", "conferma di tutte le sedute")
        await A.evaluate("(v => metti({...v, stato: 'annullata', a_mano: true}))(S.A.voci.find(v => v.md_chiave === '900002'))")
        controlla(await A.locator(".menu a[href='#/a/pt']").count() == 0 and await A.locator("h1:has-text('Personal trainer')").count() == 1, "Personal trainer non è tra le cartelle personali")
        riga = A.locator(".tabella-pt tr:has-text('Anna Prova')")
        celle = await riga.locator("td").all_inner_texts()
        controlla(celle[1].lower() == "carta" and "2" in celle[3] and celle[4].startswith("60") and celle[5] == "2 su 10" and "scade il" in celle[6], f"Anna: 2 sedute, 60 euro, pacchetto 2 su 10, scheda in scadenza {celle}")
        controlla((await A.locator(".tabella-pt tr:has-text('Bruno Prova') td").all_inner_texts())[4].startswith("100"), "tariffa fissa mensile")
        controlla(await A.locator(".tabella-pt tr:has-text('Carla Corso') .icona-servizio[title='Corso posturale']").count() == 1 and await A.locator(".tabella-pt tr:has-text('Anna Prova') .icona-servizio[title='Personal training']").count() == 1, "icona del servizio: corso o personal")
        await A.click("button:has-text('Segna i presenti')")
        await A.check("#modale input[value='Carla Corso']")
        await A.click("#modale button:has-text('Salva')")
        controlla(await A.locator(".tabella-pt tr:has-text('Carla Corso') .contatore-pt strong").inner_text() == "1", "presenza al corso contata per la corsista")
        await A.select_option("select[aria-label='Cliente per Pt Sconosciuto']", "Bruno Prova")
        controlla(await A.evaluate("S.A.voci.find(v => v.cliente === 'Bruno Prova' && v.ora === '10:00').stato") == "fatta" and await A.locator(".menu a[href='#/pt'] .conta").count() == 0, "presenza abbinata a un cliente")
        controlla(await A.locator(".tabella-pt tr:has-text('Dario Fermo')").count() == 0 and "contanti" in await A.locator(".dato:has-text('Da fatturare')").inner_text(), "inattivi nascosti, totale diviso tra contanti e carta")
        await A.click("button.filtro:has-text('Inattivi')")
        controlla(await A.locator(".tabella-pt tbody tr").count() == 1 and await A.locator(".tabella-pt tr:has-text('Dario Fermo')").count() == 1, "filtro clienti inattivi")
        await A.click("button.filtro:has-text('Attivi')")
        await A.click("button.filtro:has-text('Contanti')")
        controlla(await A.locator(".tabella-pt tbody tr").count() == 1 and await A.locator(".tabella-pt tr:has-text('Bruno Prova')").count() == 1, "filtro per chi paga in contanti")
        await A.click("button.filtro:has-text('Tutti')")
        await A.evaluate("(v => metti({...v, importo: 50}))(S.A.voci.find(v => v.cliente === 'Anna Prova' && v.tipo === 'presenza'))")
        controlla((await A.locator(".tabella-pt tr:has-text('Anna Prova') td").all_inner_texts())[4].startswith("80"), "importo variabile della singola seduta")
        controlla(await A.locator(".tabella-pt tr:has-text('Bruno Prova') .scheda-pt button").inner_text() == "no", "colonna scheda: no")
        await A.click(".tabella-pt tr:has-text('Bruno Prova') .scheda-pt button")
        controlla(await A.evaluate("S.A.voci.find(v => v.titolo === 'Bruno Prova').ha_scheda") is True and await A.locator("#modale").count() == 0, "scheda sì con un tocco")
        await A.click(".tabella-pt tr:has-text('Bruno Prova') .scheda-pt button")
        # sedute del mese: + e −, dettaglio cliccando la riga
        conta = lambda nome: A.locator(f".tabella-pt tr:has-text('{nome}') .contatore-pt strong").inner_text()
        await A.click("button[aria-label='Aggiungi una seduta a Bruno Prova']")
        controlla(await conta("Bruno Prova") == "4", "+ aggiunge una seduta")
        await A.click("button[aria-label='Togli una seduta a Bruno Prova']")
        controlla(await conta("Bruno Prova") == "3" and await A.locator("#modale").count() == 0, "− toglie l'ultima seduta senza aprire il dettaglio")
        await A.click(".tabella-pt tr:has-text('Anna Prova') td >> nth=0")
        await scatta(A, "26-dettaglio-sedute")
        controlla(await A.locator("#modale .seduta-pt").count() == 2 and "Anna Prova" in await A.locator("#modale h2").inner_text(), "il dettaglio mostra le sedute del mese")
        await A.locator("#modale .seduta-pt input[type=date] >> nth=0").fill(giorno_test := (await A.evaluate("oggi().slice(0, 8)")) + "03")
        await A.locator("#modale .seduta-pt input[type=date] >> nth=0").dispatch_event("change")
        controlla(await A.evaluate(f"S.A.voci.some(v => v.cliente === 'Anna Prova' && v.data === '{giorno_test}' && v.a_mano)"), "spostata a un altro giorno dal dettaglio")
        await A.click("#modale button:has-text('Aggiungi una seduta')")
        controlla(await A.locator("#modale .seduta-pt").count() == 3, "seduta aggiunta dal dettaglio")
        await A.click("#modale .seduta-pt >> nth=2 >> button:has-text('Togli')")
        controlla(await A.locator("#modale .seduta-pt").count() == 2 and await conta("Anna Prova") == "2", "seduta tolta dal dettaglio")
        await A.evaluate("chiudiModale()")
        controlla(await A.locator(".dettaglio-pt > li:has-text('Anna Prova') .giorno-pt").count() == 2 and "08:00" in await A.locator(".dettaglio-pt > li:has-text('Anna Prova')").inner_text(), "dettaglio del mese con giorni e ore per cliente")
        await A.click("button:has-text('Registra i conteggi del mese')")
        n = await A.evaluate("S.A.voci.filter(v => v.tipo === 'conteggio' && v.data.startsWith(oggi().slice(0, 7))).length")
        controlla(n == 3, f"conteggi del mese registrati {n}")
        await A.click("a[aria-label='Mese precedente']")
        controlla("pt/" in A.url and await A.locator(".mese-pt").count() == 1, "si cambia mese")
        # --- Spese: mese per mese, mie e famiglia; menu con sezioni colorate
        controlla(await A.locator(".menu a.m-lavoro[href='#/task']").count() == 1 and await A.locator(".menu-gruppo.g-personale + a.m-personale[href='#/a/organizzazione'] + a.m-personale[href='#/spese'] + a.m-personale[href='#/a/finanze']").count() == 1 and await A.locator(".menu-gruppo.g-lavoro").count() == 1, "sezioni del menu riconoscibili: Task, Spese e Finanze in testa al personale")
        controlla(await A.locator(".menu a[href='#/spese'] .conta").inner_text() == "1", "il menu conta le spese da pagare entro domani")
        await A.goto(URL + "#/spese")
        await A.wait_for_timeout(300)
        await scatta(A, "27-spese")
        controlla(await A.locator("h1:has-text('Spese')").count() == 1 and await A.locator(".menu a.attiva[href='#/spese']").count() == 1, "pagina Spese")
        controlla(await A.locator("tr:has-text('Internet di prova') :text('pagata il')").count() == 1, "spesa riconosciuta come pagata dal movimento")
        controlla(await A.locator("tr:has-text('Rata di prova') :text('scade oggi')").count() == 1 and await A.locator("li:has-text('Bollo di prova')").count() == 1, "spesa di oggi da pagare, annuale tra le prossime scadenze")
        controlla("Rata di prova" in (await A.locator(".tabella-spese tbody tr").all_inner_texts())[0] and "292" in await A.locator("#vista .dati .dato >> nth=0").inner_text(), "da pagare in alto, totale ancora da pagare nel riepilogo, occasionali comprese")
        await A.click("tr:has-text('Rata di prova') button:has-text('Pagata')")
        controlla(await A.locator("tr:has-text('Rata di prova') :text('pagata')").count() == 1 and await A.evaluate("S.A.voci.find(v => v.titolo === 'Rata di prova').pagati") == await A.evaluate("oggi().slice(0, 7)"), "segnata pagata a mano")
        controlla(await A.locator("tr.riga-occasionale:has-text('Regalo di prova') .e-viola:text('occasionale')").count() == 1 and await A.locator("tr.riga-ricorrente:has-text('Rata di prova') .e-verde").count() == 1 and await A.locator(".tabella-spese").count() == 1, "ricorrenti e occasionali nello stesso elenco, distinte")
        controlla(await A.locator("tr:has-text('Rata di prova') .col-conto .conto-spesa.e-giallo:text('BPM famiglia')").count() == 1 and await A.locator("tr:has-text('Internet di prova') .col-conto .conto-spesa.e-blu:text('BPM personale')").count() == 1, "conto BPM famiglia e personale distinti da etichette di colore diverso")
        await A.click("button.filtro-tipo:has-text('Occasionali')")
        controlla(await A.locator(".tabella-spese tbody tr").count() == 1 and await A.locator("tr:has-text('Regalo di prova')").count() == 1, "filtro spese occasionali")
        await A.click("button.filtro-tipo:has-text('Tutti')")
        await A.click("button.filtro:has-text('Mie')")
        controlla(await A.locator(".tabella-spese tbody tr").count() == 2, "filtro spese mie")
        await A.click("button.filtro:has-text('Tutte')")
        await A.click("a[aria-label='Mese successivo']")
        await A.wait_for_selector("tr:has-text('Bollo di prova')", timeout=3000)
        controlla(await A.locator("tr:has-text('Bollo di prova')").count() == 1, "la spesa annuale compare nel suo mese")
        controlla(await A.locator("tr:has-text('Regalo di prova')").count() == 0, "la spesa occasionale non si ripete il mese dopo")
        # --- Alimentazione: voce sotto Salute, totali del giorno contro l'obiettivo del piano
        await A.goto(URL + "#/alimentazione")
        await A.wait_for_timeout(300)
        await scatta(A, "29-alimentazione")
        controlla(await A.locator(".menu a[href='#/a/salute'] + a.m-personale[href='#/alimentazione'].attiva:not(.m-sotto)").count() == 1 and await A.locator("h1:has-text('Alimentazione')").count() == 1, "Alimentazione è una voce di menu propria, dopo Salute")
        controlla(await A.locator("nav.schede a").all_inner_texts() == ["Diario", "Piano e consigli", "Menù settimanale"] and await A.locator("nav.schede a.attiva").inner_text() == "Diario", "alimentazione: linguette, si apre sul diario")
        righe = await A.locator(".tabella-pasti >> nth=0 >> tbody tr").all_inner_texts()
        controlla(len(righe) == 5 and righe[0].startswith("Colazione") and "Avena di prova" in righe[1] and righe[2].startswith("Pranzo") and "540" in righe[4], f"pasti in ordine di pasto con subtotali e totale {righe}")
        kc = await A.locator("#vista .dati .dato >> nth=0").inner_text()
        controlla("540 su 2500" in kc.replace(".", "") and "mancano 1960" in kc.replace(".", ""), f"calorie del giorno contro l'obiettivo del piano in uso {kc}")
        controlla(await A.locator("section:has(h2:has-text('Ultimi giorni registrati')) tbody tr").count() == 2, "ultimi giorni registrati")
        await A.click("a[aria-label='Giorno precedente']")
        await A.wait_for_selector("td:has-text('Pollo di prova')", timeout=3000)
        controlla(await A.locator("td:has-text('Pollo di prova')").count() == 1 and await A.locator("a.btn:text-is('Oggi')").count() == 1, "si cambia giorno")
        await A.goto(URL + "#/alimentazione")
        await A.wait_for_timeout(200)
        await A.click("button:has-text('Aggiungi alimento') >> nth=0")
        controlla(await A.locator("#modale select").count() > 0 and await A.locator("#modale :text('Alimento')").count() > 0, "modulo per aggiungere un alimento")
        await A.keyboard.press("Escape")
        await A.goto(URL + "#/alimentazione/piano")
        await A.wait_for_timeout(300)
        await scatta(A, "29b-alimentazione-piano")
        controlla(await A.locator("section:has(h2:text-is('Cosa ridurre')) li:has-text('Verdura da ridurre di prova')").count() == 1 and await A.locator("section:has(h2:text-is('Cosa va bene')) li:has-text('Frutta che va bene di prova')").count() == 1 and await A.locator("section:has(h2:text-is('Abitudini')) li").count() == 1, "piano: cosa ridurre, cosa va bene e abitudini")
        controlla(await A.locator("section:has(h2:has-text('Piano in uso')) li:has-text('Piano di prova')").count() == 1 and await A.locator("section:has(h2:text-is('Reintroduzione')) tr:has-text('Gruppo di prova') :text('tollerato')").count() == 1, "piano in uso e reintroduzione con esito")
        await A.goto(URL + "#/alimentazione/menu")
        await A.wait_for_timeout(300)
        await scatta(A, "29c-alimentazione-menu")
        gg = await A.locator(".tabella-menu tbody tr td:first-child strong").all_inner_texts()
        controlla(gg == ["Lunedì", "Martedì"] and await A.locator(":text('Nota del menù di prova')").count() == 1, f"menù settimanale in ordine di giorno, con la nota {gg}")
        await A.goto(URL + "#/a/salute")
        await A.wait_for_timeout(200)
        controlla(await A.locator("section:has(h2:has-text('Alimentazione di oggi')) a[href='#/alimentazione']").count() == 1, "riquadro Alimentazione di oggi nella pagina Salute")
        await A.goto(URL + "#/da-fare")
        await A.wait_for_timeout(200)
        controlla(await A.locator("h1:has-text('Task')").count() == 1, "il vecchio indirizzo Da fare apre Task")
        await A.goto(URL + "#/a/salute/sensore")
        await A.click("tbody tr >> nth=0")
        controlla(await A.locator("#modale").count() == 0 and await A.locator(".avviso:has-text('Garmin Connect')").count() == 1, "un dato Garmin non si modifica dalla pagina")
        # documento presente solo nel repository: si scarica al bisogno
        await A.goto(URL + "#/documenti")
        await A.click("tr:has-text('referto.pdf') >> text=Apri")
        await A.wait_for_selector("#modale iframe.visore")
        controlla(True, "documento scaricato dal repository e aperto")
        await A.keyboard.press("Escape")

        # --- modifiche dalla pagina finiscono nel repository, leggibili
        await A.evaluate("metti({area:'finanze',tipo:'saldo',persona:'mario',data:'2026-10-01',conto:'Conto prova',categoria:'Conto corrente',valore:1234.5})")
        await A.goto(URL + "#/documenti")
        async with A.expect_file_chooser() as fc:
            await A.click("text=Scegli i file")
        prova_txt = pathlib.Path(SCHERMATE or "/tmp") / "nota-di-prova.txt"
        prova_txt.write_text("contenuto del documento di prova")
        await (await fc.value).set_files(str(prova_txt))
        await A.wait_for_timeout(400)
        await sincronizza(A)
        testo = repo["archivio.json"].decode()
        controlla("Conto prova" in testo, "il saldo inserito è nel repository in chiaro")
        controlla(testo == serializza(json.loads(testo)), "archivio.json scritto nella forma standard (un elemento per riga)")
        doc = [k for k in repo if k.startswith("documenti/") and k.endswith(".txt")]
        controlla(len(doc) == 1 and repo[doc[0]] == b"contenuto del documento di prova", "documento caricato nel repository identico all'originale")
        controlla(not any(TOKEN.encode() in v for v in repo.values()), "il token non finisce mai nel repository")
        busta = await A.evaluate("kvLeggi('busta').then(b => JSON.stringify(b))")
        controlla(TOKEN not in busta and "Conto prova" not in busta, "sul dispositivo token e dati sono cifrati")

        # --- modifica fatta da Claude direttamente nel repository
        R = json.loads(repo["archivio.json"])
        R["voci"].append({"id": "m-claude", "area": "salute", "tipo": "misura", "persona": "mario", "data": "2026-10-05", "categoria": "Lipidi", "parametro": "Colesterolo LDL", "valore": 120, "unita": "mg/dL", "rif_max": 115, "creato": "2099-01-01T00:00:00.000Z", "agg": "2099-01-01T00:00:00.000Z"})
        repo["archivio.json"] = serializza(R).encode()
        repo["rapporti/2026-10.md"] = b"# Rapporto di ottobre 2026\n\nNuovo."
        await sincronizza(A)
        controlla(await A.evaluate("!!voce('m-claude')"), "la pagina riceve le modifiche fatte da Claude")
        controlla(await A.evaluate("rapporti()[0][0]") == "2026-10.md", "la pagina riceve i nuovi rapporti")

        # --- dispositivo B (telefono) e modifiche contemporanee
        B = await dispositivo(390, 800)
        await collega(B)
        await B.wait_for_selector("#vista")
        await B.wait_for_function("S.sync.stato === 'ok'")
        controlla(await B.evaluate("S.A.voci.filter(v=>!v.canc).length") == N0 + 5, "il telefono vede gli stessi dati")
        # --- telefono: all'apertura si sceglie tra lavoro e vita privata, il menu mostra solo quell'ambito
        controlla(await B.locator(".ambito-scelta").count() == 2 and await B.locator(".menu").count() == 0, "sul telefono all'apertura c'è la scelta tra lavoro e vita privata")
        await scatta(B, "09-telefono-scelta")
        await B.click(".ambito-scelta.ambito-lavoro")
        await B.wait_for_selector(".ambiti")
        menu_l = await B.locator(".menu a").evaluate_all("l => l.map(a => a.getAttribute('href'))")
        controlla(B.url.endswith("#/task") and "#/mail" not in menu_l and "#/pt" in menu_l and "#/spese" not in menu_l and "#/" not in menu_l and "#/impostazioni" in menu_l, f"scelto Lavoro: si apre Task e il menu ha solo voci di lavoro e archivio {menu_l}")
        await scatta(B, "09-telefono-menu-lavoro")
        await B.click(".ambito-tab.ambito-privata")
        await B.wait_for_timeout(300)
        menu_p = await B.locator(".menu a").evaluate_all("l => l.map(a => a.getAttribute('href'))")
        controlla("#/spese" in menu_p and "#/a/finanze" in menu_p and "#/task" not in menu_p and "#/pt" not in menu_p and await B.locator(".ambito-tab.scelto").inner_text() == "Vita privata", f"linguetta Vita privata: menu con le sole voci personali {menu_p}")
        await scatta(B, "09-telefono-menu-privata")
        await B.goto(URL + "#/pt")
        await B.wait_for_timeout(300)
        controlla((await B.locator(".ambito-tab.scelto").inner_text()).startswith("Lavoro") and await B.locator(".menu a.attiva[href='#/pt']").count() == 1, "aprendo una pagina di lavoro la linguetta passa a Lavoro")
        await B.reload()
        await B.wait_for_selector(".ambiti")
        controlla((await B.locator(".ambito-tab.scelto").inner_text()).startswith("Lavoro"), "la scelta resta dopo un ricaricamento")
        await B.click(".barra .marchio")
        await B.wait_for_selector(".ambito-scelta")
        controlla(await B.locator(".ambito-scelta").count() == 2, "toccando Life Planning si torna alla scelta")
        await B.click(".ambito-scelta.ambito-privata")
        await B.wait_for_timeout(300)
        controlla(await B.locator(".ambito-tab.scelto").inner_text() == "Vita privata" and await B.locator(".menu a.attiva[href='#/']").count() == 1, "scelto Vita privata: si apre il quadro generale")
        controlla(await A.locator(".ambiti").count() == 0 and await A.locator(".menu a[href='#/task']").count() == 1 and await A.locator(".menu a[href='#/spese']").count() == 1, "sul computer il menu resta completo")
        await B.evaluate("metti({area:'salute',tipo:'corpo',persona:'mario',data:'2026-10-07',metrica:'Pressione sistolica',valore:120,unita:'mmHg'})")
        await A.evaluate("metti({area:'viaggi',tipo:'viaggio',persona:'mario',data:'2027-04-01',titolo:'Tokyo'})")
        await A.evaluate("togli('voci','o-1')")
        await A.wait_for_timeout(400)
        await B.wait_for_timeout(400)
        await asyncio.gather(sincronizza(A), sincronizza(B))
        for pg in (A, B, A):
            await sincronizza(pg)
        stato_ = "({n: S.A.voci.filter(v=>!v.canc).length, tokyo: S.A.voci.some(v=>v.titolo==='Tokyo'), press: S.A.voci.some(v=>v.metrica==='Pressione sistolica'), o1: !!voce('o-1')})"
        sa, sb = await A.evaluate(stato_), await B.evaluate(stato_)
        controlla(sa == sb and sa["tokyo"] and sa["press"] and not sa["o1"], f"modifiche contemporanee unite su entrambi i dispositivi {sa}")
        for r, n in [("#/", "10-telefono-quadro"), ("#/a/salute", "11-telefono-salute"), ("#/a/finanze", "15-telefono-finanze"), ("#/a/organizzazione", "16-telefono-organizzazione"), ("#/task", "18-telefono-task"), ("#/siti", "21-telefono-siti"), ("#/a/mindfulness", "23-telefono-mindfulness"), ("#/pt", "25-telefono-pt"), ("#/spese", "28-telefono-spese"), ("#/alimentazione", "30-telefono-alimentazione"), ("#/alimentazione/menu", "31-telefono-menu"), ("#/a/sport", "17-telefono-sport"), ("#/rapporti", "12-telefono-rapporti"), ("#/documenti", "13-telefono-documenti"), ("#/impostazioni", "14-telefono-impostazioni")]:
            await B.goto(URL + r)
            await B.wait_for_timeout(300)
            await scatta(B, n)
            controlla(await B.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 0, f"nessuno scorrimento orizzontale sul telefono in {r}")
            if r == "#/spese":
                controlla(await B.locator("tr:has-text('Rata di prova') .solo-telefono .conto-spesa.e-giallo").is_visible() and not await B.locator("th.col-conto").is_visible(), "sul telefono il conto è sotto il nome della spesa")

        # --- scheda ricaricata dal browser: resta sbloccata finché non scadono i minuti di inattività
        await A.goto(URL + "#/")
        await A.wait_for_selector("#vista")
        await A.reload()
        await A.wait_for_selector("#vista")
        controlla(await A.evaluate("S.sbloccato && S.A.voci.some(v=>v.titolo==='Tokyo')"), "dopo un ricaricamento la scheda resta sbloccata")
        await A.evaluate("S.ultimaAttivita = Date.now() - 5*60000")
        await A.mouse.move(600, 500)
        await A.mouse.wheel(0, 200)
        await A.wait_for_timeout(300)
        controlla(await A.evaluate("Date.now() - S.ultimaAttivita < 5000"), "lo scorrimento conta come attività")
        await A.evaluate("S.ultimaAttivita = Date.now() - 16*60000; ricordaSessione(true)")
        await A.reload()
        await A.wait_for_selector(".blocco")
        controlla(await A.evaluate("!S.sbloccato && sessionStorage.getItem('lp-sessione') === null"), "dopo i minuti di inattività il ricaricamento chiede la frase")
        await A.fill("input[name=segreto]", FRASE)
        await A.click("button[type=submit]")
        await A.wait_for_selector("#vista")
        await A.evaluate("S.ultimaAttivita = Date.now() - 16*60000")
        await A.evaluate("controllaBlocco()")
        await A.wait_for_selector(".blocco")
        controlla(await A.evaluate("sessionStorage.getItem('lp-sessione') === null"), "il blocco per inattività cancella la sessione")
        await A.fill("input[name=segreto]", FRASE)
        await A.click("button[type=submit]")
        await A.wait_for_selector("#vista")

        # --- blocco, frase sbagliata, frase dimenticata
        await A.click("text=Blocca")
        await A.wait_for_selector(".blocco")
        controlla(await A.evaluate("S.A === null && S.chiave === null"), "dopo il blocco la memoria è svuotata")
        await A.fill("input[name=segreto]", "sbagliata")
        await A.click("button[type=submit]")
        await A.wait_for_function("document.querySelector('.errore') && document.querySelector('.errore').textContent.length > 0")
        await A.fill("input[name=segreto]", FRASE)
        await A.click("button[type=submit]")
        await A.wait_for_selector("#vista")
        controlla(True, "frase sbagliata rifiutata, frase giusta accettata")
        await A.click("text=Blocca")
        await A.click("text=Ho dimenticato la frase")
        await A.get_by_role("button", name="Ricollega il dispositivo").click()
        await A.fill("[name=proprietario]", UTENTE); await A.fill("[name=token]", TOKEN)
        await A.fill("[name=frase]", "frase nuova lunga abbastanza"); await A.fill("[name=ripeti]", "frase nuova lunga abbastanza")
        await A.click("text=Collega e apri")
        await A.wait_for_function("document.querySelector('.errore') && document.querySelector('.errore').textContent.includes('non esiste')")
        controlla(True, "nome del repository sbagliato: messaggio chiaro")
        await A.fill("[name=repo]", REPO)
        await A.click("text=Collega e apri")
        await A.wait_for_selector("#vista")
        await A.wait_for_function("S.sync.stato === 'ok'")
        controlla(await A.evaluate("S.A.voci.some(v=>v.titolo==='Tokyo')"), "frase dimenticata: ricollegato senza perdere dati")
        await A.goto(URL + "#/impostazioni")
        await scatta(A, "20-impostazioni")

        # --- versione nuova della pagina: si ricarica da sola, la sessione resta aperta, mai con una finestra aperta
        v_file = (RADICE / "versione.txt").read_text().strip()
        controlla(await A.evaluate("VERSIONE_PAGINA") == v_file, "versione.txt corrisponde alla pagina costruita")
        await A.evaluate("controllaVersione()")
        await A.wait_for_timeout(300)
        controlla(await A.evaluate("_nuovaVersione") is False, "stessa versione: nessuna ricarica")
        await A.route("**/versione.txt", lambda r: r.fulfill(status=200, body="0123456789ab\n"))
        await A.evaluate("window._segno = 1; apriModale('Prova', h('p', {}, 'finestra aperta'))")
        await A.evaluate("controllaVersione()")
        await A.wait_for_timeout(500)
        controlla(await A.evaluate("window._segno === 1 && _nuovaVersione === true"), "versione nuova con una finestra aperta: aspetta")
        async with A.expect_navigation():
            await A.evaluate("chiudiModale(); applicaVersione()")
        await A.wait_for_selector("#vista")
        controlla(await A.evaluate("window._segno === undefined && S.sbloccato === true"), "versione nuova: pagina ricaricata e ancora sbloccata")
        await A.unroute("**/versione.txt")
        await b.close()

    controlla(not errori_console, f"nessun errore nella console {errori_console}")
    print("\nTUTTO OK" if not fallimenti else f"\n{len(fallimenti)} CONTROLLI FALLITI")
    sys.exit(1 if fallimenti else 0)


asyncio.run(main())
