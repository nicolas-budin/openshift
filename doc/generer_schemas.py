"""Génère les schémas Deployment / ReplicaSet / pods du README de demo-api."""
import sys
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)

C = dict(bg="#ffffff", ink="#0b0d12", acc="#1240e0", zone="#eef2ff", mute="#555e72",
         red="#c8251b", stop="#d9dce4", line="#9aa6c8")
FONT = "Inter, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
ST = {"ready": ("1/1", "prêt"), "start": ("0/1", "démarre"), "fail": ("0/1", "sonde : 404"),
      "stop": ("—", "arrêt")}
OLD, BAD, NEW = "5d87c49ddc", "55bbcd565", "7f4c8b9d6"

DEFS = f"""<defs>
<marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="{C['ink']}"/></marker>
<marker id="at" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="{C['acc']}"/></marker>
</defs>"""


def t(x, y, s, size=13, weight=400, fill=None, anchor="start"):
    return (f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill or C["ink"]}" text-anchor="{anchor}">{escape(s)}</text>')


def cmdt(x, y, s, size=12):
    """Une commande, en police à chasse fixe et en bleu."""
    return (f'<text x="{x}" y="{y}" font-family="{MONO}" font-size="{size}" font-weight="600" '
            f'fill="{C["acc"]}">{escape(s)}</text>')


def box(x, y, w, h, fill=None, stroke=None, dash=None, sw=1.5, rx=8):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill or C["bg"]}" '
            f'stroke="{stroke or C["ink"]}" stroke-width="{sw}"{d}/>')


def arrow(x1, y1, x2, y2, color=None, marker="ah", sw=1.5):
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color or C["ink"]}" '
            f'stroke-width="{sw}" marker-end="url(#{marker})"/>')


def pod(x, y, name, st):
    big, lab = ST[st]
    if st == "ready":
        r = box(x, y, 72, 70, fill=C["acc"], stroke=C["acc"])
        fg = big_fg = C["bg"]
    elif st == "start":
        r = box(x, y, 72, 70, stroke=C["acc"], dash="5 4", sw=2)
        fg = big_fg = C["ink"]
    elif st == "fail":
        r = box(x, y, 72, 70, stroke=C["red"], sw=2.5)
        fg, big_fg = C["ink"], C["red"]
    else:
        r = box(x, y, 72, 70, fill=C["stop"], stroke=C["stop"])
        fg = big_fg = C["mute"]
    return (r + t(x + 8, y + 18, "…" + name, 12, 600, fg) + t(x + 8, y + 44, big, 20, 700, big_fg)
            + t(x + 8, y + 62, lab, 11, 400, fg))


def panel(ox, oy, title, rss, ghost=True, pw=350, cmd=None):
    """Un état : Deployment en haut, 2 emplacements de ReplicaSet, Service en bas."""
    dy = 22 if cmd else 0
    head = [box(ox, oy, pw, 350 + dy, fill=C["zone"], stroke=C["zone"], rx=12),
            t(ox + 14, oy + 24, title, 14, 700)]
    if cmd:
        head.append(cmdt(ox + 14, oy + 46, cmd))
    g = []
    g += [box(ox + 75, oy + 38, 200, 42), t(ox + 175, oy + 64, "Deployment demo-api", 13, 700, anchor="middle")]
    targets = []
    for k, rs in enumerate(rss):
        x, y, w, h = ox + 8 + k * 172, oy + 112, 162, 160
        if rs is None:
            if ghost is False:
                continue
            g += [box(x, y, w, h, fill="none", stroke=C["line"], dash="6 5"),
                  t(x + w / 2, y + h / 2 + 4, "aucun", 12, 400, C["mute"], "middle")]
            continue
        name, want, pods = rs
        g.append(arrow(ox + (130 if k == 0 else 220), oy + 80, x + w / 2, y - 2))
        g += [box(x, y, w, h), t(x + 10, y + 22, f"RS {name}", 13, 700),
              t(x + 10, y + 40, f"voulu : {want}", 12, 400, C["mute"])]
        if not pods:
            g.append(t(x + w / 2, y + 100, "0 pod (historique)", 12, 400, C["mute"], "middle"))
        for j, (pn, st) in enumerate(pods):
            px, py = x + 7 + j * 77, y + 58
            g.append(pod(px, py, pn, st))
            if st == "ready":
                targets.append((px + 36, py + 72))
    g += [box(ox + 115, oy + 300, 120, 38), t(ox + 175, oy + 324, "Service", 13, 700, anchor="middle")]
    for tx, ty in targets:
        g.append(arrow(ox + 175, oy + 300, tx, ty + 3, C["acc"], "at", 2))
    return "".join(head) + f'<g transform="translate(0,{dy})">{"".join(g)}</g>'


def legend(y):
    items = [("ready", "prêt : reçoit le trafic"), ("start", "démarre"), ("fail", "sonde en échec"),
             ("stop", "arrêt en cours")]
    g, x = [], 20
    for st, lab in items:
        if st == "ready":
            g.append(box(x, y, 18, 18, fill=C["acc"], stroke=C["acc"], rx=4))
        elif st == "start":
            g.append(box(x, y, 18, 18, stroke=C["acc"], dash="4 3", sw=2, rx=4))
        elif st == "fail":
            g.append(box(x, y, 18, 18, stroke=C["red"], sw=2.5, rx=4))
        else:
            g.append(box(x, y, 18, 18, fill=C["stop"], stroke=C["stop"], rx=4))
        g.append(t(x + 26, y + 14, lab, 13, 400, C["ink"]))
        x += 36 + len(lab) * 7.2
    g.append(f'<line x1="{x}" y1="{y + 9}" x2="{x + 30}" y2="{y + 9}" stroke="{C["acc"]}" stroke-width="2" marker-end="url(#at)"/>')
    g.append(t(x + 38, y + 14, "trafic du Service", 13, 400, C["ink"]))
    return "".join(g)


def scenario(file, label, steps):
    rows = (len(steps) + 1) // 2
    w, h = 760, 20 + rows * 392 + 34
    body = [f'<rect width="{w}" height="{h}" fill="{C["bg"]}"/>']
    for n, (title, cmd, rss) in enumerate(steps):
        body.append(panel(20 + (n % 2) * 370, 20 + (n // 2) * 392, f"{n + 1}. {title}", rss, cmd=cmd))
    body.append(legend(h - 34))
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
           f'role="img" aria-label="{escape(label)}"><title>{escape(label)}</title>{DEFS}{"".join(body)}</svg>\n')
    (OUT / file).write_text(svg, encoding="utf-8")


def overview():
    w, h = 760, 400
    g = [f'<rect width="{w}" height="{h}" fill="{C["bg"]}"/>',
         panel(20, 20, "Ton projet demo-api", [(OLD, 1, [("tkjzb", "ready")]), None], ghost=False, pw=350)]
    # (point sur le schéma, hauteur du texte, titre, 2 lignes)
    notes = [((295, 79), 40, "Deployment", "Tu l'écris (deployment.yaml) : nombre de pods", "et modèle de pod (image, ports, sondes).", "oc get deploy demo-api"),
             ((190, 160), 130, "ReplicaSet", "Créé par le Deployment : un par version du", "modèle de pod. Son nom est un hash du modèle.", "oc get rs"),
             ((107, 225), 220, "Pod", "Maintenu par le ReplicaSet : s'il disparaît,", "le ReplicaSet en recrée un identique.", "oc get pods"),
             ((255, 339), 310, "Service", "Envoie le trafic aux seuls pods prêts,", "repérés par leur label app=demo-api.", "oc get svc demo-api")]
    for (dx, dy), ty, name, l1, l2, cmd in notes:
        g.append(f'<polyline points="{dx},{dy} 380,{dy} 398,{ty - 4}" fill="none" stroke="{C["line"]}" stroke-width="1.2" stroke-dasharray="3 3"/>')
        g += [f'<circle cx="{dx}" cy="{dy}" r="4" fill="{C["ink"]}"/>',
              t(408, ty, name, 15, 700), t(408, ty + 20, l1, 13, 400, C["mute"]), t(408, ty + 38, l2, 13, 400, C["mute"]),
              cmdt(408, ty + 60, cmd)]
    label = "Le Deployment crée un ReplicaSet, qui maintient le pod ; le Service envoie le trafic aux pods prêts."
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
           f'role="img" aria-label="{escape(label)}"><title>{escape(label)}</title>{DEFS}{"".join(g)}</svg>\n')
    (OUT / "01-vue-ensemble.svg").write_text(svg, encoding="utf-8")


overview()
before = (OLD, 1, [("tkjzb", "ready")])
scenario("02-mise-a-jour.svg", "Mise à jour réussie : nouveau ReplicaSet, nouveau pod prêt, puis l'ancien est mis à 0.", [
    ("Avant", "oc get deploy,rs,pods", [before, None]),
    ("Nouveau ReplicaSet", "oc apply -f openshift/", [before, (NEW, 1, [("x2k9p", "start")])]),
    ("Nouveau pod prêt, ancien à 0", "oc get pods -w", [(OLD, 0, [("tkjzb", "stop")]), (NEW, 1, [("x2k9p", "ready")])]),
    ("Terminé", "oc rollout history deployment/demo-api", [(OLD, 0, []), (NEW, 1, [("x2k9p", "ready")])]),
])
scenario("03-sonde-cassee.svg", "Sonde readiness cassée : le nouveau pod n'est jamais prêt, l'ancien continue de servir.", [
    ("Avant", "oc get deploy,rs,pods", [before, None]),
    ("Nouveau ReplicaSet", "oc apply -f openshift/", [before, (BAD, 1, [("ljpc2", "start")])]),
    ("Readiness en 404 : bloqué", "oc describe pod demo-api-55bbcd565-ljpc2", [before, (BAD, 1, [("ljpc2", "fail")])]),
    ("Fichier corrigé", "oc apply -f openshift/", [before, (BAD, 0, [])]),
])
scenario("04-pod-supprime.svg", "Pod supprimé : le ReplicaSet en recrée un, sans intervention du Deployment.", [
    ("Avant", "oc get pods", [before, None]),
    ("Pod supprimé", "oc delete pod demo-api-5d87c49ddc-tkjzb", [(OLD, 1, [("tkjzb", "stop"), ("q8w3r", "start")]), None]),
    ("Remplacé", "oc get pods -w", [(OLD, 1, [("q8w3r", "ready")]), None]),
])

# --- Builds : BuildConfig, Build, ImageStream -------------------------------

def save(file, w, h, label, body):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
           f'role="img" aria-label="{escape(label)}"><title>{escape(label)}</title>{DEFS}'
           f'<rect width="{w}" height="{h}" fill="{C["bg"]}"/>{"".join(body)}</svg>\n')
    (OUT / file).write_text(svg, encoding="utf-8")


def card(x, y, w, h, title, lines, fill=None, stroke=None, fg=None, cmd=None):
    g = [box(x, y, w, h, fill=fill, stroke=stroke), t(x + 14, y + 26, title, 14, 700, fg)]
    g += [t(x + 14, y + 50 + k * 20, s, 13, 400, fg or C["mute"]) for k, s in enumerate(lines)]
    if cmd:
        g.append(cmdt(x + 14, y + h - 14, cmd, 11))
    return "".join(g)


def label(x, y, s, anchor="middle", fill=None):
    return t(x, y, s, 13, 600, fill or C["ink"], anchor)


DIG1, DIG2 = "6b4568c1", "9e1f2a7b"


def badge(x, y, n):
    """Numéro d'étape : pastille bleue."""
    return (f'<circle cx="{x}" cy="{y}" r="11" fill="{C["acc"]}"/>'
            + t(x, y + 4.5, str(n), 13, 700, C["bg"], "middle"))


def builds_overview():
    g = [t(20, 26, "Ce qui se passe quand tu lances :", 14, 700),
         cmdt(268, 26, "oc start-build demo-api --from-dir=.", 13),
         card(20, 50, 200, 130, "Ton Mac", ["Dockerfile", "target/app.jar", "(./mvnw verify avant)"], fill=C["zone"], stroke=C["zone"]),
         card(290, 50, 200, 130, "BuildConfig demo-api", ["la recette : Docker,", "source Binary, sortie", "demo-api:latest"]),
         t(304, 168, "créée avant, par oc new-build", 12, 400, C["mute"]),
         card(560, 50, 180, 130, "Build demo-api-1", ["une exécution", "de la recette", "Complete · 43 s"]),
         card(560, 270, 180, 130, "Pod demo-api-1-build", ["exécute le Dockerfile", "puis s'arrête"]),
         card(290, 270, 200, 130, "Registre interne", ["stocke l'image", f"sha256:{DIG1}…"]),
         card(20, 270, 200, 130, "ImageStream demo-api", ["le nom latest", f"→ {DIG1}…"], stroke=C["acc"]),
         card(20, 480, 200, 90, "Deployment demo-api", ["image …/demo-api:latest"])]
    # (badge, flèche, étiquette)
    g += [arrow(222, 115, 288, 115), badge(255, 98, 1), label(255, 137, "envoie"),
          arrow(492, 115, 558, 115), badge(525, 98, 2), label(525, 137, "crée"),
          arrow(650, 182, 650, 268), badge(632, 225, 3), label(664, 230, "lance", "start"),
          arrow(558, 335, 492, 335), badge(525, 318, 4), label(525, 357, "pousse"),
          arrow(288, 335, 222, 335, C["acc"], "at", 2), badge(255, 318, 5), label(255, 357, "tag", fill=C["acc"]),
          arrow(120, 478, 120, 402), badge(102, 440, 6), label(134, 445, "lit le tag au démarrage du pod", "start")]
    g.append(t(290, 520, "Étapes 1 à 5 : à chaque oc start-build.", 13, 400, C["mute"]))
    g.append(t(290, 540, "Étape 6 : quand un pod de l'app démarre.", 13, 400, C["mute"]))
    save("05-build-vue-ensemble.svg", 760, 590,
         "oc start-build envoie le dossier (1) ; la BuildConfig crée un Build (2), qui lance un pod (3) ; le pod pousse l'image dans le registre (4) ; l'ImageStream range son digest sous le tag latest (5) ; le Deployment lit ce tag au démarrage du pod (6).", g)


def build_states():
    st = [(20, "New", "créé"), (190, "Pending", "attend un nœud"), (360, "Running", "le pod construit"),
          (560, "Complete", "image poussée")]
    g = []
    for k, (x, name, sub) in enumerate(st):
        last = k == len(st) - 1
        g.append(box(x, 20, 150 if not last else 180, 54, fill=C["acc"] if last else None, stroke=C["acc"] if last else None))
        g.append(t(x + 14, 44, name, 14, 700, C["bg"] if last else None))
        g.append(t(x + 14, 64, sub, 13, 400, C["bg"] if last else C["mute"]))
        if not last:
            g.append(arrow(x + 152, 47, st[k + 1][0] - 2, 47))
    g += [box(560, 100, 180, 54, stroke=C["red"], sw=2.5), t(574, 124, "Failed", 14, 700, C["red"]),
          t(574, 144, "erreur : oc logs build/…", 13, 400, C["mute"]),
          f'<polyline points="435,76 435,127 558,127" fill="none" stroke="{C["ink"]}" stroke-width="1.5" marker-end="url(#ah)"/>',
          t(20, 128, "Cancelled : arrêté à la main", 13, 400, C["mute"]),
          t(20, 148, "(oc cancel-build), à toute étape.", 13, 400, C["mute"])]
    save("06-build-etats.svg", 760, 170, "Un Build passe par New, Pending et Running, puis finit en Complete, Failed ou Cancelled.", g)


def is_panel(ox, oy, title, cmd, digs, tag_to, pod_to, w=350):
    """digs : liste de (digest, sous-titre, actif) ; cmd : 2 lignes de commande.
    tag_to / pod_to : digest visé par le tag latest et par le pod, ou None s'ils n'existent pas."""
    head = [box(ox, oy, w, 336, fill=C["zone"], stroke=C["zone"], rx=12), t(ox + 14, oy + 24, title, 14, 700)]
    head += [cmdt(ox + 14, oy + 46 + k * 17, line) for k, line in enumerate(cmd)]
    ox += (w - 233) // 2          # le contenu (233 px de large) est centré dans la case
    g = [t(ox + 14, oy + 50, "ImageStream demo-api", 13, 400, C["mute"])]
    if tag_to:
        g += [box(ox + 76, oy + 62, 80, 32, fill=C["acc"], stroke=C["acc"]),
              t(ox + 116, oy + 83, "latest", 13, 700, C["bg"], "middle")]
    else:
        g += [box(ox + 66, oy + 62, 100, 32, fill="none", stroke=C["line"], dash="5 4"),
              t(ox + 116, oy + 83, "aucun tag", 13, 400, C["mute"], "middle"),
              t(ox + 116, oy + 165, "pas encore d'image", 13, 400, C["mute"], "middle")]
    cx = {}
    for k, (d, sub, live) in enumerate(digs):
        x = ox + 10 + k * 111
        cx[d] = x + 51
        g.append(box(x, oy + 136, 102, 48, fill=C["bg"] if live else C["stop"],
                     stroke=C["ink"] if live else C["stop"]))
        g.append(t(x + 51, oy + 156, d + "…", 13, 700, C["ink"] if live else C["mute"], "middle"))
        g.append(t(x + 51, oy + 175, sub, 12, 400, C["mute"], "middle"))
    if tag_to:
        g.append(arrow(ox + 116, oy + 96, cx[tag_to], oy + 133, C["acc"], "at", 2))
    if pod_to is None:
        g += [box(ox + 46, oy + 236, 140, 44, fill="none", stroke=C["line"], dash="5 4"),
              t(ox + 116, oy + 263, "pas de pod", 13, 400, C["mute"], "middle")]
    else:
        stale = pod_to != tag_to
        g += [box(ox + 46, oy + 236, 140, 44, stroke=C["red"] if stale else None, sw=2.5 if stale else 1.5),
              t(ox + 116, oy + (254 if stale else 263), "pod de l'app", 13, 700, anchor="middle"),
              arrow(ox + 116, oy + 234, cx[pod_to], oy + 187, C["red"] if stale else C["ink"])]
        if stale:
            g.append(t(ox + 116, oy + 272, "ancienne image", 12, 600, C["red"], "middle"))
    return "".join(head) + f'<g transform="translate(0,36)">{"".join(g)}</g>'


def is_history():
    a, b = (DIG1, "build 1", True), (DIG2, "build 2", True)
    old = (DIG1, "historique", False)
    build = ["oc start-build demo-api", "  --from-dir=. --follow"]
    g = [is_panel(20, 20, "0. Création de la recette", ["oc new-build --name=demo-api", "  --binary --strategy=docker"], [], None, None),
         is_panel(390, 20, "1. Premier build", build, [a], DIG1, DIG1),
         is_panel(20, 376, "2. Deuxième build", build, [old, b], DIG2, DIG1),
         is_panel(390, 376, "3. Redémarrage du pod", ["oc rollout restart", "  deployment/demo-api"], [old, b], DIG2, DIG2)]
    g.append(t(20, 738, "Étape 1 : le pod existe une fois le Deployment appliqué (oc apply -f openshift/).", 13, 400, C["mute"]))
    g.append(t(20, 758, f"Le digest {DIG2}… du build 2 est un exemple : tu n'as fait qu'un build pour l'instant.", 13, 400, C["mute"]))
    save("07-imagestream-historique.svg", 760, 774,
         "oc new-build crée l'ImageStream vide ; chaque oc start-build déplace le tag latest vers un nouveau digest ; le pod garde l'ancien jusqu'à oc rollout restart.", g)


# --- Stockage : PVC, StorageClass, PV ---------------------------------------

def storage():
    g = [t(20, 26, "Le stockage du pipeline : PVC, StorageClass et PV", 15, 700),
         box(20, 40, 320, 520, fill=C["zone"], stroke=C["zone"], rx=12),
         box(360, 40, 380, 520, fill=C["zone"], stroke=C["zone"], rx=12),
         t(36, 64, "namespace demo-api : ce que tu écris", 13, 700, C["acc"]),
         t(376, 64, "tout le cluster : admin et automatique", 13, 700, C["acc"]),
         card(40, 80, 280, 110, "Pod de tâche (Tekton)", ["monte le workspace source,", "sans connaître le disque"], cmd="oc get pods"),
         card(40, 260, 280, 130, "PVC pipeline-source", ["la demande : 1Gi, ReadWriteOnce", "état : Pending, puis Bound"], stroke=C["acc"], cmd="oc get pvc"),
         card(380, 80, 340, 130, "StorageClass", ["crc-csi-hostpath-provisioner (default)", "Retain · WaitForFirstConsumer"], cmd="oc get storageclass"),
         card(380, 260, 340, 130, "PV pvc-acc4264f…", ["le disque réservé, créé pour ta PVC", "lié à demo-api/pipeline-source"], cmd="oc get pv"),
         card(380, 450, 340, 90, "Dossier sur le disque de la VM CRC", ["là où sont vraiment les fichiers"]),
         box(40, 450, 280, 90, fill="none", stroke=C["line"], dash="6 5"),
         t(54, 476, "Si tu supprimes la PVC", 14, 700),
         t(54, 500, "Retain : le PV reste, en Released,", 13, 400, C["mute"]),
         t(54, 520, "avec ses données.", 13, 400, C["mute"])]
    g += [badge(40, 260, 1),
          arrow(180, 192, 180, 258), badge(162, 225, 2), label(194, 230, "monte", "start"),
          f'<polyline points="322,280 350,280 350,145 378,145" fill="none" stroke="{C["ink"]}" stroke-width="1.5" marker-end="url(#ah)"/>',
          badge(350, 212, 3),
          arrow(550, 212, 550, 258), badge(532, 235, 4), label(564, 240, "crée le PV", "start"),
          arrow(378, 345, 322, 345, C["acc"], "at", 2), badge(350, 323, 5), label(350, 368, "Bound", fill=C["acc"]),
          arrow(550, 392, 550, 448), badge(532, 420, 6), label(564, 425, "c'est", "start")]
    g += [t(20, 590, "1.", 13, 400), cmdt(36, 590, "oc apply -f tekton/workspace-pvc.yaml", 12),
          t(306, 590, ": la PVC existe, en Pending.", 13, 400)]
    steps = [None,
             "2. Un premier pod l'utilise (WaitForFirstConsumer : pas de disque avant).",
             "3. La PVC ne nomme aucune StorageClass : celle par défaut est utilisée.",
             "4. La StorageClass fabrique un PV pour cette demande (sur CRC, il annonce 99Gi).",
             "5. Kubernetes lie le PV à la PVC : Bound. Le pod démarre.",
             "6. Le PV est l'objet qui représente le disque : les fichiers sont dans un dossier de la VM."]
    for k, s in enumerate(steps):
        if s is None:
            continue
        g.append(t(20, 590 + k * 21, s, 13, 400, C["ink"] if k == 0 else C["mute"]))
    save("08-stockage-pvc-pv.svg", 760, 716,
         "Tu crées la PVC (1) ; un pod la monte (2) ; la StorageClass par défaut (3) fabrique un PV (4), lié à la PVC (5) ; le PV est un dossier sur la VM CRC (6).", g)


# --- Pipeline Tekton ---------------------------------------------------------

def pipeline():
    W, GAP, X0, Y = 132, 16, 20, 84
    tasks = [("fetch-source", "git-clone", ["clone GitHub", "dans repo/"], "écrit repo/"),
             ("list-files", "taskSpec", ["affiche le SHA,", "pwd et ls"], "lit repo/"),
             ("test", "taskSpec", ["scripts/verify.sh :", "tests + app.jar"], "écrit jar, .m2/"),
             ("build-image", "buildah", ["Dockerfile + jar,", "pousse l'image"], "lit repo/"),
             ("deploy", "openshift-client", ["oc set image,", "rollout status"], None)]
    xs = [X0 + k * (W + GAP) for k in range(5)]
    g = [t(20, 26, "Ce qui se passe quand tu lances :", 14, 700),
         cmdt(268, 26, "oc create -f tekton/pipelinerun.yaml", 13)]
    # résultats passés d'une tâche à l'autre
    c1, c4a, c4b, c5 = xs[0] + W / 2, xs[3] + 40, xs[3] + 96, xs[4] + W / 2
    g += [f'<polyline points="{c1},{Y - 2} {c1},62 {c4a},62 {c4a},{Y - 4}" fill="none" stroke="{C["acc"]}" stroke-width="2" marker-end="url(#at)"/>',
          cmdt(250, 56, "COMMIT : le tag de l'image", 11),
          f'<polyline points="{c4b},{Y - 2} {c4b},62 {c5},62 {c5},{Y - 4}" fill="none" stroke="{C["acc"]}" stroke-width="2" marker-end="url(#at)"/>',
          cmdt(c4b + 8, 56, "IMAGE_DIGEST", 11)]
    for k, (name, kind, lines, ws) in enumerate(tasks):
        x = xs[k]
        g += [box(x, Y, W, 120), badge(x + 18, Y + 20, k + 1), t(x + 34, Y + 25, name, 13, 700),
              cmdt(x + 12, Y + 50, kind, 11)]
        g += [t(x + 12, Y + 74 + j * 18, s, 12, 400, C["mute"]) for j, s in enumerate(lines)]
        if k < 4:
            g.append(arrow(x + W + 1, Y + 60, xs[k + 1] - 2, Y + 60))
        if ws:
            g += [f'<line x1="{x + W / 2}" y1="{Y + 122}" x2="{x + W / 2}" y2="258" stroke="{C["line"]}" stroke-width="1.5" stroke-dasharray="4 4"/>',
                  t(x + W / 2 + 6, 236, ws, 11, 400, C["mute"])]
        else:
            g.append(t(x + W / 2, 236, "pas de workspace", 11, 400, C["mute"], "middle"))
    g += [box(20, 260, 724, 84, fill=C["zone"], stroke=C["zone"], rx=12),
          t(36, 284, "PVC pipeline-source : le workspace source, partagé par les tâches", 13, 700),
          box(36, 296, 430, 36), t(50, 319, "repo/ : code cloné + target/app.jar, vidé au début du run", 12, 400),
          box(478, 296, 250, 36), t(492, 319, ".m2/ : cache Maven, gardé entre runs", 12, 400)]
    notes = ["Les tâches s'enchaînent dans l'ordre : si l'une échoue, les suivantes ne sont pas lancées.",
             "Chaque tâche tourne dans son propre pod ; elles se passent les fichiers par la PVC (tirets)",
             "et de petites valeurs par leurs résultats (bleu)."]
    g += [t(20, 372 + k * 20, s, 13, 400, C["mute"]) for k, s in enumerate(notes)]
    save("09-pipeline.svg", 760, 424,
         "Le pipeline enchaîne fetch-source, list-files, test, build-image et deploy ; les tâches partagent la PVC pipeline-source et se passent COMMIT et IMAGE_DIGEST.", g)


builds_overview()
build_states()
is_history()
storage()
pipeline()
print("\n".join(sorted(p.name for p in OUT.glob("*.svg"))))
